"""Registro de acesso (orquestracao.log_acesso) e histórico de alterações (configuracao.historico).

Segredos nunca entram aqui: quem chama passa os valores já mascarados.
"""

from __future__ import annotations

import json

from . import bd


def acesso(
    evento: str,
    *,
    id_usuario: int | None = None,
    login: str | None = None,
    detalhe: dict | None = None,
    ip: str | None = None,
    con=None,
) -> None:
    bd.executar(
        """INSERT INTO orquestracao.log_acesso (id_usuario, login, evento, detalhe, ip)
                   VALUES (:u, :l, :e, CAST(:d AS jsonb), :ip)""",
        con,
        u=id_usuario,
        l=login,
        e=evento,
        d=json.dumps(detalhe, default=str) if detalhe else None,
        ip=ip,
    )


def historico(
    quem: str, objeto: str, acao: str, *, chave: str | None = None, antes=None, depois=None, con=None
) -> None:
    bd.executar(
        """INSERT INTO configuracao.historico (quem, objeto, chave, acao, antes, depois)
                   VALUES (:q, :o, :k, :a, CAST(:an AS jsonb), CAST(:de AS jsonb))""",
        con,
        q=quem,
        o=objeto,
        k=chave,
        a=acao,
        an=json.dumps(antes, default=str, ensure_ascii=False) if antes is not None else None,
        de=json.dumps(depois, default=str, ensure_ascii=False) if depois is not None else None,
    )
