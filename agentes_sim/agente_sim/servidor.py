"""Servidor do agente simulado: API REST (sinergia/1) + console web (HTMX).

Variáveis: AGENTE (A1/A2/A3), PORTA, HOST_PUBLICO (nome pelo qual o A0 alcança este agente),
A0_URL, CODIGO_REGISTRO, PASTA_DADOS. Não acessa o banco do SinergIA.

Rotas para o A0: POST /tarefas, GET /saude, GET /cartao.
Console: GET / e parciais em /parcial/...; API JSON para testes em /api/....
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import sinergia_observabilidade as obs
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sinergia_comum.json_html import json_colorido
from sinergia_contratos import acoes_do_agente

from . import modelos
from .armazem import Armazem, agora

AGENTE = os.environ.get("AGENTE", "A1")
PORTA = int(os.environ.get("PORTA", {"A1": "8101", "A2": "8102", "A3": "8103"}.get(AGENTE, "8101")))
HOST_PUBLICO = os.environ.get("HOST_PUBLICO", f"agente-{AGENTE.lower()}")
A0_URL = os.environ.get("A0_URL", "http://a0:8000").rstrip("/")
CODIGO_REGISTRO = os.environ.get("CODIGO_REGISTRO", "dev-registro-1234")
PASTA_DADOS = os.environ.get("PASTA_DADOS", "/dados")
VERSAO = "0.1.0-sim"
INTERVALO_SINAL = int(os.environ.get("INTERVALO_SINAL_S", "60"))
NOMES = {
    "A1": "A1 — Recepção de atestados",
    "A2": "A2 — Bem-estar e orientação",
    "A3": "A3 — Apoio, prazos e alertas",
}

BASE = Path(__file__).parent
STATIC = Path(os.environ.get("STATIC_DIR", BASE / "static"))
if not (STATIC / "js").exists():  # rodando fora do contêiner: usa os arquivos do A0
    STATIC = BASE.parents[1] / "servicos" / "a0" / "static"

log = logging.getLogger(f"agente_sim.{AGENTE}")
armazem: Armazem
acordar = asyncio.Event()
# Contextos de tarefas manuais são locais ao processo e limitados ao volume recente.
_contextos_manuais: dict[str, dict[str, str]] = {}
_LIMITE_CONTEXTOS = 256
transporte: httpx.AsyncBaseTransport | None = None  # os testes trocam por um transporte falso


def cartao() -> dict:
    return {
        "agente": AGENTE,
        "nome": NOMES.get(AGENTE, AGENTE),
        "versao": VERSAO,
        "protocolo": "sinergia/1",
        "transporte": "REST",
        "simulado": True,
        "modo": modo(),
        "acoes": acoes_do_agente(AGENTE),
    }


def modo() -> str:
    return armazem.get("modo", "automatico")


# ----------------------------------------------------------------------- cadastro e sinal de vida
async def registrar(cliente: httpx.AsyncClient) -> None:
    corpo = {
        "codigo_registro": CODIGO_REGISTRO,
        "cartao": cartao(),
        "endereco": {"esquema": "http", "host": HOST_PUBLICO, "porta": PORTA},
    }
    r = await cliente.post(f"{A0_URL}/agentes/registrar", json=corpo)
    if r.status_code >= 400:
        armazem.set("situacao", "recusado")
        armazem.set("ultimo_erro", f"cadastro recusado ({r.status_code}): {r.text[:200]}")
        return
    dados = r.json()
    armazem.set("token", dados["token"])
    armazem.set("situacao", dados.get("situacao", "AGUARDANDO_APROVACAO"))
    armazem.set("ultimo_erro", None)
    log.info("cadastro enviado ao A0: %s", dados.get("situacao"))


async def sinal(cliente: httpx.AsyncClient) -> None:
    token = armazem.get("token")
    r = await cliente.post(
        f"{A0_URL}/agentes/{AGENTE}/sinal",
        headers={"Authorization": f"Bearer {token}"},
        json={"versao": VERSAO, "modo": modo(), "tarefas_pendentes": armazem.pendentes()},
    )
    if r.status_code in (401, 403, 404):  # o A0 não reconhece mais o token: cadastra de novo
        armazem.set("token", None)
        armazem.set("situacao", "sem_cadastro")
        return
    r.raise_for_status()
    armazem.set("situacao", r.json().get("situacao"))
    armazem.set("ultimo_sinal", agora())
    armazem.set("ultimo_erro", None)


async def laco_cadastro() -> None:
    """Cadastra no A0 (tenta a cada 10 s se o A0 estiver fora) e manda o sinal de vida a cada 60 s."""
    async with httpx.AsyncClient(timeout=10, transport=transporte) as cliente:
        while True:
            espera = INTERVALO_SINAL
            try:
                if not armazem.get("token"):
                    await registrar(cliente)
                    espera = 10 if not armazem.get("token") else 0
                if armazem.get("token"):
                    await sinal(cliente)
            except (httpx.HTTPError, ValueError) as exc:
                armazem.set("situacao", "sem_contato")
                armazem.set("ultimo_erro", f"sem contato com o A0: {exc.__class__.__name__}")
                espera = 10
            acordar.clear()
            try:
                await asyncio.wait_for(acordar.wait(), timeout=max(espera, 1))
            except TimeoutError:
                pass


@asynccontextmanager
async def ciclo(app: FastAPI):
    global armazem
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(name)s: %(message)s")
    armazem = Armazem(os.path.join(PASTA_DADOS, f"{AGENTE}.sqlite3"))
    tarefa = asyncio.create_task(laco_cadastro()) if os.environ.get("SEM_CADASTRO") != "1" else None
    yield
    if tarefa:
        tarefa.cancel()


app = FastAPI(title=f"SinergIA — agente simulado {AGENTE}", lifespan=ciclo)
app.mount("/static", StaticFiles(directory=STATIC), name="static")
templates = Jinja2Templates(directory=BASE / "templates")
templates.env.filters["json_colorido"] = json_colorido
templates.env.globals.update(AGENTE=AGENTE, NOMES=NOMES)


# ----------------------------------------------------------------------- API do protocolo
def _autorizado(request: Request) -> bool:
    token = armazem.get("token")
    enviado = request.headers.get("authorization", "")
    if token and enviado == f"Bearer {token}":
        return True
    # Antes da aprovação, aceita sem token só a chamada do botão "Testar" do painel do A0.
    return armazem.get("situacao") != "APROVADO" and request.headers.get("x-sinergia-teste") == "1"


def _erros(exc: ValidationError) -> list[dict]:
    return [
        {"campo": ".".join(str(p) for p in e["loc"]) or "(envelope)", "erro": e["msg"]} for e in exc.errors()
    ]


async def _baixar_arquivo(id_mensagem: str, arquivo: dict) -> None:
    """A1: baixa o anexo pelo link temporário e confere o sha256 (prova que o link funciona)."""
    try:
        async with httpx.AsyncClient(timeout=20, transport=transporte) as cliente:
            r = await cliente.get(arquivo["url"])
        if r.status_code != 200:
            armazem.atualizar(id_mensagem, arquivo_status=f"erro {r.status_code} ao baixar")
            return
        sha = hashlib.sha256(r.content).hexdigest()
        ok = not arquivo.get("sha256") or sha == arquivo["sha256"]
        armazem.atualizar(
            id_mensagem,
            arquivo=r.content,
            arquivo_mime=arquivo.get("mime") or r.headers.get("content-type"),
            arquivo_status="ok (sha256 confere)" if ok else "sha256 diferente!",
        )
    except httpx.HTTPError as exc:
        armazem.atualizar(id_mensagem, arquivo_status=f"erro ao baixar: {exc.__class__.__name__}")


@app.post("/tarefas")
async def receber_tarefa(request: Request):
    if not _autorizado(request):
        return JSONResponse({"erro": "não autorizado (token do agente ausente ou errado)"}, status_code=401)
    try:
        dados = await request.json()
    except json.JSONDecodeError:
        return JSONResponse({"erro": "corpo não é JSON"}, status_code=422)
    try:
        tarefa = modelos.validar_tarefa(dados)
    except ValidationError as exc:
        return JSONResponse(
            {"erro": "envelope sinergia/1 inválido", "detalhes": _erros(exc)}, status_code=422
        )
    if tarefa.destino != AGENTE:
        return JSONResponse(
            {"erro": f"esta TAREFA é para o {tarefa.destino}, e eu sou o {AGENTE}"}, status_code=422
        )
    t = json.loads(tarefa.model_dump_json())
    existente = armazem.obter(t["id_mensagem"])
    if existente:  # mensagem repetida: devolve o mesmo resultado
        if existente.get("resultado") and existente["modo"] == "automatico":
            return JSONResponse(existente["resultado"])
        return JSONResponse({"aceita": True, "id_mensagem": t["id_mensagem"]}, status_code=202)
    m = modo()
    armazem.nova(t, m)
    arquivo = (t.get("payload") or {}).get("arquivo")
    if AGENTE == "A1" and isinstance(arquivo, dict) and arquivo.get("url"):
        asyncio.create_task(_baixar_arquivo(t["id_mensagem"], arquivo))
    if m == "manual":
        cabecalhos = obs.cabecalhos_rastreamento()
        if cabecalhos:
            if len(_contextos_manuais) >= _LIMITE_CONTEXTOS:
                _contextos_manuais.pop(next(iter(_contextos_manuais)))
            _contextos_manuais[t["id_mensagem"]] = cabecalhos
        log.info("TAREFA %s (%s) aguardando resposta manual", t["acao"], t["id_mensagem"])
        return JSONResponse(
            {"aceita": True, "id_mensagem": t["id_mensagem"], "modo": "manual"}, status_code=202
        )
    variante = modelos.escolher_variante(AGENTE, t, (armazem.get("variantes") or {}).get(t["acao"]))
    try:
        resultado = modelos.montar_resultado(AGENTE, t, variante)
    except (KeyError, ValidationError) as exc:
        armazem.atualizar(t["id_mensagem"], status="erro", resultado={"erro": str(exc)})
        return JSONResponse({"erro": f"modelo de resposta inválido: {exc}"}, status_code=500)
    atraso = float(armazem.get("atraso", 0) or 0)
    if atraso:
        await asyncio.sleep(atraso)
    armazem.atualizar(
        t["id_mensagem"],
        status="respondida",
        resultado=resultado,
        variante=variante,
        enviado_em=agora(),
        resposta_a0={"http": 200, "via": "resposta síncrona"},
    )
    log.info("TAREFA %s respondida automaticamente (%s)", t["acao"], variante)
    return JSONResponse(resultado)


@app.get("/saude")
def saude():
    return {
        "ok": True,
        "agente": AGENTE,
        "versao": VERSAO,
        "modo": modo(),
        "tarefas_pendentes": armazem.pendentes(),
        "situacao_cadastro": armazem.get("situacao"),
    }


@app.get("/cartao")
def ver_cartao():
    return cartao()


# ----------------------------------------------------------------------- envio manual
async def enviar_resultado(id_mensagem: str, variante: str | None = None, corpo: dict | None = None) -> dict:
    """Monta (do modelo ou do JSON editado), valida e envia o RESULTADO ao A0 (forma assíncrona)."""
    reg = armazem.obter(id_mensagem)
    if not reg:
        raise KeyError("tarefa não encontrada")
    resultado = modelos.montar_resultado(AGENTE, reg["tarefa"], variante, corpo)
    token = armazem.get("token")
    try:
        with obs.continuar_trace(_contextos_manuais.get(id_mensagem, {})):
            with obs.operacao(f"{AGENTE} · enviar resultado", tipo="agent", metrica=None) as op:
                headers = {"Authorization": f"Bearer {token}", **obs.cabecalhos_rastreamento()}
                async with httpx.AsyncClient(timeout=30, transport=transporte) as cliente:
                    r = await cliente.post(f"{A0_URL}/agentes/resultados", json=resultado, headers=headers)
                op.registrar(
                    {"status_http": r.status_code},
                    erro=f"HTTP {r.status_code}" if r.status_code >= 400 else None,
                )
        try:
            corpo_resp = r.json()
        except ValueError:
            corpo_resp = {"texto": r.text[:500]}
        resposta = {"http": r.status_code, "corpo": corpo_resp}
        status = "respondida" if r.status_code < 300 else "erro"
    except httpx.HTTPError as exc:
        resposta, status = {"http": None, "erro": f"sem contato com o A0: {exc.__class__.__name__}"}, "erro"
    armazem.atualizar(
        id_mensagem,
        status=status,
        resultado=resultado,
        variante=variante or "editado",
        enviado_em=agora(),
        resposta_a0=resposta,
    )
    return {"status": status, "resposta_a0": resposta, "resultado": resultado}


# ----------------------------------------------------------------------- API JSON (testes)
@app.get("/api/tarefas")
def api_tarefas(limite: int = 100):
    return armazem.listar(limite)


@app.get("/api/tarefas/{id_mensagem}")
def api_tarefa(id_mensagem: str):
    reg = armazem.obter(id_mensagem)
    if not reg:
        return JSONResponse({"erro": "não encontrada"}, status_code=404)
    reg.pop("arquivo", None)
    return reg


@app.post("/api/tarefas/{id_mensagem}/enviar")
async def api_enviar(id_mensagem: str, request: Request):
    dados = await request.json() if (await request.body()) else {}
    try:
        return await enviar_resultado(id_mensagem, dados.get("variante"), dados.get("corpo"))
    except KeyError as exc:
        return JSONResponse({"erro": str(exc)}, status_code=404)
    except ValidationError as exc:
        return JSONResponse({"erro": "RESULTADO inválido", "detalhes": _erros(exc)}, status_code=422)


@app.post("/api/config")
async def api_config(request: Request):
    dados = await request.json()
    if dados.get("modo") in ("automatico", "manual"):
        armazem.set("modo", dados["modo"])
        acordar.set()
    if "atraso" in dados:
        armazem.set("atraso", max(0.0, min(10.0, float(dados["atraso"]))))
    if isinstance(dados.get("variantes"), dict):
        armazem.set("variantes", {**(armazem.get("variantes") or {}), **dados["variantes"]})
    if dados.get("limpar"):
        armazem.limpar()
    return {"modo": modo(), "atraso": armazem.get("atraso", 0), "variantes": armazem.get("variantes") or {}}


@app.get("/api/estado")
def api_estado():
    return {
        "agente": AGENTE,
        "situacao": armazem.get("situacao"),
        "ultimo_sinal": armazem.get("ultimo_sinal"),
        "ultimo_erro": armazem.get("ultimo_erro"),
        "tem_token": bool(armazem.get("token")),
        "modo": modo(),
    }


# ----------------------------------------------------------------------- console (HTMX)
def _contexto_cabecalho() -> dict:
    return {
        "situacao": armazem.get("situacao"),
        "ultimo_sinal": armazem.get("ultimo_sinal"),
        "ultimo_erro": armazem.get("ultimo_erro"),
        "modo": modo(),
        "atraso": armazem.get("atraso", 0),
        "pendentes": armazem.pendentes(),
        "a0_url": A0_URL,
    }


def _padroes_efetivos() -> dict:
    escolhidas = armazem.get("variantes") or {}
    return {a: escolhidas.get(a) or modelos.padroes(AGENTE).get(a) for a in modelos.acoes(AGENTE)}


def _opcoes_variantes(acao: str) -> list[str]:
    virtuais = [
        v for v in ("conforme_decisao", "conforme_intencao") if modelos.padroes(AGENTE).get(acao) == v
    ]
    return virtuais + modelos.variantes(AGENTE, acao)


@app.get("/", response_class=HTMLResponse)
def console(request: Request):
    return templates.TemplateResponse(
        request,
        "console.html",
        {
            **_contexto_cabecalho(),
            "tarefas": armazem.listar(),
            "padroes": _padroes_efetivos(),
            "opcoes": {a: _opcoes_variantes(a) for a in modelos.acoes(AGENTE)},
        },
    )


@app.get("/parcial/cabecalho", response_class=HTMLResponse)
def parcial_cabecalho(request: Request):
    return templates.TemplateResponse(request, "_cabecalho.html", _contexto_cabecalho())


@app.get("/parcial/tarefas", response_class=HTMLResponse)
def parcial_tarefas(request: Request):
    return templates.TemplateResponse(request, "_lista.html", {"tarefas": armazem.listar()})


@app.get("/parcial/tarefas/{id_mensagem}", response_class=HTMLResponse)
def parcial_detalhe(request: Request, id_mensagem: str, variante: str | None = None):
    reg = armazem.obter(id_mensagem)
    if not reg:
        return HTMLResponse('<p class="text-sm text-slate-500">Tarefa não encontrada.</p>', status_code=404)
    acao = reg["tarefa"]["acao"]
    escolhida = variante or modelos.escolher_variante(
        AGENTE, reg["tarefa"], (armazem.get("variantes") or {}).get(acao)
    )
    corpo = modelos.corpo_editavel(AGENTE, reg["tarefa"], escolhida)
    reg.pop("arquivo", None)
    return templates.TemplateResponse(
        request,
        "_detalhe.html",
        {
            "t": reg,
            "variantes": modelos.variantes(AGENTE, acao),
            "escolhida": escolhida,
            "corpo": json.dumps(corpo, ensure_ascii=False, indent=2),
        },
    )


@app.get("/parcial/corpo/{id_mensagem}", response_class=HTMLResponse)
def parcial_corpo(request: Request, id_mensagem: str, variante: str):
    reg = armazem.obter(id_mensagem)
    corpo = modelos.corpo_editavel(AGENTE, reg["tarefa"], variante) if reg else {}
    return templates.TemplateResponse(
        request, "_editor.html", {"corpo": json.dumps(corpo, ensure_ascii=False, indent=2)}
    )


@app.get("/tarefas/{id_mensagem}/arquivo")
def ver_arquivo(id_mensagem: str):
    reg = armazem.obter(id_mensagem)
    if not reg or not reg.get("arquivo"):
        return Response(status_code=404)
    return Response(reg["arquivo"], media_type=reg.get("arquivo_mime") or "application/octet-stream")


@app.post("/parcial/tarefas/{id_mensagem}/enviar", response_class=HTMLResponse)
async def console_enviar(request: Request, id_mensagem: str, corpo: str = Form(...)):
    try:
        dados = json.loads(corpo)
        r = await enviar_resultado(id_mensagem, corpo=dados)
        msg = (
            ("ok", f"RESULTADO enviado. O A0 respondeu HTTP {r['resposta_a0'].get('http')}.")
            if r["status"] == "respondida"
            else ("erro", f"O A0 não aceitou: {json.dumps(r['resposta_a0'], ensure_ascii=False)[:300]}")
        )
    except json.JSONDecodeError as exc:
        msg = ("erro", f"JSON inválido: {exc}")
    except ValidationError as exc:
        msg = ("erro", "RESULTADO inválido: " + "; ".join(f"{e['campo']}: {e['erro']}" for e in _erros(exc)))
    resposta = parcial_detalhe(request, id_mensagem)
    resposta.headers["HX-Trigger"] = json.dumps({"aviso": {"tipo": msg[0], "texto": msg[1]}})
    return resposta


@app.post("/parcial/modo", response_class=HTMLResponse)
def console_modo(request: Request, modo_novo: str = Form(..., alias="modo")):
    if modo_novo in ("automatico", "manual"):
        armazem.set("modo", modo_novo)
        acordar.set()  # manda um sinal já, para o A0 saber do modo
    return parcial_cabecalho(request)


@app.post("/parcial/atraso", response_class=HTMLResponse)
def console_atraso(request: Request, atraso: float = Form(0)):
    armazem.set("atraso", max(0.0, min(10.0, atraso)))
    return parcial_cabecalho(request)


@app.post("/parcial/variante", response_class=HTMLResponse)
def console_variante(acao: str = Form(...), variante: str = Form(...)):
    armazem.set("variantes", {**(armazem.get("variantes") or {}), acao: variante})
    return HTMLResponse(
        "",
        headers={
            "HX-Trigger": json.dumps({"aviso": {"tipo": "ok", "texto": f"Padrão de {acao}: {variante}"}})
        },
    )


@app.post("/parcial/recadastrar", response_class=HTMLResponse)
def console_recadastrar(request: Request):
    armazem.set("token", None)
    armazem.set("situacao", "reenviando")
    acordar.set()
    return parcial_cabecalho(request)


@app.post("/parcial/limpar", response_class=HTMLResponse)
def console_limpar(request: Request):
    armazem.limpar()
    return parcial_tarefas(request)
