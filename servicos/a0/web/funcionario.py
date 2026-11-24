"""Portal do funcionário (provisório na Fase 4)."""

from fastapi import APIRouter

from .visual import pagina

rotas = APIRouter()


def tela_inicio(request, u):
    return pagina(request, "paginas/erro.html", {"codigo": "Olá", "titulo_erro": "Portal do funcionário", "mensagem": "Em construção."})
