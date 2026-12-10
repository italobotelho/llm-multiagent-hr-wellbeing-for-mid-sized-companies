"""Aplica os RESULTADOs dos agentes: estado do caso, dados do atestado, saídas (entregas) e eventos.

Fluxo de `aplicar()`:
1. marca a tarefa como aplicada (idempotência: um RESULTADO nunca é aplicado duas vezes);
2. atualiza o caso (dados_atestado, divergências, situação, nº do atestado) e propõe o estado
   (o A0 valida na máquina de estados — transição proibida é recusada e registrada);
3. roda as regras de entrada de estado do próprio A0 (SEM_PENDENCIAS → EM_ACOMPANHAMENTO,
   DIVERGENCIA → decisão → ESCALADO, ESCALADO → caixa do RH);
4. grava as entregas das saídas (as do chat voltam para o grafo mostrar na conversa);
5. depois do commit, executa as reações da tabela de eventos em segundo plano.
Tabelas: orquestracao.caso, caso_transicao, tarefa_agente, entrega, conversa_humana, decisao.
"""

from __future__ import annotations

import json
import logging

from .. import bd, fundo
from ..entrega import servico as entrega
from . import estados, eventos

log = logging.getLogger("a0.processador")

OBRIGATORIAS = {"a3.abrir_acompanhamento"}  # protocolo do atestado: sempre no painel


def tarefa(id_mensagem: str) -> dict | None:
    return bd.linha("SELECT * FROM orquestracao.tarefa_agente WHERE id_mensagem = :i", i=id_mensagem)


def caso(id_caso: int, con=None) -> dict | None:
    return bd.linha("SELECT * FROM orquestracao.caso WHERE id_caso = :c", con, c=id_caso)


def _atualizar_caso(con, id_caso: int, payload: dict) -> None:
    """Guarda no caso o que o agente devolveu (D10: os agentes simulados não gravam nas tabelas deles)."""
    atual = bd.valor("SELECT dados_atestado FROM orquestracao.caso WHERE id_caso = :c", con, c=id_caso) or {}
    dados = dict(atual)
    atestado = payload.get("atestado") or payload.get("atestado_extraido")
    if isinstance(atestado, dict):
        dados.update(atestado)
    prazos = payload.get("prazos") or payload.get("prazos_legais")
    if isinstance(prazos, dict):
        dados["prazos"] = {**(atual.get("prazos") or {}), **prazos}
    campos, params = [], {"c": id_caso}
    if dados != atual:
        campos.append("dados_atestado = CAST(:a AS jsonb)")
        params["a"] = json.dumps(dados, ensure_ascii=False, default=str)
    if isinstance(payload.get("divergencias"), list):
        campos.append("divergencias = CAST(:d AS jsonb)")
        params["d"] = json.dumps(payload["divergencias"], ensure_ascii=False, default=str)
    if payload.get("situacao_validacao"):
        campos.append("situacao_validacao = :s")
        params["s"] = payload["situacao_validacao"]
    if payload.get("id_atestado"):
        campos.append("id_atestado = :n")
        params["n"] = int(payload["id_atestado"])
    if campos:
        bd.executar(f"UPDATE orquestracao.caso SET {', '.join(campos)} WHERE id_caso = :c", con, **params)


# ---------------------------------------------------------------------------- regras de entrada de estado
def _abrir_conversa_rh(con, id_caso: int, assunto: str, texto: str, prioridade: str = "ALTA") -> int:
    c = caso(id_caso, con)
    id_usuario = bd.valor(
        "SELECT id_usuario FROM cadastro.usuario WHERE id_colaborador = :c", con, c=c["id_colaborador"]
    )
    idch = bd.valor(
        """INSERT INTO orquestracao.conversa_humana (id_solicitante, assunto, prioridade, origem, id_caso, lida_rh)
                       VALUES (:u, :a, :p, 'SISTEMA', :c, false) RETURNING id_conversa_humana""",
        con,
        u=id_usuario,
        a=assunto,
        p=prioridade,
        c=id_caso,
    )
    bd.executar(
        """INSERT INTO orquestracao.mensagem_humana (id_conversa_humana, id_autor, do_rh, texto)
                   VALUES (:i, NULL, false, :t)""",
        con,
        i=idch,
        t=texto,
    )
    return idch


