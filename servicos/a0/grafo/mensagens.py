"""Mensagens do chat (orquestracao.mensagem e orquestracao.conversa).

O conteúdo sempre passa por `remover_dados_sensiveis` antes de gravar (CPF e senha).
"""

from __future__ import annotations

import json
import uuid

from sinergia_comum.protecao import remover_dados_sensiveis

from .. import bd


def conversa_ativa(id_usuario: int, tipo: str = "FUNCIONARIO") -> dict:
    c = bd.linha(
        """SELECT * FROM orquestracao.conversa WHERE id_usuario = :u AND tipo = :t AND ativa
                    ORDER BY id_conversa DESC LIMIT 1""",
        u=id_usuario,
        t=tipo,
    )
    return c or nova_conversa(id_usuario, tipo)


def nova_conversa(id_usuario: int, tipo: str = "FUNCIONARIO") -> dict:
    with bd.transacao() as con:
        bd.executar(
            "UPDATE orquestracao.conversa SET ativa = false WHERE id_usuario = :u AND tipo = :t AND ativa",
            con,
            u=id_usuario,
            t=tipo,
        )
        return bd.linha(
            """INSERT INTO orquestracao.conversa (tipo, id_usuario, thread_id, titulo)
                           VALUES (:t, :u, :th, :ti) RETURNING *""",
            con,
            t=tipo,
            u=id_usuario,
            th=f"{tipo.lower()}-{id_usuario}-{uuid.uuid4().hex[:12]}",
            ti="Conversa com o SinergIA" if tipo == "FUNCIONARIO" else "Chat de dados do RH",
        )


def por_thread(thread_id: str) -> dict | None:
    return bd.linha("SELECT * FROM orquestracao.conversa WHERE thread_id = :t", t=thread_id)


def publicar(
    id_conversa: int,
    autor: str,
    conteudo: str,
    tipo: str = "TEXTO",
    dados: dict | None = None,
    id_caso: int | None = None,
    rastro: dict | None = None,
    con=None,
) -> int:
    id_msg = bd.valor(
        """INSERT INTO orquestracao.mensagem (id_conversa, autor, tipo, conteudo, dados, rastro, id_caso)
                         VALUES (:c, :a, :t, :x, CAST(:d AS jsonb), CAST(:r AS jsonb), :k) RETURNING id_mensagem""",
        con,
        c=id_conversa,
        a=autor,
        t=tipo,
        x=remover_dados_sensiveis(conteudo or ""),
        d=json.dumps(dados, ensure_ascii=False, default=str) if dados is not None else None,
        r=json.dumps(rastro, ensure_ascii=False, default=str) if rastro is not None else None,
        k=id_caso,
    )
    bd.executar(
        "UPDATE orquestracao.conversa SET atualizada_em = now() WHERE id_conversa = :c", con, c=id_conversa
    )
    return id_msg


def concluir_espera(id_conversa: int, id_tarefa: str, texto: str) -> None:
    """Troca a mensagem 'aguardando o agente…' por uma nota de que a resposta chegou (ou não)."""
    bd.executar(
        """UPDATE orquestracao.mensagem SET tipo = 'SISTEMA', conteudo = :t
                   WHERE id_conversa = :c AND tipo = 'AGUARDANDO' AND dados ->> 'id_tarefa' = :i""",
        c=id_conversa,
        i=id_tarefa,
        t=texto,
    )


def ultimas(id_conversa: int, depois: int = 0, limite: int = 200) -> list[dict]:
    return bd.linhas(
        """SELECT * FROM orquestracao.mensagem WHERE id_conversa = :c AND id_mensagem > :d
                        ORDER BY id_mensagem LIMIT :l""",
        c=id_conversa,
        d=depois,
        l=limite,
    )
