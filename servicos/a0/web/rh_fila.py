"""RH: fila de validação (seção 10.6) e caixa de mensagens com funcionários, gestores, TST e auditor.

Fila: casos em EM_VALIDACAO_RH com divergências, anexo (abrir o documento fica em log_acesso) e as decisões
Validar, Validar e adicionar à lista, Pedir correção, Rejeitar — cada uma chama a1.aplicar_decisao_rh e segue
os eventos. Caixa: responder gera o evento mensagem_rh.nova (→ a3.avisar_evento).
Tabelas: orquestracao.caso, conversa_humana, mensagem_humana; cadastro.profissional_saude/clinica (lista).
"""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Form, HTTPException, Request

from .. import arquivos, auditoria, bd, fundo
from ..agentes import cliente
from ..autenticacao.permissoes import csrf, exigir
from ..casos import eventos, processador
from ..entrega import servico as entrega
from .visual import pagina, parcial

rotas = APIRouter(dependencies=[Depends(csrf)])
RH = exigir("RH")


def _aviso(tipo: str, texto: str) -> dict:
    return {"HX-Trigger": json.dumps({"aviso": {"tipo": tipo, "texto": texto}})}


def _fila() -> list[dict]:
    return bd.linhas("""SELECT k.*, c.nome, c.matricula, s.nome AS setor,
                        (SELECT max(ocorrido_em) FROM orquestracao.caso_transicao t WHERE t.id_caso = k.id_caso AND t.para = 'EM_VALIDACAO_RH') AS desde,
                        EXISTS (SELECT 1 FROM orquestracao.tarefa_agente t WHERE t.id_caso = k.id_caso AND t.status = 'AGUARDANDO'
                                AND t.acao = 'a1.aplicar_decisao_rh') AS decisao_pendente
                        FROM orquestracao.caso k JOIN cadastro.colaborador c USING (id_colaborador) JOIN cadastro.setor s USING (id_setor)
                        WHERE k.estado = 'EM_VALIDACAO_RH' ORDER BY desde NULLS LAST, k.id_caso""")


def _caso(id_caso: int) -> dict:
    k = bd.linha(
        """SELECT k.*, c.nome, c.matricula, s.nome AS setor, g.nome AS cargo, a.nome_original AS anexo_nome, a.mime AS anexo_mime
                    FROM orquestracao.caso k JOIN cadastro.colaborador c USING (id_colaborador) JOIN cadastro.setor s USING (id_setor)
                    JOIN cadastro.cargo g USING (id_cargo) LEFT JOIN orquestracao.arquivo a ON a.id_arquivo = k.id_arquivo
                    WHERE k.id_caso = :c""",
        c=id_caso,
    )
    if not k:
        raise HTTPException(404, "Caso não encontrado.")
    k["linha"] = bd.linhas(
        "SELECT * FROM orquestracao.caso_transicao WHERE id_caso = :c ORDER BY ocorrido_em, id_transicao",
        c=id_caso,
    )
    return k


@rotas.get("/rh/fila")
def tela_fila(request: Request, abrir: int | None = None, u: dict = Depends(RH)):
    fila = _fila()
    return pagina(
        request,
        "paginas/rh_fila.html",
        {"fila": fila, "abrir": abrir or (fila[0]["id_caso"] if fila else None)},
    )


@rotas.get("/rh/fila/{id_caso}")
def detalhe_fila(request: Request, id_caso: int, u: dict = Depends(RH)):
    return parcial(request, "parciais/rh_fila_detalhe.html", {"k": _caso(id_caso)})


@rotas.get("/rh/casos/{id_caso}/anexo")
def anexo(request: Request, id_caso: int, u: dict = Depends(RH)):
    k = bd.linha("SELECT id_arquivo, id_colaborador FROM orquestracao.caso WHERE id_caso = :c", c=id_caso)
    if not k or not k["id_arquivo"]:
        raise HTTPException(404, "Este caso não tem anexo.")
    auditoria.acesso(
        "ABRIR_DOCUMENTO_SAUDE",
        id_usuario=u["id_usuario"],
        login=u["login"],
        ip=request.client.host if request.client else None,
        detalhe={"id_caso": id_caso, "id_arquivo": k["id_arquivo"], "id_colaborador": k["id_colaborador"]},
    )
    return arquivos.servir(k["id_arquivo"])