def decidir_divergencia(c: dict, resultado: dict) -> tuple[str, bool, str | None]:
    """Exceção (D11): o LLM principal escreve a justificativa; sem LLM, a regra de reserva escala sempre."""
    from .. import llm

    reserva = "Regra de reserva: ponto marcado durante o período do atestado sempre vai para o RH conferir."
    alertas = (resultado.get("payload") or {}).get("alertas") or []
    try:
        decisao = llm.decidir_excecao(
            "divergencia_ponto",
            {
                "caso": c["id_caso"],
                "alertas": alertas,
                "dias_atestado": (c.get("dados_atestado") or {}).get("dias"),
            },
        )
    except llm.LLMIndisponivel:
        decisao = None
    if decisao:
        return decisao.justificativa, True, decisao.modelo
    return reserva, False, None


def regras_de_entrada(con, id_caso: int, resultado: dict) -> None:
    """Regras do próprio A0 ao entrar em certos estados (podem encadear)."""
    for _ in range(4):
        c = caso(id_caso, con)
        if c["estado"] == "SEM_PENDENCIAS":
            estados.mover(
                con, id_caso, "EM_ACOMPANHAMENTO", "A0", "Regra: acompanhar até o retorno do afastamento"
            )
            continue
        if c["estado"] == "DIVERGENCIA":
            justificativa, usou_llm, modelo = decidir_divergencia(c, resultado)
            bd.executar(
                """INSERT INTO orquestracao.decisao (id_caso, tipo, entrada, resultado, justificativa, modelo, usou_llm)
                           VALUES (:c, 'divergencia_ponto', CAST(:e AS jsonb), 'ESCALAR', :j, :m, :l)""",
                con,
                c=id_caso,
                e=json.dumps((resultado.get("payload") or {}), default=str),
                j=justificativa,
                m=modelo,
                l=usou_llm,
            )
            estados.mover(con, id_caso, "ESCALADO", "A0", justificativa, usou_llm)
            _abrir_conversa_rh(
                con,
                id_caso,
                f"Caso {id_caso}: divergência de ponto",
                f"O A3 encontrou marcação de ponto durante o atestado do caso {id_caso}. {justificativa}",
            )
            entrega.avisar_perfil(
                "RH",
                f"Caso {id_caso} escalado",
                justificativa,
                origem=f"escalado:{id_caso}:ponto",
                id_caso=id_caso,
                con=con,
            )
            continue
        break


