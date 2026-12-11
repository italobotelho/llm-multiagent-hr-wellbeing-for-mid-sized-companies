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
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sinergia_comum.config import carregar
from sinergia_comum.logs import configurar
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.middleware.base import BaseHTTPMiddleware

from . import bd
from .api import agentes as api_agentes
from .autenticacao import sessao
from .autenticacao.permissoes import PrecisaCompletar, PrecisaEntrar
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
        if not request.url.path.startswith(
            ("/static", "/agentes/", "/arquivos/", "/saude", "/amostras-teste")
        ):
            request.state.usuario = await run_in_threadpool(
                sessao.carregar, request.cookies.get(sessao.COOKIE)
            )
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
def amostras_teste():
    """Página leve somente leitura para download dos atestados sintéticos da turma na LAN."""
    return HTMLResponse(
        """<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Atestados Sintéticos de Teste — SinergIA 2</title>
  <style>
    body{font-family:system-ui,-apple-system,sans-serif;max-width:680px;margin:2rem auto;padding:0 1rem;color:#0f172a;background:#f8fafc}
    .alerta{background:#fef3c7;border:2px solid #d97706;border-radius:10px;padding:1rem;margin-bottom:1.5rem;font-weight:600}
    .card{background:#fff;border:1px solid #cbd5e1;border-radius:10px;padding:1.25rem;margin-bottom:1rem}
    .btn{display:inline-block;margin:.35rem .5rem 0 0;padding:.65rem 1rem;background:#0f172a;color:#fff;text-decoration:none;border-radius:8px;font-weight:600}
    .btn.sec{background:#334155}
    h1{font-size:1.45rem;margin:0 0 .5rem} h2{font-size:1.1rem;margin:0 0 .35rem} p{margin:.35rem 0;color:#334155}
  </style>
</head>
<body>
  <h1>SinergIA 2 — Atestados Sintéticos de Teste (Etapa 4)</h1>
  <div class="alerta">LGPD — TESTE FICTÍCIO: Documentos 100% fictícios para teste — nunca envie fotos de atestados reais, CPF ou doenças reais.</div>
  <div class="card">
    <h2>1. Atestado legível (recomendado na Etapa 4)</h2>
    <p>Documento sintético nítido com CRM fictício válido do ambiente de testes.</p>
    <a class="btn" href="/static/amostras_turma/atestado_turma_legivel.png" download>Baixar PNG legível</a>
    <a class="btn sec" href="/static/amostras_turma/atestado_turma_legivel.pdf" download>Baixar PDF legível</a>
  </div>
  <div class="card">
    <h2>2. Atestado parcialmente ilegível / divergente (opcional)</h2>
    <p>Simula rasura e divergência de dias para validar o encaminhamento à conferência humana.</p>
    <a class="btn" href="/static/amostras_turma/atestado_turma_ilegivel_divergente.png" download>Baixar PNG divergente</a>
    <a class="btn sec" href="/static/amostras_turma/atestado_turma_ilegivel_divergente.pdf" download>Baixar PDF divergente</a>
  </div>
  <p><a href="/chat">Voltar para o Chat do SinergIA 2</a></p>
</body>
</html>"""
    )


app.include_router(api_agentes.rotas)
app.include_router(rotas_login)
for r in rotas_registradas():
    app.include_router(r)
logging.getLogger("a0").info("rotas carregadas")