def _adicionar_a_lista(k: dict, quem: str) -> list[str]:
    """'Validar e adicionar à lista': grava o profissional e/ou a clínica das divergências na lista de referência."""
    feitos = []
    dados = k["dados_atestado"] or {}
    tipos = {d.get("tipo") for d in k["divergencias"] or []}
    prof = dados.get("profissional") or {}
    with bd.transacao() as con:
        if "PROFISSIONAL_FORA_DA_LISTA" in tipos and prof.get("nome") and prof.get("numero"):
            n = bd.executar(
                """INSERT INTO cadastro.profissional_saude (nome, conselho, numero, uf, incluido_por)
                               VALUES (:n, :c, :num, :uf, :q) ON CONFLICT (conselho, numero, uf) DO UPDATE SET ativo = true""",
                con,
                n=prof["nome"],
                c=prof.get("conselho") if prof.get("conselho") in ("CRM", "CRO") else "OUTRO",
                num=str(prof["numero"]),
                uf=(prof.get("uf") or "SP")[:2].upper(),
                q=quem,
            )
            if n:
                feitos.append(f"profissional {prof['nome']}")
                auditoria.historico(
                    quem,
                    "profissional_saude",
                    "incluir",
                    chave=f"{prof.get('conselho')}-{prof.get('uf')} {prof['numero']}",
                    depois=prof,
                    con=con,
                )
        if "CLINICA_DESCONHECIDA" in tipos and dados.get("clinica"):
            n = bd.executar(
                """INSERT INTO cadastro.clinica (nome, incluido_por) VALUES (:n, :q) ON CONFLICT (nome) DO UPDATE SET ativo = true""",
                con,
                n=dados["clinica"][:200],
                q=quem,
            )
            if n:
                feitos.append(f"clínica {dados['clinica']}")
                auditoria.historico(
                    quem,
                    "clinica",
                    "incluir",
                    chave=dados["clinica"],
                    depois={"nome": dados["clinica"]},
                    con=con,
                )
    return feitos


@rotas.post("/rh/fila/{id_caso}/decidir")
def decidir(
    request: Request, id_caso: int, decisao: str = Form(...), motivo: str = Form(""), u: dict = Depends(RH)
):
    if decisao not in ("validar", "validar_adicionar", "pedir_correcao", "rejeitar"):
        raise HTTPException(400, "Decisão inválida.")
    k = _caso(id_caso)
    if k["estado"] != "EM_VALIDACAO_RH":
        raise HTTPException(409, "Este caso não está mais na fila.")
    motivo = motivo.strip()[:500]
    if decisao in ("pedir_correcao", "rejeitar") and not motivo:
        return parcial(
            request, "parciais/rh_fila_detalhe.html", {"k": k, "erro": "Escreva o motivo para o funcionário."}
        )
    adicionados = _adicionar_a_lista(k, u["login"]) if decisao == "validar_adicionar" else []
    final = "validar" if decisao == "validar_adicionar" else decisao
    bd.executar(
        "UPDATE orquestracao.caso SET motivo_decisao_rh = :m WHERE id_caso = :c", m=motivo or None, c=id_caso
    )
    auditoria.acesso(
        "DECISAO_RH",
        id_usuario=u["id_usuario"],
        login=u["login"],
        detalhe={"id_caso": id_caso, "decisao": decisao, "motivo": motivo, "adicionados": adicionados},
    )
    d = cliente.despachar(
        "a1.aplicar_decisao_rh",
        contexto={"id_colaborador": k["id_colaborador"], "perfil": "RH", "canal": "painel"},
        payload={
            "id_atestado": k["id_atestado"],
            "decisao": final,
            "motivo": motivo or None,
            "adicionar_a_lista": decisao == "validar_adicionar",
            "decidido_por": u["login"],
        },
        id_caso=id_caso,
        registro_inicial=k["registro_inicial"],
    )
    if d.status == "RESPONDIDA" and d.resultado and d.resultado["status"] == "ERRO":
        aviso = ("erro", d.resultado["erro"]["mensagem"])
    elif d.status == "RESPONDIDA" and d.resultado:
        processador.aplicar(processador.tarefa(d.id_mensagem), d.resultado)
        texto = {
            "validar": "Atestado validado.",
            "pedir_correcao": "Correção pedida ao funcionário.",
            "rejeitar": "Atestado rejeitado.",
        }[final]
        if adicionados:
            texto += " Incluído na lista: " + ", ".join(adicionados) + "."
        aviso = ("ok", texto)
    elif d.status == "AGUARDANDO":
        aviso = ("info", "Decisão enviada; o A1 está em modo manual e vai aplicar quando responder.")
    else:
        aviso = ("erro", f"Não foi possível aplicar: {d.erro}")
    fila = _fila()
    r = parcial(
        request,
        "parciais/rh_fila_lista.html",
        {"fila": fila, "abrir": None, "oob": True},
        headers=_aviso(*aviso),
    )
    return r


