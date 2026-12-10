"""Interface do A1-Sinergia para o protocolo do orquestrador."""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import re
import secrets
from contextlib import asynccontextmanager
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from traceback import extract_tb
from urllib.parse import urlsplit

import httpx
import psycopg
from fastapi import FastAPI, HTTPException, Request
from sinergia_contratos import Resultado, Tarefa, acoes_do_agente, resultado_para

from .config import obter_config_a1
from .extrator_llm import MockLLM
from .ocr import permitir_diretorio_temporario
from .registro_a0 import ACOES_REGISTRO, DadosAtestado, RegistroA0, erro, resposta
from .repositorio import RepositorioA1Memoria
from .servico import ServicoA1

VERSAO = "0.7.0"
ACOES = ("a1.conversar", "a1.processar_documento", *ACOES_REGISTRO)
SUFIXOS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "application/pdf": ".pdf"}
log = logging.getLogger(__name__)


def cartao() -> dict:
    return {
        "agente": "A1",
        "nome": "A1 — Recepção de atestados (A1-Sinergia)",
        "versao": VERSAO,
        "protocolo": "sinergia/1",
        "transporte": "REST",
        "simulado": False,
        "modo": "automatico",
        "acoes": [item for item in acoes_do_agente("A1") if item["acao"] in ACOES],
    }


async def manter_cadastro(estado, url: str, codigo: str, endereco: dict) -> None:
    async with httpx.AsyncClient(timeout=10, trust_env=False) as cliente:
        while True:
            espera = 60
            try:
                if not estado.token:
                    resposta = await cliente.post(
                        f"{url}/agentes/registrar",
                        json={
                            "codigo_registro": codigo,
                            "cartao": cartao(),
                            "endereco": endereco,
                        },
                    )
                    resposta.raise_for_status()
                    dados = resposta.json()
                    salvar_token(estado, dados["token"])
                    estado.situacao = dados["situacao"]
                resposta = await cliente.post(
                    f"{url}/agentes/A1/sinal",
                    headers={"Authorization": f"Bearer {estado.token}"},
                    json={"versao": VERSAO, "modo": "automatico", "tarefas_pendentes": 0},
                )
                if resposta.status_code in (401, 403, 404):
                    salvar_token(estado, None)
                    estado.situacao = "sem_cadastro"
                    espera = 10
                else:
                    resposta.raise_for_status()
                    estado.situacao = resposta.json()["situacao"]
                    if estado.situacao == "AGUARDANDO_APROVACAO":
                        espera = 5
            except (httpx.HTTPError, OSError, ValueError, KeyError) as exc:
                estado.situacao = "sem_contato"
                log.warning("Falha no cadastro ou sinal do A1 (%s)", type(exc).__name__)
                espera = 10
            await asyncio.sleep(espera)


