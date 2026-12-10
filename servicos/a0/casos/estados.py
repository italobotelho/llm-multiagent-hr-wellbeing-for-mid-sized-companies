"""Máquina de estados do caso (seção 10.5) como DADOS.

TRANSICOES[(de, para)] = quem pode mover. Transição fora da tabela é recusada e registrada em
orquestracao.caso_transicao com aceita=false (para auditoria).
"""

from __future__ import annotations

import logging

from .. import bd

log = logging.getLogger("a0.casos")

TRANSICOES: dict[tuple[str | None, str], set[str]] = {
    (None, "NOVO"): {"A0"},
    ("NOVO", "RECEBIDO"): {"A1"},  # documento lido no chat; espera a conferência
    ("RECEBIDO", "NOVO"): {"A1"},  # ilegível ou dados inválidos
    ("RECEBIDO", "VALIDADO"): {"A1"},  # conferido, sem divergência
    ("RECEBIDO", "EM_VALIDACAO_RH"): {"A1"},  # conferido, com divergência
    ("NOVO", "VALIDADO"): {"A1"},  # formulário sem divergência
    ("NOVO", "EM_VALIDACAO_RH"): {"A1"},  # formulário com divergência
    ("EM_VALIDACAO_RH", "VALIDADO"): {"A1"},  # RH validou (o A1 aplica a decisão)
    ("EM_VALIDACAO_RH", "NOVO"): {"A1"},  # RH pediu correção
    ("EM_VALIDACAO_RH", "ENCERRADO"): {"A1"},  # RH rejeitou
    ("VALIDADO", "SEM_PENDENCIAS"): {"A3"},  # ponto ok
    ("VALIDADO", "DIVERGENCIA"): {"A3"},  # ponto marcado no período
    ("DIVERGENCIA", "ESCALADO"): {"A0"},  # decisão nas exceções
    ("SEM_PENDENCIAS", "EM_ACOMPANHAMENTO"): {"A0"},  # regra
    ("ESCALADO", "EM_ACOMPANHAMENTO"): {"RH"},  # RH respondeu
    ("EM_ACOMPANHAMENTO", "ESCALADO"): {"A0"},  # mensagem sensível
    ("EM_ACOMPANHAMENTO", "ENCERRADO"): {"AGENDADOR"},  # retorno do afastamento
    ("RECEBIDO", "ESCALADO"): {"AGENDADOR"},  # sem conferência no prazo
}


class TransicaoProibida(Exception):
    pass


def permitida(de: str | None, para: str, quem: str) -> bool:
    return quem in TRANSICOES.get((de, para), set())


def mover(con, id_caso: int, para: str, quem: str, motivo: str | None = None, usou_llm: bool = False) -> bool:
    """Move o caso. Mesmo estado = nada a fazer (True). Proibida = registra recusa e devolve False."""
    de = bd.valor("SELECT estado FROM orquestracao.caso WHERE id_caso = :c FOR UPDATE", con, c=id_caso)
    if de == para:
        return True
    ok = permitida(de, para, quem)
    bd.executar(
        """INSERT INTO orquestracao.caso_transicao (id_caso, de, para, quem_moveu, motivo, usou_llm, aceita)
                   VALUES (:c, :de, :para, :q, :m, :l, :ok)""",
        con,
        c=id_caso,
        de=de,
        para=para,
        q=quem,
        m=motivo if ok else f"RECUSADA: {de} → {para} por {quem} não é permitida. {motivo or ''}".strip(),
        l=usou_llm,
        ok=ok,
    )
    if not ok:
        log.warning("transição proibida recusada: caso %s %s → %s por %s", id_caso, de, para, quem)
        return False
    bd.executar(
        """UPDATE orquestracao.caso SET estado = :p,
                   encerrado_em = CASE WHEN :p = 'ENCERRADO' THEN now() ELSE NULL END WHERE id_caso = :c""",
        con,
        p=para,
        c=id_caso,
    )
    return True


def abrir(
    con,
    id_colaborador: int,
    origem: str,
    registro_inicial: dict,
    id_conversa: int | None = None,
    id_arquivo: int | None = None,
) -> int:
    import json

    id_caso = bd.valor(
        """INSERT INTO orquestracao.caso (id_colaborador, origem, registro_inicial, id_conversa, id_arquivo)
                          VALUES (:c, :o, CAST(:r AS jsonb), :conv, :arq) RETURNING id_caso""",
        con,
        c=id_colaborador,
        o=origem,
        r=json.dumps(registro_inicial, ensure_ascii=False, default=str),
        conv=id_conversa,
        arq=id_arquivo,
    )
    bd.executar(
        """INSERT INTO orquestracao.caso_transicao (id_caso, de, para, quem_moveu, motivo)
                   VALUES (:c, NULL, 'NOVO', 'A0', :m)""",
        con,
        c=id_caso,
        m="Caso aberto pelo " + ("chat" if origem == "CHAT" else "formulário"),
    )
    return id_caso
