"""Mensagens de quem não é do RH (funcionário, gestor, TST, auditor): avisos do sistema (entregas no painel)
e conversas com o RH (caixa do RH). Também o link "marcar como lida" dos e-mails.

Tabelas: orquestracao.entrega, conversa_humana, mensagem_humana.
"""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse

from .. import bd, seguranca
from ..autenticacao.permissoes import csrf, exigir
from ..entrega import servico as entrega
from .visual import pagina, parcial, templates

rotas = APIRouter(dependencies=[Depends(csrf)])
PESSOA = exigir("COLABORADOR", "GESTOR", "TST", "AUDITOR")


def _avisos(u: dict, limite: int = 60) -> list[dict]:
    return bd.linhas(
        """SELECT * FROM orquestracao.entrega WHERE destinatario = :u AND canal = 'PAINEL'
                        AND status IN ('ENTREGUE', 'ENVIADA', 'LIDA') ORDER BY COALESCE(entregue_em, criada_em) DESC, id_entrega DESC
                        LIMIT :l""",
        u=u["id_usuario"],
        l=limite,
    )


def _conversas(u: dict) -> list[dict]:
    return bd.linhas(
        """SELECT ch.*, (SELECT texto FROM orquestracao.mensagem_humana m WHERE m.id_conversa_humana = ch.id_conversa_humana
                        ORDER BY id_mensagem_humana DESC LIMIT 1) AS ultima
                        FROM orquestracao.conversa_humana ch WHERE id_solicitante = :u AND origem <> 'SENSIVEL'
                        ORDER BY atualizada_em DESC""",
        u=u["id_usuario"],
    )


def _conversa(u: dict, idch: int) -> dict:
    ch = bd.linha(
        "SELECT * FROM orquestracao.conversa_humana WHERE id_conversa_humana = :i AND id_solicitante = :u",
        i=idch,
        u=u["id_usuario"],
    )
    if not ch:
        raise HTTPException(404, "Conversa não encontrada.")
    ch["mensagens"] = bd.linhas(
        """SELECT m.*, a.nome_exibicao FROM orquestracao.mensagem_humana m LEFT JOIN cadastro.usuario a
                                   ON a.id_usuario = m.id_autor WHERE id_conversa_humana = :i ORDER BY id_mensagem_humana""",
        i=idch,
    )
    return ch


@rotas.get("/mensagens")
def tela_mensagens(request: Request, conversa: int | None = None, u: dict = Depends(PESSOA)):
    aberta = None
    if conversa:
        aberta = _conversa(u, conversa)
        bd.executar(
            "UPDATE orquestracao.conversa_humana SET lida_solicitante = true WHERE id_conversa_humana = :i",
            i=conversa,
        )
    return pagina(
        request,
        "paginas/mensagens.html",
        {"avisos": _avisos(u), "conversas": _conversas(u), "aberta": aberta},
    )


@rotas.get("/mensagens/nova-form")
def nova_form(request: Request, u: dict = Depends(PESSOA)):
    return parcial(request, "parciais/conversa_nova.html", {})


@rotas.get("/mensagens/aviso/{id_entrega}")
def ver_aviso(request: Request, id_entrega: int, u: dict = Depends(PESSOA)):
    e = bd.linha(
        "SELECT * FROM orquestracao.entrega WHERE id_entrega = :i AND destinatario = :u AND canal = 'PAINEL'",
        i=id_entrega,
        u=u["id_usuario"],
    )
    if not e:
        raise HTTPException(404, "Aviso não encontrado.")
    entrega.marcar_lida(id_entrega, u["id_usuario"])
    e["status"] = "LIDA"
    return parcial(request, "parciais/aviso_detalhe.html", {"e": e})


@rotas.get("/mensagens/conversa/{idch}")
def ver_conversa(request: Request, idch: int, u: dict = Depends(PESSOA)):
    ch = _conversa(u, idch)
    bd.executar(
        "UPDATE orquestracao.conversa_humana SET lida_solicitante = true WHERE id_conversa_humana = :i",
        i=idch,
    )
    return parcial(request, "parciais/conversa_humana.html", {"ch": ch, "lado": "pessoa"})


@rotas.post("/mensagens/conversa/{idch}/responder")
def responder(request: Request, idch: int, texto: str = Form(...), u: dict = Depends(PESSOA)):
    _conversa(u, idch)
    texto = texto.strip()[:3000]
    if texto:
        with bd.transacao() as con:
            bd.executar(
                "INSERT INTO orquestracao.mensagem_humana (id_conversa_humana, id_autor, do_rh, texto) VALUES (:i, :u, false, :t)",
                con,
                i=idch,
                u=u["id_usuario"],
                t=texto,
            )
            bd.executar(
                """UPDATE orquestracao.conversa_humana SET status = 'ABERTA', lida_rh = false, atualizada_em = now()
                           WHERE id_conversa_humana = :i""",
                con,
                i=idch,
            )
    return parcial(request, "parciais/conversa_humana.html", {"ch": _conversa(u, idch), "lado": "pessoa"})


@rotas.post("/mensagens/nova")
def nova(request: Request, assunto: str = Form(...), texto: str = Form(...), u: dict = Depends(PESSOA)):
    assunto, texto = assunto.strip()[:120], texto.strip()[:3000]
    if not assunto or not texto:
        raise HTTPException(400, "Preencha o assunto e a mensagem.")
    with bd.transacao() as con:
        idch = bd.valor(
            """INSERT INTO orquestracao.conversa_humana (id_solicitante, assunto, origem, lida_rh)
                           VALUES (:u, :a, 'PESSOA', false) RETURNING id_conversa_humana""",
            con,
            u=u["id_usuario"],
            a=assunto,
        )
        bd.executar(
            "INSERT INTO orquestracao.mensagem_humana (id_conversa_humana, id_autor, do_rh, texto) VALUES (:i, :u, false, :t)",
            con,
            i=idch,
            u=u["id_usuario"],
            t=texto,
        )
    r = parcial(request, "parciais/conversa_humana.html", {"ch": _conversa(u, idch), "lado": "pessoa"})
    r.headers["HX-Trigger"] = json.dumps(
        {"aviso": {"tipo": "ok", "texto": f"Mensagem enviada ao RH (conversa nº {idch})."}}
    )
    return r


@rotas.get("/entregas/{id_entrega}/lida")
def lida_por_email(request: Request, id_entrega: int, token: str = ""):
    """Link do e-mail: marca como lida sem precisar entrar (token assinado)."""
    ok = seguranca.conferir("lida", id_entrega, token) and entrega.marcar_lida(id_entrega)
    html = templates.get_template("paginas/lida.html").render(ok=ok, usuario=None, csrf="")
    return HTMLResponse(html, status_code=200 if ok else 400)
