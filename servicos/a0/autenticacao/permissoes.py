"""Autorização no servidor (por perfil e recurso) e proteção CSRF.

- `usuario_atual(request)`: o usuário da sessão (carregado pelo middleware) ou None.
- `exigir(*perfis)`: dependência que devolve o usuário ou responde 401/403.
- `csrf`: dependência de roteador; confere o token em todo POST/PUT/PATCH/DELETE.
Regras de dados (gestor só vê os seus setores, grupo mínimo, nunca CID) ficam nas consultas.
"""

from __future__ import annotations

import hmac

from fastapi import HTTPException, Request

PERFIS = ("COLABORADOR", "RH", "GESTOR", "TST", "AUDITOR", "ADMIN")
INTERNOS = ("RH", "GESTOR", "TST", "AUDITOR", "ADMIN")


class PrecisaEntrar(Exception):
    """Sem sessão: páginas vão para /entrar; HTMX recebe HX-Redirect."""


class PrecisaCompletar(Exception):
    """Sessão válida, mas falta trocar a senha ou aceitar o aviso de privacidade."""

    def __init__(self, destino: str):
        self.destino = destino


def usuario_atual(request: Request) -> dict | None:
    return getattr(request.state, "usuario", None)


def exigir(*perfis: str, permitir_pendente: bool = False):
    def dependencia(request: Request) -> dict:
        u = usuario_atual(request)
        if u is None:
            raise PrecisaEntrar()
        if not permitir_pendente:
            if u["trocar_senha"]:
                raise PrecisaCompletar("/trocar-senha")
            if u["perfil"] == "COLABORADOR" and not u["aceitou_privacidade_em"]:
                raise PrecisaCompletar("/privacidade")
        if perfis and u["perfil"] not in perfis:
            raise HTTPException(status_code=403, detail="Você não tem permissão para ver esta página.")
        return u

    return dependencia


async def csrf(request: Request) -> None:
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    u = usuario_atual(request)
    esperado = u["csrf"] if u else request.cookies.get("sinergia_csrf")
    enviado = request.headers.get("x-csrf-token")
    if not enviado:
        tipo = request.headers.get("content-type", "")
        if "form" in tipo:
            enviado = (await request.form()).get("csrf")
    if not esperado or not enviado or not hmac.compare_digest(str(esperado), str(enviado)):
        raise HTTPException(
            status_code=403, detail="Sessão expirada ou formulário inválido. Recarregue a página."
        )
