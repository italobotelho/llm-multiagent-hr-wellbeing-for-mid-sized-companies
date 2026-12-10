"""Chat de dados do RH: intenções CONSULTA_DADOS (→ a3.consultar_dados), CONSULTA_ALERTAS (→ a3.consultar_alertas),
CONSULTA_NORMA (→ a2.responder com perfil RH), ACAO (o A0 propõe e só executa depois de "Sim, executar") e AJUDA.

Regras primeiro (palavras-chave); LLM rápido só se a frase for ambígua. Cada resposta leva um rastro (agentes,
ação, tempo, modo, status, link para o tráfego). Tabelas: orquestracao.conversa/mensagem, tarefa_agente, caso,
conversa_humana.
Observabilidade (opcional): cada pergunta e cada ação confirmada viram uma trace no Langfuse (sem o texto).
"""

from __future__ import annotations

import re

import sinergia_observabilidade as obs
from sinergia_comum import tempo
from sinergia_comum.protecao import remover_dados_sensiveis

from .. import auditoria, bd, llm
from ..agentes import cliente
from ..casos import processador
from ..grafo import mensagens
from ..roteamento import assuntos

PALAVRAS = [  # (intenção, palavras) — a primeira que casar vence
    ("AJUDA", ["ajuda", "o que voce faz", "o que voce sabe", "o que posso perguntar", "comandos"]),
    (
        "ACAO",
        [
            "dar baixa",
            "registrar baixa",
            "baixa no original",
            "baixa do original",
            "fechar a conversa",
            "fechar conversa",
        ],
    ),
    ("CONSULTA_ALERTAS", ["alerta", "alertas"]),
    (
        "CONSULTA_DADOS",
        [
            "quantos",
            "quantas",
            "absenteismo",
            "taxa",
            "indicador",
            "afastados",
            "total de",
            "media",
            "por setor",
            "ranking",
            "numero de",
            "percentual",
        ],
    ),
    (
        "CONSULTA_NORMA",
        ["politica", "lei", "clt", "norma", "nr-", "procedimento", "regra", "prazo legal", "beneficio"],
    ),
]
AJUDA = (
    "Eu respondo perguntas de dados e alertas e ajudo com algumas ações. Experimente:\n"
    '• "Qual o absenteísmo por setor este mês?" (dados, via A3)\n'
    '• "Quais alertas estão abertos?" (alertas, via A3)\n'
    '• "O que diz a política de férias sobre dividir?" (normas, via A2)\n'
    '• "Dar baixa no original do atestado 2210" ou "Fechar a conversa 12" (ações: eu proponho e você confirma)'
)


def intencao(texto: str) -> dict:
    t = assuntos.normalizar(texto)
    for nome, palavras in PALAVRAS:
        for p in palavras:
            if re.search(
                r"(?<![\w])" + re.escape(assuntos.normalizar(p)) + ("" if p.endswith("-") else r"(?![\w])"), t
            ):
                return {"intencao": nome, "como": "palavra", "palavra": p, "usou_llm": False}
    try:
        r = llm.classificar_intencao_rh(texto)
    except llm.LLMIndisponivel:
        return {
            "intencao": "AJUDA",
            "como": "llm_indisponivel",
            "usou_llm": True,
            "motivo": "o assistente está indisponível agora",
        }
    if r is None:
        return {
            "intencao": "AJUDA",
            "como": "menu",
            "usou_llm": False,
            "motivo": "sem palavra-chave e LLM em modo falso",
        }
    c, modelo = r
    if c.confianca < 0.5:
        return {
            "intencao": "AJUDA",
            "como": "llm",
            "usou_llm": True,
            "modelo": modelo,
            "motivo": f"pouca confiança: {c.motivo}",
        }
    return {
        "intencao": c.intencao,
        "como": "llm",
        "usou_llm": True,
        "modelo": modelo,
        "confianca": c.confianca,
        "motivo": c.motivo,
    }


def _rastro(rota: dict, d=None) -> dict:
    r = {
        "rota": {
            "como": rota["como"],
            "motivo": rota.get("motivo")
            or f"intenção {rota['intencao']}"
            + (f' pela palavra "{rota["palavra"]}"' if rota.get("palavra") else ""),
            "usou_llm": rota.get("usou_llm"),
            "modelo": rota.get("modelo"),
            "assunto": {"nome": rota["intencao"]},
        },
        "agentes": [],
    }
    if d is not None:
        r["agentes"].append(
            {
                "agente": d.destino,
                "acao": d.acao,
                "modo": d.modo,
                "status": d.status,
                "duracao_ms": d.duracao_ms,
                "id_tarefa": d.id_mensagem,
            }
        )
    return r