# ---------------------------------------------------------------------------- aplicar
def aplicar(t: dict, resultado: dict, *, chat: dict | None = None, seguir_em_fundo: bool = True) -> dict:
    """Aplica o RESULTADO da tarefa `t` (linha de tarefa_agente). `chat` = {id_conversa, id_usuario} se veio da conversa."""
    resumo = {
        "aplicado": False,
        "estado": None,
        "estado_aceito": True,
        "saidas_chat": [],
        "eventos": resultado.get("eventos") or [],
    }
    if (t.get("thread_id") or "").startswith("teste:"):
        return resumo  # TAREFA de teste do painel: só fica no tráfego
    id_caso = t.get("id_caso")
    payload = resultado.get("payload") or {}
    quem = resultado.get("origem")
    decisao = resultado.get("decisao") or {}
    emails: list[int] = []
    with bd.transacao() as con:
        marcou = bd.executar(
            """UPDATE orquestracao.tarefa_agente SET aplicada_em = now()
                                WHERE id_mensagem = :i AND aplicada_em IS NULL""",
            con,
            i=str(t["id_mensagem"]),
        )
        if not marcou:
            return resumo | {"ja_aplicado": True}
        resumo["aplicado"] = True
        if id_caso:
            _atualizar_caso(con, id_caso, payload)
            if resultado.get("estado_proposto"):
                resumo["estado_aceito"] = estados.mover(
                    con,
                    id_caso,
                    resultado["estado_proposto"],
                    quem,
                    decisao.get("motivo"),
                    bool(decisao.get("usou_llm")),
                )
            regras_de_entrada(con, id_caso, resultado)
            resumo["estado"] = caso(id_caso, con)["estado"]
        obrig = t["acao"] in OBRIGATORIAS or any(e.get("tipo") == "prazo_legal" for e in resumo["eventos"])
        id_col_chat = (chat or {}).get("id_colaborador")
        for i, s in enumerate(resultado.get("saidas") or []):
            para = s.get("para") or {}
            no_chat = (
                chat
                and s.get("tipo", "mensagem") == "mensagem"
                and (
                    (id_col_chat and para.get("id_colaborador") == id_col_chat)
                    or (not id_col_chat and para.get("perfil") == chat.get("perfil"))
                )
            )
            if no_chat and "email" not in (s.get("canais_sugeridos") or []):
                resumo["saidas_chat"].append(s)
                continue
            if no_chat:
                resumo["saidas_chat"].append(s)
            emails += entrega.enfileirar(
                s,
                origem=f"{resultado['id_mensagem']}:{i}",
                autor=quem,
                id_caso=id_caso,
                obrigatoria=obrig,
                con=con,
            )
        c = caso(id_caso, con) if id_caso else None
        ctx = {"caso": c, "resultado": resultado, "tarefa": t}
        seguintes = [x for e in resumo["eventos"] for x in eventos.reacoes(e, ctx)]
        internas = [
            (r, p, e) for e in resumo["eventos"] for r, p in eventos.reacoes(e, ctx) if r.tipo == "interna"
        ]
        for r, _p, e in internas:
            INTERNAS[r.nome](con, ctx | {"evento": e})
    entrega.mandar_emails(emails)
    agentes_seguintes = [(r, p) for r, p in seguintes if r.tipo == "agente"]
    if agentes_seguintes:
        ctx_tarefa = t.get("tarefa") or {}
        if seguir_em_fundo:
            fundo.enviar(executar_reacoes, agentes_seguintes, id_caso, ctx_tarefa)
        else:
            executar_reacoes(agentes_seguintes, id_caso, ctx_tarefa)
    resumo["seguintes"] = [r.nome for r, _ in seguintes]
    return resumo


def executar_reacoes(lista: list, id_caso: int | None, tarefa_origem: dict) -> None:
    """Chama os agentes das reações (uma de cada vez, na ordem da tabela) e aplica os resultados síncronos."""
    from ..agentes import cliente

    ctx0 = tarefa_origem.get("contexto") or {}
    c = caso(id_caso) if id_caso else None
    for reacao, payload in lista:
        contexto = {
            "id_colaborador": (c or {}).get("id_colaborador") or ctx0.get("id_colaborador"),
            "perfil": ctx0.get("perfil") or "COLABORADOR",
            "canal": ctx0.get("canal") or "portal",
        }
        d = cliente.despachar(
            reacao.nome,
            contexto=contexto,
            payload=payload,
            id_caso=id_caso,
            registro_inicial=(c or {}).get("registro_inicial") or tarefa_origem.get("registro_inicial"),
        )
        if d.status == "RESPONDIDA" and d.resultado:
            aplicar(tarefa(d.id_mensagem), d.resultado, seguir_em_fundo=False)
        elif d.status == "ERRO":
            log.warning("reação %s do caso %s falhou: %s", reacao.nome, id_caso, d.erro)


# ---------------------------------------------------------------------------- ações internas (tabela de eventos)
def _notificar_fila_rh(con, ctx):
    c = ctx["caso"]
    entrega.avisar_perfil(
        "RH",
        "Novo atestado na fila de validação",
        f"Caso {c['id_caso']}: atestado com divergência para conferir.",
        origem=f"fila:{c['id_caso']}:{ctx['resultado']['id_mensagem']}",
        id_caso=c["id_caso"],
        con=con,
    )


def _manter_novo(con, ctx):
    return None  # a mensagem do A1 já vai para a pessoa; o caso continua em NOVO