def salvar_token(estado, token: str | None) -> None:
    caminho = getattr(estado, "caminho_token", None)
    if caminho is not None:
        if token:
            temporario = caminho.with_suffix(".tmp")
            fd = os.open(temporario, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w") as arquivo:
                arquivo.write(token)
            temporario.replace(caminho)
        else:
            caminho.unlink(missing_ok=True)
    estado.token = token


def baixar_anexo(arquivo: dict, a0_url: str, pasta: Path, limite: int) -> dict:
    url = arquivo.get("url")
    mime = arquivo.get("mime")
    sha = arquivo.get("sha256")
    if (
        not isinstance(url, str)
        or not isinstance(mime, str)
        or mime not in SUFIXOS
        or not isinstance(sha, str)
        or not re.fullmatch(r"[0-9a-f]{64}", sha)
    ):
        raise ValueError("Metadados do anexo inválidos.")
    origem, destino = urlsplit(a0_url), urlsplit(url)
    if (
        (destino.scheme, destino.netloc) != (origem.scheme, origem.netloc)
        or destino.scheme not in ("http", "https")
        or destino.username is not None
        or not re.fullmatch(r"/arquivos/[0-9]+", destino.path)
        or destino.fragment
    ):
        raise ValueError("Endereço do anexo fora do A0 configurado.")

    caminho = pasta / ("atestado" + SUFIXOS[mime])
    hash_arquivo = hashlib.sha256()
    tamanho = 0
    with httpx.Client(timeout=20, trust_env=False) as cliente, cliente.stream("GET", url) as resposta:
        resposta.raise_for_status()
        with caminho.open("wb") as saida:
            for bloco in resposta.iter_bytes(chunk_size=65536):
                tamanho += len(bloco)
                if tamanho > limite:
                    raise ValueError("O anexo ultrapassa o tamanho permitido.")
                hash_arquivo.update(bloco)
                saida.write(bloco)
    if not tamanho or not secrets.compare_digest(hash_arquivo.hexdigest(), sha):
        raise ValueError("O arquivo recebido está vazio ou diverge do hash informado.")
    return {"arquivo_uri": str(caminho), "mime": mime, "sha256": sha}


def adaptar_resultado(tarefa: Tarefa, nativo: dict) -> Resultado:
    payload = nativo["payload"]
    extraido = payload.get("atestado_extraido")
    if isinstance(extraido, dict):
        periodo = extraido.get("periodo") or {}
        tipo = {
            "atestado_medico": "ATESTADO_MEDICO",
            "declaracao_comparecimento": "DECLARACAO_COMPARECIMENTO",
        }
        payload = {
            "atestado_extraido": {
                **{
                    campo: extraido.get(campo)
                    for campo in ("data_emissao", "profissional", "nome_no_documento")
                },
                **{campo: periodo.get(campo) for campo in ("inicio", "fim", "dias")},
                "tipo": tipo.get(extraido.get("tipo_documento")),
            },
            "divergencias": [
                {**divergencia, "campo": divergencia["campo"].removeprefix("periodo.")}
                for divergencia in payload.get("divergencias", [])
                if divergencia["campo"]
                in {"periodo.inicio", "periodo.fim", "periodo.dias", "nome_no_documento", "data_emissao"}
            ],
        }
    saidas = []
    for saida in nativo.get("saidas", []):
        destinatario = saida.get("para") or {}
        perfil = destinatario.get("perfil") or tarefa.contexto.perfil
        saidas.append(
            {
                "tipo": saida["tipo"],
                "titulo": "Recepção de atestados",
                "texto": saida["texto"],
                "para": {
                    "perfil": perfil.upper(),
                    "id_colaborador": tarefa.contexto.id_colaborador
                    if perfil.upper() == tarefa.contexto.perfil.upper()
                    else destinatario.get("id_colaborador"),
                },
                "sensivel": saida.get("sensivel", False),
            }
        )
    return resultado_para(
        tarefa,
        id_mensagem=nativo["id_mensagem"],
        status=nativo["status"],
        estado_proposto=nativo.get("estado_proposto"),
        payload=payload,
        saidas=saidas,
        eventos=[evento for evento in nativo.get("eventos", []) if evento["tipo"] != "atestado.extraido"],
        decisao=nativo.get("decisao"),
        erro=nativo.get("erro"),
    )


def criar_app(agente=None, agente_teste=None) -> FastAPI:
    @asynccontextmanager
    async def ciclo(app: FastAPI):
        config = replace(obter_config_a1(), politica_extrair_cid=False, politica_cid_modo="nao_extrair")
        estado = app.state
        estado.agente = (
            agente
            if agente is not None
            else ServicoA1(
                persistir_extracao=False,
                repositorio=RepositorioA1Memoria(),
                config=config,
                llm=MockLLM() if os.getenv("A1_MODO_LLM") == "mock" else None,
            )
        )
        estado.agente_teste = (
            agente_teste
            if agente_teste is not None
            else ServicoA1(
                persistir_extracao=False,
                repositorio=RepositorioA1Memoria(),
                llm=MockLLM(),
                config=config,
            )
        )
        estado.url = os.getenv("A0_URL", "").rstrip("/")
        caminho_token = os.getenv("A1_ARQUIVO_TOKEN")
        estado.caminho_token = Path(caminho_token) if caminho_token else None
        estado.token = (
            estado.caminho_token.read_text().strip()
            if estado.caminho_token and estado.caminho_token.is_file()
            else None
        )
        dsn = os.getenv("A1_DATABASE_DSN")
        estado.registro = (
            RegistroA0(dsn, os.getenv("A1_DATABASE_PASSWORD"), config.prazo_entrega_fisica_dias_uteis)
            if dsn
            else None
        )
        estado.situacao = "sem_cadastro"
        codigo = os.getenv("A1_CODIGO_REGISTRO") or os.getenv("CODIGO_REGISTRO")
        loop = None
        if estado.url and codigo:
            endereco = {
                "esquema": "http",
                "host": os.getenv("A1_HOST_PUBLICO", "a1-sinergia"),
                "porta": int(os.getenv("A1_PORTA_PUBLICA", "8101")),
            }
            loop = asyncio.create_task(manter_cadastro(estado, estado.url, codigo, endereco))
        try:
            yield
        finally:
            if loop is not None:
                loop.cancel()
                await asyncio.gather(loop, return_exceptions=True)

    app = FastAPI(title="A1-Sinergia — interface do A0", lifespan=ciclo)
    app.get("/cartao")(cartao)

    @app.get("/saude")
    def saude(request: Request) -> dict:
        return {
            "ok": True,
            "agente": "A1",
            "versao": VERSAO,
            "modo": "automatico",
            "tarefas_pendentes": 0,
            "situacao_cadastro": request.app.state.situacao,
        }

    @app.post("/tarefas", response_model=Resultado)
    def receber(tarefa: Tarefa, request: Request) -> Resultado:
        estado = request.app.state
        enviado = request.headers.get("Authorization", "").encode()
        if not estado.token or not secrets.compare_digest(enviado, f"Bearer {estado.token}".encode()):
            raise HTTPException(401, "Token do agente ausente ou inválido.")
        teste = (tarefa.correlacao.thread_id or "").startswith("teste:")
        # O A0 controla a aprovação ao despachar. O sinal é informativo e chega depois.
        if tarefa.destino != "A1":
            raise HTTPException(422, "A tarefa precisa ser destinada ao A1.")
        if tarefa.acao not in ACOES:
            return resultado_para(
                tarefa,
                status="ERRO",
                erro={
                    "codigo": "ACAO_INDISPONIVEL",
                    "mensagem": "Ação indisponível nesta etapa de integração.",
                },
            )
        if not teste and tarefa.contexto.id_colaborador is None:
            raise HTTPException(422, "A tarefa precisa identificar o colaborador.")

        dados = tarefa.model_dump(mode="json")
        # O registro inicial do A0 tem formato próprio e pode trazer só nome e origem.
        dados["registro_inicial"] = None
        dados["contexto"]["id_colaborador"] = 42 if teste else tarefa.contexto.id_colaborador
        dados["correlacao"]["id_tarefa"] = tarefa.correlacao.id_tarefa or dados["id_mensagem"]
        servico = estado.agente_teste if teste else estado.agente

        def processar(entrada: Tarefa) -> Resultado:
            mensagem = entrada.model_dump(mode="json")
            mensagem.update(registro_inicial=None)
            mensagem["contexto"] = dados["contexto"]
            mensagem["correlacao"]["id_tarefa"] = str(entrada.id_mensagem)
            with TemporaryDirectory(prefix="sinergia-a1-") as pasta:
                with permitir_diretorio_temporario(Path(pasta)):
                    arquivo = entrada.payload.get("arquivo")
                    if teste and isinstance(arquivo, dict) and arquivo.get("sha256") == "...":
                        amostra = Path(os.environ["A1_AMOSTRA_TESTE"])
                        mensagem["payload"] = {"arquivo_uri": str(amostra), "mime": "application/pdf"}
                    elif isinstance(arquivo, dict):
                        mensagem["payload"] = baixar_anexo(
                            arquivo, estado.url, Path(pasta), servico.config.max_arquivo_bytes
                        )
                    else:
                        raise ValueError("A tarefa precisa informar o anexo.")
                    return adaptar_resultado(entrada, servico.executar(mensagem))

        def avaliar_anexo() -> dict:
            avaliacao = Tarefa.model_validate(
                {
                    **tarefa.model_dump(mode="json"),
                    "acao": "a1.processar_documento",
                }
            )
            resultado = processar(avaliacao)
            if resultado.status == "ERRO":
                raise ValueError("Falha na avaliação documental.")
            return resultado.payload.get("atestado_extraido") or {}

        try:
            if tarefa.acao == "a1.conversar":
                return adaptar_resultado(tarefa, servico.executar(dados))
            if tarefa.acao == "a1.processar_documento":
                return processar(tarefa)
            if teste:
                if tarefa.acao in ("a1.confirmar", "a1.registrar_formulario"):
                    chave = (
                        "formulario" if tarefa.acao == "a1.registrar_formulario" else "atestado_confirmado"
                    )
                    DadosAtestado.model_validate(tarefa.payload.get(chave))
                return resposta(
                    tarefa,
                    payload={"teste": True},
                    texto="O A1 recebeu e verificou a tarefa de teste. Nenhum registro foi gravado.",
                )
            if estado.registro is None:
                return erro(tarefa, "BANCO_NAO_CONFIGURADO", "O banco do A1 não está configurado.")
            return estado.registro.executar(tarefa, avaliar_anexo)
        except psycopg.Error:
            log.error("Falha no banco da integração A1")
            return erro(
                tarefa,
                "BANCO_INDISPONIVEL",
                "Não foi possível concluir o registro no banco.",
                reprocessavel=True,
            )

        except httpx.HTTPError:
            return resultado_para(
                tarefa,
                status="ERRO",
                erro={
                    "codigo": "ANEXO_INDISPONIVEL",
                    "mensagem": "Não foi possível obter o anexo do A0.",
                    "reprocessavel": True,
                },
            )
        except (ValueError, KeyError) as exc:
            ponto = extract_tb(exc.__traceback__)[-1]
            log.warning("Tarefa do A1 recusada em %s:%s (%s)", ponto.name, ponto.lineno, type(exc).__name__)
            return resultado_para(
                tarefa,
                status="ERRO",
                erro={
                    "codigo": "TAREFA_INVALIDA",
                    "mensagem": "Não foi possível processar os dados da tarefa.",
                },
            )

    return app


app = criar_app()