def publicar_resultado(id_conversa: int, acao: str, resultado: dict, rastro: dict) -> None:
    """Mostra o RESULTADO do agente no chat do RH (tabela, alertas ou texto com fontes)."""
    autor = resultado.get("origem", "A0")
    if resultado.get("status") == "ERRO":
        mensagens.publicar(
            id_conversa,
            "A0",
            f"O {autor} não conseguiu responder: {(resultado.get('erro') or {}).get('mensagem')}",
            rastro=rastro,
        )
        return
    p = resultado.get("payload") or {}
    resumo = p.get("resumo") or next((s.get("texto") for s in resultado.get("saidas") or []), "")
    if acao == "a3.consultar_dados" and p.get("tabela"):
        mensagens.publicar(
            id_conversa,
            autor,
            resumo or "Resultado da consulta:",
            "TABELA",
            {"tabela": p["tabela"], "sql": p.get("sql")},
            rastro=rastro,
        )
    elif acao == "a3.consultar_alertas" and p.get("alertas"):
        linhas = [
            [a.get("id_alerta"), a.get("codigo"), a.get("prioridade"), a.get("motivo")] for a in p["alertas"]
        ]
        mensagens.publicar(
            id_conversa,
            autor,
            resumo or "Alertas:",
            "TABELA",
            {"tabela": {"colunas": ["nº", "regra", "prioridade", "motivo"], "linhas": linhas}},
            rastro=rastro,
        )
    else:
        fontes = [f for s in resultado.get("saidas") or [] for f in (s.get("fontes") or [])]
        mensagens.publicar(
            id_conversa, autor, resumo or "(sem texto)", dados={"fontes": fontes}, rastro=rastro
        )


def _despachar(u: dict, conv: dict, acao: str, payload: dict, rota: dict) -> None:
    d = cliente.despachar(
        acao,
        contexto={"id_colaborador": None, "perfil": "RH", "canal": "painel"},
        payload=payload,
        thread_id=conv["thread_id"],
        registro_inicial={"nome": u["nome_exibicao"]},
    )
    rastro = _rastro(rota, d)
    if d.status == "RESPONDIDA" and d.resultado:
        processador.aplicar(
            processador.tarefa(d.id_mensagem),
            d.resultado,
            chat={"id_conversa": conv["id_conversa"], "perfil": "RH"},
        )
        publicar_resultado(conv["id_conversa"], acao, d.resultado, rastro)
    elif d.status == "AGUARDANDO":
        mensagens.publicar(
            conv["id_conversa"],
            "A0",
            f"Aguardando o {d.destino}…",
            "AGUARDANDO",
            {"id_tarefa": d.id_mensagem, "agente": d.destino, "manual": d.manual},
            rastro=rastro,
        )
    else:
        mensagens.publicar(
            conv["id_conversa"], "A0", f"O {d.destino} está indisponível agora: {d.erro}", rastro=rastro
        )


def _propor_acao(conv: dict, texto: str, rota: dict) -> None:
    t = assuntos.normalizar(texto)
    numero = re.search(r"\b(\d{1,7})\b", t)
    if "baixa" in t and numero:
        n = int(numero.group(1))
        k = bd.linha(
            """SELECT k.id_caso, c.nome FROM orquestracao.caso k JOIN cadastro.colaborador c USING (id_colaborador)
                        WHERE k.id_atestado = :n ORDER BY id_caso DESC LIMIT 1""",
            n=n,
        )
        if not k:
            mensagens.publicar(
                conv["id_conversa"],
                "A0",
                f"Não encontrei caso com o atestado nº {n} no SinergIA.",
                rastro=_rastro(rota),
            )
            return
        proposta = {"tipo": "baixa_original", "id_atestado": n, "id_caso": k["id_caso"], "executada": None}
        mensagens.publicar(
            conv["id_conversa"],
            "A0",
            f"Dar baixa no original do atestado {n} ({k['nome']}, caso {k['id_caso']})?",
            dados={"acao_proposta": proposta},
            rastro=_rastro(rota),
        )
        return
    if "conversa" in t and numero:
        n = int(numero.group(1))
        ch = bd.linha(
            "SELECT id_conversa_humana, assunto, status FROM orquestracao.conversa_humana WHERE id_conversa_humana = :n",
            n=n,
        )
        if not ch:
            mensagens.publicar(
                conv["id_conversa"], "A0", f"Não encontrei a conversa nº {n}.", rastro=_rastro(rota)
            )
            return
        proposta = {"tipo": "fechar_conversa", "id_conversa_humana": n, "executada": None}
        mensagens.publicar(
            conv["id_conversa"],
            "A0",
            f'Fechar a conversa {n} ("{ch["assunto"]}", hoje {ch["status"].lower()})?',
            dados={"acao_proposta": proposta},
            rastro=_rastro(rota),
        )
        return
    mensagens.publicar(
        conv["id_conversa"],
        "A0",
        'Não entendi qual ação. Exemplos: "dar baixa no original do atestado 2210", "fechar a conversa 12".',
        rastro=_rastro(rota),
    )