# ------------------------------------------------------------------ caixa de mensagens do RH
FILTROS_CAIXA = {
    "abertas": "ch.status <> 'FECHADA'",
    "nao_lidas": "NOT ch.lida_rh",
    "prioridade": "ch.prioridade = 'ALTA' AND ch.status <> 'FECHADA'",
    "fechadas": "ch.status = 'FECHADA'",
    "todas": "true",
}


def _caixa(filtro: str) -> list[dict]:
    cond = FILTROS_CAIXA.get(filtro, FILTROS_CAIXA["abertas"])
    return bd.linhas(f"""SELECT ch.*, u.nome_exibicao, u.perfil, u.login,
                         (SELECT texto FROM orquestracao.mensagem_humana m WHERE m.id_conversa_humana = ch.id_conversa_humana
                          ORDER BY id_mensagem_humana DESC LIMIT 1) AS ultima
                         FROM orquestracao.conversa_humana ch JOIN cadastro.usuario u ON u.id_usuario = ch.id_solicitante
                         WHERE {cond} ORDER BY (ch.prioridade = 'ALTA' AND ch.status <> 'FECHADA') DESC, ch.lida_rh, ch.atualizada_em DESC""")


def _conversa_rh(idch: int) -> dict:
    ch = bd.linha(
        """SELECT ch.*, u.nome_exibicao, u.perfil, u.login, u.id_colaborador FROM orquestracao.conversa_humana ch
                     JOIN cadastro.usuario u ON u.id_usuario = ch.id_solicitante WHERE id_conversa_humana = :i""",
        i=idch,
    )
    if not ch:
        raise HTTPException(404, "Conversa não encontrada.")
    ch["mensagens"] = bd.linhas(
        """SELECT m.*, a.nome_exibicao FROM orquestracao.mensagem_humana m LEFT JOIN cadastro.usuario a
                                   ON a.id_usuario = m.id_autor WHERE id_conversa_humana = :i ORDER BY id_mensagem_humana""",
        i=idch,
    )
    return ch


@rotas.get("/rh/mensagens")
def tela_caixa(request: Request, filtro: str = "abertas", abrir: int | None = None, u: dict = Depends(RH)):
    return pagina(
        request, "paginas/rh_mensagens.html", {"conversas": _caixa(filtro), "filtro": filtro, "abrir": abrir}
    )


@rotas.get("/rh/mensagens/lista")
def lista_caixa(request: Request, filtro: str = "abertas", u: dict = Depends(RH)):
    return parcial(request, "parciais/rh_caixa_lista.html", {"conversas": _caixa(filtro), "filtro": filtro})


@rotas.get("/rh/mensagens/nova-form")
def nova_form_rh(request: Request, u: dict = Depends(RH)):
    return parcial(
        request,
        "parciais/conversa_nova.html",
        {"acao": "/rh/mensagens/nova", "titulo": "Nova conversa", "pedir_login": True},
    )


@rotas.get("/rh/mensagens/{idch}")
def ver_conversa_rh(request: Request, idch: int, u: dict = Depends(RH)):
    bd.executar(
        "UPDATE orquestracao.conversa_humana SET lida_rh = true WHERE id_conversa_humana = :i", i=idch
    )
    return parcial(request, "parciais/conversa_humana.html", {"ch": _conversa_rh(idch), "lado": "rh"})


