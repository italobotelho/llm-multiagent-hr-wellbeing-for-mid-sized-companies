"""Página inicial: o funcionário vê o portal; os demais perfis vão para a página de entrada deles."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse

from ..autenticacao.permissoes import csrf, exigir
from .visual import INICIO

rotas = APIRouter(dependencies=[Depends(csrf)])


@rotas.get("/")
def inicio(request: Request, u: dict = Depends(exigir())):
    if u["perfil"] != "COLABORADOR":
        return RedirectResponse(INICIO[u["perfil"]], status_code=303)
    from .funcionario import tela_inicio

    return tela_inicio(request, u)