def _registrar_baixa(con, ctx):
    c = ctx.get("caso")
    if c:
        dados = {
            "baixa_fisica": {
                "registrada_em": ctx["resultado"].get("payload", {}).get("data_hora") or "agora",
                "id_atestado": ctx["evento"].get("dados", {}).get("id_atestado"),
            }
        }
        bd.executar(
            "UPDATE orquestracao.caso SET dados_atestado = COALESCE(dados_atestado, '{}'::jsonb) || CAST(:d AS jsonb) "
            "WHERE id_caso = :c",
            con,
            d=json.dumps(dados),
            c=c["id_caso"],
        )


def _avisar_tst(con, ctx):
    d = ctx["evento"].get("dados", {})
    entrega.avisar_perfil(
        "TST",
        f"Solicitação de EPI nº {d.get('id_solicitacao_epi')}",
        f'Relato no chat: "{d.get("descricao") or "EPI danificado"}". Colaborador {d.get("id_colaborador")}.',
        origem=f"epi:{d.get('id_solicitacao_epi')}",
        con=con,
    )


def _escalar_rh(con, ctx):
    d = ctx["evento"].get("dados", {})
    texto = f"Prazo legal ({d.get('codigo') or 'A3'}): {d.get('descricao') or 'verifique o caso'}."
    entrega.avisar_perfil(
        "RH",
        "Prazo legal",
        texto,
        origem=f"prazo:{ctx['resultado']['id_mensagem']}:{d.get('codigo')}",
        con=con,
    )
    entrega.avisar_perfil(
        "TST", "Prazo legal (SESMT)", texto, origem=f"prazo-sesmt:{ctx['resultado']['id_mensagem']}", con=con
    )


def _reescalar(con, ctx):
    d = ctx["evento"].get("dados", {})
    entrega.avisar_perfil(
        "RH",
        "Alerta sem resposta",
        f"O alerta nº {d.get('id_alerta')} está sem resposta há {d.get('horas', 48)} h.",
        origem=f"reescala:{d.get('id_alerta')}:{ctx['resultado']['id_mensagem']}",
        con=con,
    )


INTERNAS = {
    "notificar_fila_rh": _notificar_fila_rh,
    "manter_novo": _manter_novo,
    "registrar_baixa": _registrar_baixa,
    "avisar_tst": _avisar_tst,
    "escalar_rh": _escalar_rh,
    "reescalar": _reescalar,
}


# ---------------------------------------------------------------------------- assíncronos
def resultado_assincrono(t: dict, resultado: dict) -> bool:
    """RESULTADO que chegou depois (202). Se a conversa está esperando, retoma o grafo; senão aplica direto."""
    if (t.get("thread_id") or "").startswith("teste:"):
        return False
    if t.get("thread_id"):
        from ..grafo import conversa

        if conversa.retomar_se_esperando(t["thread_id"], str(t["id_mensagem"]), resultado):
            return True
        conversa.aplicar_fora_do_grafo(t, resultado)
        return True
    aplicar(t, resultado)
    return True


def tarefa_expirada(t: dict) -> None:
    """Avisa quem esperava que o agente não respondeu (job `assincronas`)."""
    if (t.get("thread_id") or "").startswith("teste:"):
        return
    if t.get("thread_id"):
        from ..grafo import conversa

        conversa.avisar_expirada(t)
        return
    ctx = (t.get("tarefa") or {}).get("contexto") or {}
    titulo = f"O {t['destino']} não respondeu"
    texto = f'A tarefa "{t["acao"]}" ficou sem resposta no prazo. Tente de novo mais tarde; o RH também foi avisado.'
    with bd.transacao() as con:
        if ctx.get("id_colaborador"):
            id_u = bd.valor(
                "SELECT id_usuario FROM cadastro.usuario WHERE id_colaborador = :c",
                con,
                c=ctx["id_colaborador"],
            )
            if id_u:
                entrega.entregar_simples(
                    id_u,
                    titulo,
                    texto,
                    origem=f"expirada:{t['id_mensagem']}",
                    id_caso=t.get("id_caso"),
                    con=con,
                )
        entrega.avisar_perfil(
            "RH",
            titulo,
            f"{texto} (caso {t.get('id_caso') or '—'})",
            origem=f"expirada-rh:{t['id_mensagem']}",
            con=con,
        )
