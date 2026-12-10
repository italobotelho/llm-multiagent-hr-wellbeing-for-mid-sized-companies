"""Página do chat de dados do RH (usa chat_rh/servico.py)."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from ..autenticacao.permissoes import csrf, exigir
from ..chat_rh import servico
from ..grafo import mensagens
from .visual import pagina, parcial

rotas = APIRouter(dependencies=[Depends(csrf)])
RH = exigir("RH")
SUGESTOES = [
    "Qual o absenteísmo por setor este mês?",
    "Quais alertas estão abertos?",
    "O que diz a política de férias sobre dividir?",
    "Fechar a conversa 4",
]


def _ctx(conv: dict, msgs: list[dict], **extra) -> dict:
    esperando = [
        m["id_mensagem"]
        for m in msgs
        if m["tipo"] == "AGUARDANDO"
        or (m["dados"] or {}).get("acao_proposta", {}).get("executada") is None
        and (m["dados"] or {}).get("acao_proposta")
    ]
    return {
        "conversa": conv,
        "msgs": msgs,
        "estados_caso": {},
        "menu_assuntos": [],
        "ultimo_campos": None,
        "base_chat": "/rh/chat",
        "depois": msgs[-1]["id_mensagem"] if msgs else 0,
        "esperando": esperando,
        "sugestoes": SUGESTOES,
        **extra,
    }


@rotas.get("/rh/chat")
def tela(request: Request, u: dict = Depends(RH)):
    conv = mensagens.conversa_ativa(u["id_usuario"], "RH")
    msgs = mensagens.ultimas(conv["id_conversa"])
    if not msgs:
        mensagens.publicar(conv["id_conversa"], "A0", servico.AJUDA)
        msgs = mensagens.ultimas(conv["id_conversa"])
    return pagina(request, "paginas/rh_chat.html", _ctx(conv, msgs))


@rotas.get("/rh/chat/novas")
def novas(request: Request, depois: int = 0, esperando_ids: str = "", u: dict = Depends(RH)):
    conv = mensagens.conversa_ativa(u["id_usuario"], "RH")
    todas = mensagens.ultimas(conv["id_conversa"])
    ctx = _ctx(conv, todas)
    antes = {int(x) for x in esperando_ids.split(",") if x.isdigit()}
    ctx["atualizar"] = [
        m for m in todas if m["id_mensagem"] in antes - set(ctx["esperando"]) and m["id_mensagem"] <= depois
    ]
    ctx["msgs"] = [m for m in todas if m["id_mensagem"] > depois]
    ctx["depois"] = max(depois, todas[-1]["id_mensagem"] if todas else 0)
    return parcial(request, "parciais/chat_novas.html", ctx)


@rotas.post("/rh/chat/mensagem")
def mensagem(texto: str = Form(""), u: dict = Depends(RH)):
    if texto.strip():
        servico.responder(u, texto)
    return HTMLResponse("", headers={"HX-Trigger": "novas"})


@rotas.post("/rh/chat/executar")
def executar(id_mensagem: int = Form(...), u: dict = Depends(RH)):
    texto = servico.executar(u, id_mensagem, True)
    return HTMLResponse(
        "", headers={"HX-Trigger": json.dumps({"novas": True, "aviso": {"tipo": "info", "texto": texto}})}
    )


@rotas.post("/rh/chat/cancelar")
def cancelar(id_mensagem: int = Form(...), u: dict = Depends(RH)):
    texto = servico.executar(u, id_mensagem, False)
    return HTMLResponse(
        "", headers={"HX-Trigger": json.dumps({"novas": True, "aviso": {"tipo": "info", "texto": texto}})}
    )


@rotas.post("/rh/chat/nova")
def nova(u: dict = Depends(RH)):
    mensagens.nova_conversa(u["id_usuario"], "RH")
    return RedirectResponse("/rh/chat", status_code=303)