@obs.rastreado("A0 · chat de dados do RH", tipo="chain", metrica="a0.chat_rh", nome_trace="sinergia.chat_rh")
def responder(u: dict, texto: str) -> dict:
    conv = mensagens.conversa_ativa(u["id_usuario"], "RH")
    texto = remover_dados_sensiveis(texto.strip())[:1000]
    mensagens.publicar(conv["id_conversa"], "PESSOA", texto)
    rota = intencao(texto)
    i = rota["intencao"]
    if i == "CONSULTA_DADOS":
        _despachar(u, conv, "a3.consultar_dados", {"pergunta": texto, "perfil": "RH"}, rota)
    elif i == "CONSULTA_ALERTAS":
        _despachar(u, conv, "a3.consultar_alertas", {"perfil": "RH", "filtros": {}}, rota)
    elif i == "CONSULTA_NORMA":
        achou = assuntos.por_palavra(texto)
        intencao_a2 = (
            (achou[0]["intencao"] or "F3").split(":")[0]
            if achou and (achou[0]["intencao"] or "").startswith("F")
            else "F3"
        )
        _despachar(
            u,
            conv,
            "a2.responder",
            {"pergunta": texto, "intencao": intencao_a2, "perfil": "RH", "historico_resumo": ""},
            rota,
        )
    elif i == "ACAO":
        _propor_acao(conv, texto, rota)
    else:
        prefixo = "O assistente está indisponível agora. " if rota["como"] == "llm_indisponivel" else ""
        mensagens.publicar(conv["id_conversa"], "A0", prefixo + AJUDA, rastro=_rastro(rota))
    return conv


@obs.rastreado("A0 · ação confirmada no chat do RH", metrica="a0.chat_rh_acao", nome_trace="sinergia.chat_rh")
def executar(u: dict, id_mensagem: int, confirmar: bool) -> str:
    """'Sim, executar' (ou 'Cancelar') de uma ação proposta. Só roda uma vez, e só na conversa do próprio RH."""
    m = bd.linha(
        """SELECT m.* FROM orquestracao.mensagem m JOIN orquestracao.conversa c USING (id_conversa)
                    WHERE m.id_mensagem = :i AND c.tipo = 'RH' AND c.id_usuario = :u""",
        i=id_mensagem,
        u=u["id_usuario"],
    )
    if not m or not (m["dados"] or {}).get("acao_proposta"):
        return "Ação não encontrada."
    prop = m["dados"]["acao_proposta"]
    if prop.get("executada"):
        return "Esta ação já foi tratada."
    hora = tempo.agora().strftime("%H:%M")
    if not confirmar:
        resultado = f"cancelada às {hora}"
        texto = "Ação cancelada. Nada foi alterado."
    elif prop["tipo"] == "baixa_original":
        k = processador.caso(prop["id_caso"])
        d = cliente.despachar(
            "a1.registrar_baixa_fisica",
            contexto={"id_colaborador": k["id_colaborador"], "perfil": "RH", "canal": "painel"},
            payload={
                "id_atestado": prop["id_atestado"],
                "recebido_por": u["login"],
                "data_hora": tempo.agora().isoformat(),
            },
            id_caso=k["id_caso"],
            registro_inicial=k["registro_inicial"],
        )
        if d.status == "RESPONDIDA" and d.resultado:
            processador.aplicar(processador.tarefa(d.id_mensagem), d.resultado)
            resultado, texto = (
                f"executada às {hora}",
                f"Pronto: baixa do original do atestado {prop['id_atestado']} registrada pelo A1.",
            )
        elif d.status == "AGUARDANDO":
            resultado, texto = f"enviada às {hora}", "Pedido enviado ao A1; ele está em modo manual."
        else:
            resultado, texto = "falhou", f"Não foi possível: {d.erro}"
        bd.executar(
            "UPDATE orquestracao.mensagem SET rastro = CAST(:r AS jsonb) WHERE id_mensagem = :i",
            i=id_mensagem,
            r=__import__("json").dumps(_rastro({"intencao": "ACAO", "como": "confirmacao"}, d)),
        )
    else:
        bd.executar(
            """UPDATE orquestracao.conversa_humana SET status = 'FECHADA', lida_rh = true WHERE id_conversa_humana = :i""",
            i=prop["id_conversa_humana"],
        )
        resultado, texto = f"executada às {hora}", f"Conversa {prop['id_conversa_humana']} fechada."
    prop["executada"] = resultado
    bd.executar(
        """UPDATE orquestracao.mensagem SET dados = jsonb_set(dados, '{acao_proposta}', CAST(:p AS jsonb)) WHERE id_mensagem = :i""",
        i=id_mensagem,
        p=__import__("json").dumps(prop),
    )
    auditoria.acesso(
        "ACAO_CHAT_RH",
        id_usuario=u["id_usuario"],
        login=u["login"],
        detalhe={"proposta": prop, "confirmada": confirmar},
    )
    mensagens.publicar(m["id_conversa"], "A0", texto)
    return texto
