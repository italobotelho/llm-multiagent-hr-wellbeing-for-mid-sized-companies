"""Aplicação FastAPI do A0 — orquestrador do SinergIA 2.

Monta: arquivos estáticos, middleware (sessão + cabeçalhos de segurança), tratamento de erros,
rotas da API dos agentes e das páginas por perfil, o grafo da conversa (LangGraph) e o agendador.
Observabilidade opcional (pacote sinergia_observabilidade): métricas na porta interna 9464 e traces no Langfuse.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from urllib.parse import quote

import sinergia_observabilidade as obs
from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from sinergia_comum.config import carregar
from sinergia_comum.logs import configurar
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.middleware.base import BaseHTTPMiddleware

from . import amostras_teste, bd
from .api import agentes as api_agentes
from .autenticacao import sessao
from .autenticacao.permissoes import PrecisaCompletar, PrecisaEntrar, exigir
from .autenticacao.rotas import rotas as rotas_login
from .web import rotas_registradas
from .web.visual import BASE, pagina

log = configurar("a0")
obs.configurar("a0")  # observabilidade opcional (OBS_METRICAS / OBS_LANGFUSE); desligada = nada muda

CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
    "font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
)


@asynccontextmanager
async def ciclo(app: FastAPI):
    cfg = carregar()
    from .grafo import conversa

    conversa.iniciar()
    if cfg.agendador_ativo:
        from .agendador import agenda

        agenda.iniciar()
    log.info("A0 no ar (ambiente %s)", cfg.ambiente)
    yield
    if cfg.agendador_ativo:
        from .agendador import agenda

        agenda.parar()
    conversa.encerrar()
    obs.encerrar()


app = FastAPI(
    title="SinergIA 2 — A0 (orquestrador)",
    version="0.1.0",
    lifespan=ciclo,
    description="API do orquestrador. As páginas do frontend estão em /; a API dos agentes em /agentes/*.",
)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")


class Sessao(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request.state.usuario = None
        if not request.url.path.startswith(("/static", "/agentes/", "/arquivos/", "/saude")):
            request.state.usuario = await run_in_threadpool(
                sessao.carregar, request.cookies.get(sessao.COOKIE)
            )
        if request.url.path.startswith("/static/amostras_turma/"):
            return RedirectResponse("/amostras-teste", status_code=303)
        resposta = await call_next(request)
        resposta.headers.setdefault("X-Frame-Options", "DENY")
        resposta.headers.setdefault("X-Content-Type-Options", "nosniff")
        resposta.headers.setdefault("Referrer-Policy", "same-origin")
        if not request.url.path.startswith(("/docs", "/redoc", "/openapi")):
            resposta.headers.setdefault("Content-Security-Policy", CSP)
        if request.url.path.startswith("/static"):
            resposta.headers.setdefault("Cache-Control", "public, max-age=3600")
        return resposta


app.add_middleware(Sessao)
# Métricas HTTP e span nos RESULTADOS assíncronos dos agentes (só quando a observabilidade está ligada).
obs.instrumentar_app(app, rastrear=("/agentes/resultados",))
obs.registrar_verificacao("banco", lambda: bd.valor("SELECT 1"))


def _eh_api(request: Request) -> bool:
    return request.url.path.startswith(
        ("/agentes/", "/arquivos/", "/api/")
    ) or "application/json" in request.headers.get("accept", "")


@app.exception_handler(PrecisaEntrar)
async def _precisa_entrar(request: Request, exc: PrecisaEntrar):
    if _eh_api(request):
        return JSONResponse({"erro": "entre no sistema"}, status_code=401)
    destino = f"/entrar?proximo={quote(request.url.path)}"
    if request.headers.get("hx-request"):
        return HTMLResponse("", status_code=401, headers={"HX-Redirect": destino})
    return RedirectResponse(destino, status_code=303)


@app.exception_handler(PrecisaCompletar)
async def _precisa_completar(request: Request, exc: PrecisaCompletar):
    if request.headers.get("hx-request"):
        return HTMLResponse("", status_code=403, headers={"HX-Redirect": exc.destino})
    return RedirectResponse(exc.destino, status_code=303)


@app.exception_handler(HTTPException)
async def _http(request: Request, exc: HTTPException):
    if _eh_api(request):
        return JSONResponse({"erro": exc.detail}, status_code=exc.status_code)
    if request.headers.get("hx-request"):
        return HTMLResponse(
            f'<p class="text-sm text-red-600">{exc.detail}</p>',
            status_code=exc.status_code,
            headers={"X-Mensagem": quote(str(exc.detail))},
        )
    titulos = {403: "Acesso negado", 404: "Página não encontrada"}
    return pagina(
        request,
        "paginas/erro.html",
        {
            "codigo": exc.status_code,
            "titulo_erro": titulos.get(exc.status_code, "Erro"),
            "mensagem": exc.detail if exc.status_code != 404 else "O endereço não existe.",
        },
        status_code=exc.status_code,
    )


@app.get("/saude", tags=["saúde"])
def saude():
    """Saúde do A0 (usada pelo healthcheck do contêiner)."""
    try:
        bd.valor("SELECT 1")
        return {"ok": True, "servico": "a0", "banco": "ok"}
    except Exception as exc:  # noqa: BLE001
        return JSONResponse({"ok": False, "servico": "a0", "banco": str(exc)[:200]}, status_code=503)


@app.get("/amostras-teste", response_class=HTMLResponse, tags=["experimento"])
def pagina_amostras_teste(request: Request, u: dict = Depends(exigir("COLABORADOR"))):
    """Mostra amostras geradas para o colaborador autenticado, sem persistir documentos."""
    identidade = bd.linha(
        "SELECT nome FROM cadastro.colaborador WHERE id_colaborador = :id", id=u["id_colaborador"]
    )
    if not identidade:
        raise HTTPException(404, "Colaborador não encontrado.")
    nome = str(identidade["nome"])
    resposta = pagina(
        request,
        "paginas/amostras_teste.html",
        {"nome_colaborador": nome},
    )
    resposta.headers["Cache-Control"] = "private, no-store"
    return resposta


@app.get("/amostras-teste/{cenario}/{formato}", tags=["experimento"])
def baixar_amostra_teste(cenario: str, formato: str, u: dict = Depends(exigir("COLABORADOR"))):
    """Gera e devolve um PNG ou PDF sintético associado ao colaborador da sessão."""
    if cenario not in ("legivel", "divergente") or formato not in ("png", "pdf"):
        raise HTTPException(404, "Amostra não encontrada.")
    identidade = bd.linha(
        "SELECT nome FROM cadastro.colaborador WHERE id_colaborador = :id", id=u["id_colaborador"]
    )
    profissional = bd.linha(
        """SELECT nome, numero, uf FROM cadastro.profissional_saude
           WHERE ativo = true AND conselho = 'CRM' ORDER BY id_profissional LIMIT 1"""
    )
    clinica = bd.valor("SELECT nome FROM cadastro.clinica WHERE ativo = true ORDER BY id_clinica LIMIT 1")
    if not identidade or not profissional or not clinica:
        raise HTTPException(503, "Não foi possível preparar a amostra sintética.")
    conteudo = amostras_teste.gerar(
        str(identidade["nome"]), profissional, str(clinica), cenario == "divergente", formato
    )
    mime = "application/pdf" if formato == "pdf" else "image/png"
    nome_arquivo = f"atestado_sintetico_{cenario}.{formato}"
    return Response(
        conteudo,
        media_type=mime,
        headers={
            "Content-Disposition": f'attachment; filename="{nome_arquivo}"',
            "Cache-Control": "private, no-store",
        },
    )


app.include_router(api_agentes.rotas)
app.include_router(rotas_login)
for r in rotas_registradas():
    app.include_router(r)
logging.getLogger("a0").info("rotas carregadas")
