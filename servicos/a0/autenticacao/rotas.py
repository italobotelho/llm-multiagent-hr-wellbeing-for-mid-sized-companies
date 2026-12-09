"""Rotas de entrada: login, sair, aviso de privacidade e troca de senha.

Tabelas: cadastro.usuario (falhas, bloqueio, aceite, senha), orquestracao.sessao, orquestracao.log_acesso.
Mesma mensagem para senha errada, usuário inexistente e conta bloqueada (não revela quem existe).
"""

from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sinergia_comum import tempo

from .. import auditoria, bd, parametros, seguranca
from ..web.visual import INICIO, pagina
from . import senhas, sessao
from .permissoes import csrf, exigir

rotas = APIRouter(dependencies=[Depends(csrf)])
MENSAGEM_FALHA = "Usuário ou senha inválidos. Depois de 5 tentativas o acesso fica bloqueado por 15 minutos."


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _cookie_seguro(request: Request) -> bool:
    return request.url.scheme == "https"


@rotas.get("/entrar")
def tela_entrar(request: Request, proximo: str = "/"):
    if getattr(request.state, "usuario", None):
        return RedirectResponse(INICIO[request.state.usuario["perfil"]], status_code=303)
    token = request.cookies.get("sinergia_csrf") or seguranca.aleatorio(24)
    r = pagina(request, "paginas/entrar.html", {"csrf": token, "proximo": proximo})
    r.set_cookie("sinergia_csrf", token, httponly=True, samesite="lax", secure=_cookie_seguro(request))
    return r


@rotas.post("/entrar")
def entrar(request: Request, login: str = Form(...), senha: str = Form(...), proximo: str = Form("/")):
    login = login.strip().lower()
    u = bd.linha("SELECT * FROM cadastro.usuario WHERE lower(login) = :l", l=login)
    agora = tempo.agora()
    ip = _ip(request)
    falhar = None
    if not u or not u["ativo"]:
        senhas.conferir(None, senha)  # mesmo custo de tempo
        falhar = "usuário inexistente ou inativo"
    elif u["bloqueado_ate"] and u["bloqueado_ate"] > agora:
        falhar = "bloqueado"
    elif not senhas.conferir(u["senha_hash"], senha):
        falhar = "senha errada"
        limite = parametros.obter("login_falhas_bloqueio", 5)
        falhas = u["falhas_login"] + 1
        bloqueio = (
            agora + timedelta(minutes=parametros.obter("login_bloqueio_min", 15))
            if falhas >= limite
            else None
        )
        bd.executar(
            "UPDATE cadastro.usuario SET falhas_login = :f, bloqueado_ate = :b WHERE id_usuario = :u",
            f=0 if bloqueio else falhas,
            b=bloqueio,
            u=u["id_usuario"],
        )
        if bloqueio:
            auditoria.acesso(
                "LOGIN_BLOQUEIO",
                id_usuario=u["id_usuario"],
                login=login,
                ip=ip,
                detalhe={"ate": bloqueio.isoformat(), "falhas": falhas},
            )
    if falhar:
        auditoria.acesso(
            "LOGIN_FALHA",
            id_usuario=u["id_usuario"] if u else None,
            login=login,
            ip=ip,
            detalhe={"motivo": falhar},
        )
        return pagina(
            request,
            "paginas/entrar.html",
            {"erro": MENSAGEM_FALHA, "login": login, "proximo": proximo},
            status_code=401,
        )
    bd.executar(
        "UPDATE cadastro.usuario SET falhas_login = 0, bloqueado_ate = NULL WHERE id_usuario = :u",
        u=u["id_usuario"],
    )
    valor, _ = sessao.criar(u["id_usuario"], ip, request.headers.get("user-agent"))
    auditoria.acesso("LOGIN_OK", id_usuario=u["id_usuario"], login=login, ip=ip)
    destino = (
        proximo if proximo.startswith("/") and not proximo.startswith("//") and proximo != "/entrar" else "/"
    )
    if destino == "/":
        destino = INICIO[u["perfil"]]
    r = RedirectResponse(destino, status_code=303)
    r.set_cookie(
        sessao.COOKIE,
        valor,
        httponly=True,
        samesite="lax",
        secure=_cookie_seguro(request),
        max_age=parametros.obter("sessao_horas", 8) * 3600,
    )
    r.delete_cookie("sinergia_csrf")
    return r


@rotas.post("/sair")
def sair(request: Request):
    u = getattr(request.state, "usuario", None)
    sessao.encerrar(request.cookies.get(sessao.COOKIE))
    if u:
        auditoria.acesso("LOGOUT", id_usuario=u["id_usuario"], login=u["login"], ip=_ip(request))
    r = RedirectResponse("/entrar", status_code=303)
    r.delete_cookie(sessao.COOKIE)
    return r


@rotas.get("/privacidade")
def tela_privacidade(request: Request, u: dict = Depends(exigir(permitir_pendente=True))):
    return pagina(request, "paginas/privacidade.html", {"ja_aceitou": bool(u["aceitou_privacidade_em"])})


@rotas.post("/privacidade")
def aceitar_privacidade(request: Request, u: dict = Depends(exigir(permitir_pendente=True))):
    forcar = (
        u["perfil"] == "COLABORADOR"
        and not u["aceitou_privacidade_em"]
        and parametros.obter("forcar_troca_senha_colaborador", False)
    )
    bd.executar(
        """UPDATE cadastro.usuario SET aceitou_privacidade_em = COALESCE(aceitou_privacidade_em, now()),
                   trocar_senha = trocar_senha OR :f WHERE id_usuario = :u""",
        f=bool(forcar),
        u=u["id_usuario"],
    )
    auditoria.acesso("PRIVACIDADE_ACEITA", id_usuario=u["id_usuario"], login=u["login"], ip=_ip(request))
    return RedirectResponse("/trocar-senha" if forcar else INICIO[u["perfil"]], status_code=303)


@rotas.get("/trocar-senha")
def tela_trocar_senha(request: Request, u: dict = Depends(exigir(permitir_pendente=True))):
    return pagina(request, "paginas/trocar_senha.html", {"obrigatoria": u["trocar_senha"]})


@rotas.post("/trocar-senha")
def trocar_senha(
    request: Request,
    atual: str = Form(...),
    nova: str = Form(...),
    confirmacao: str = Form(...),
    u: dict = Depends(exigir(permitir_pendente=True)),
):
    hash_atual = bd.valor("SELECT senha_hash FROM cadastro.usuario WHERE id_usuario = :u", u=u["id_usuario"])
    erro = None
    if not senhas.conferir(hash_atual, atual):
        erro = "A senha atual não confere."
    elif nova != confirmacao:
        erro = "A confirmação é diferente da senha nova."
    elif nova == atual:
        erro = "A senha nova precisa ser diferente da atual."
    else:
        erro = senhas.senha_aceitavel(nova)
    if erro:
        return pagina(
            request,
            "paginas/trocar_senha.html",
            {"obrigatoria": u["trocar_senha"], "erro": erro},
            status_code=400,
        )
    bd.executar(
        "UPDATE cadastro.usuario SET senha_hash = :h, trocar_senha = false WHERE id_usuario = :u",
        h=senhas.gerar_hash(nova),
        u=u["id_usuario"],
    )
    auditoria.acesso("SENHA_ALTERADA", id_usuario=u["id_usuario"], login=u["login"], ip=_ip(request))
    destino = (
        "/privacidade"
        if u["perfil"] == "COLABORADOR" and not u["aceitou_privacidade_em"]
        else INICIO[u["perfil"]]
    )
    r = RedirectResponse(destino, status_code=303)
    return r