def avisar_nova_mensagem_rh(ch: dict) -> None:
    """Evento mensagem_rh.nova (emitido pelo próprio A0) → a3.avisar_evento para o funcionário."""
    if not ch.get("id_colaborador"):  # gestor, TST, auditor: aviso direto no painel
        with bd.transacao() as con:
            entrega.entregar_simples(
                ch["id_solicitante"],
                "Nova mensagem do RH",
                f'Resposta do RH em "{ch["assunto"]}".',
                origem=f"rh-msg:{ch['id_conversa_humana']}:{ch['ultima_id']}",
                con=con,
            )
        return
    evento = {
        "tipo": "mensagem_rh.nova",
        "dados": {"assunto": ch["assunto"], "id_conversa_humana": ch["id_conversa_humana"]},
    }
    lista = [
        (r, p)
        for r, p in eventos.reacoes(evento, {"caso": None, "resultado": {}, "tarefa": {}})
        if r.tipo == "agente"
    ]
    nome = bd.valor("SELECT nome FROM cadastro.colaborador WHERE id_colaborador = :c", c=ch["id_colaborador"])
    fundo.enviar(
        processador.executar_reacoes,
        lista,
        None,
        {
            "contexto": {"id_colaborador": ch["id_colaborador"], "perfil": "COLABORADOR", "canal": "portal"},
            "registro_inicial": {"nome": nome},
        },
    )


@rotas.post("/rh/mensagens/{idch}/responder")
def responder_rh(
    request: Request, idch: int, texto: str = Form(...), fechar: bool = Form(False), u: dict = Depends(RH)
):
    texto = texto.strip()[:3000]
    if not texto and not fechar:
        raise HTTPException(400, "Escreva a resposta.")
    ultima_id = None
    with bd.transacao() as con:
        if texto:
            ultima_id = bd.valor(
                """INSERT INTO orquestracao.mensagem_humana (id_conversa_humana, id_autor, do_rh, texto)
                                    VALUES (:i, :u, true, :t) RETURNING id_mensagem_humana""",
                con,
                i=idch,
                u=u["id_usuario"],
                t=texto,
            )
        bd.executar(
            """UPDATE orquestracao.conversa_humana SET status = :s, lida_rh = true, lida_solicitante = :ls, atualizada_em = now()
                       WHERE id_conversa_humana = :i""",
            con,
            s="FECHADA" if fechar else "RESPONDIDA",
            ls=not bool(texto),
            i=idch,
        )
    ch = _conversa_rh(idch)
    if texto:
        avisar_nova_mensagem_rh(ch | {"ultima_id": ultima_id})
    return parcial(
        request,
        "parciais/conversa_humana.html",
        {"ch": ch, "lado": "rh"},
        headers=_aviso("ok", "Resposta enviada." + (" Conversa fechada." if fechar else "")),
    )


@rotas.post("/rh/mensagens/{idch}/fechar")
def fechar_rh(request: Request, idch: int, u: dict = Depends(RH)):
    bd.executar(
        "UPDATE orquestracao.conversa_humana SET status = 'FECHADA', lida_rh = true WHERE id_conversa_humana = :i",
        i=idch,
    )
    return parcial(
        request,
        "parciais/conversa_humana.html",
        {"ch": _conversa_rh(idch), "lado": "rh"},
        headers=_aviso("info", "Conversa fechada."),
    )


@rotas.post("/rh/mensagens/nova")
def nova_rh(
    request: Request,
    login: str = Form(...),
    assunto: str = Form(...),
    texto: str = Form(...),
    u: dict = Depends(RH),
):
    dest = bd.linha(
        "SELECT * FROM cadastro.usuario WHERE lower(login) = :l AND ativo", l=login.strip().lower()
    )
    if not dest:
        raise HTTPException(400, "Usuário ou matrícula não encontrado.")
    with bd.transacao() as con:
        idch = bd.valor(
            """INSERT INTO orquestracao.conversa_humana (id_solicitante, assunto, origem, status, lida_rh, lida_solicitante)
                           VALUES (:d, :a, 'RH', 'RESPONDIDA', true, false) RETURNING id_conversa_humana""",
            con,
            d=dest["id_usuario"],
            a=assunto.strip()[:120],
        )
        ultima = bd.valor(
            """INSERT INTO orquestracao.mensagem_humana (id_conversa_humana, id_autor, do_rh, texto)
                             VALUES (:i, :u, true, :t) RETURNING id_mensagem_humana""",
            con,
            i=idch,
            u=u["id_usuario"],
            t=texto.strip(),
        )
    avisar_nova_mensagem_rh(_conversa_rh(idch) | {"ultima_id": ultima})
    return parcial(
        request,
        "parciais/conversa_humana.html",
        {"ch": _conversa_rh(idch), "lado": "rh"},
        headers=_aviso("ok", f"Conversa nº {idch} aberta com {dest['nome_exibicao']}."),
    )
