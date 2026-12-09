"""Cria (ou atualiza a senha de) cada papel de banco da seção 6.3.

Quem chama: db_init.__main__ (superusuário). Não grava tabelas, só papéis.
"""

from __future__ import annotations

from sinergia_comum.config import carregar
from sqlalchemy import Connection, text

PAPEIS: dict[str, str] = {
    "a0_orquestrador": "A0 — orquestrador",
    "a1_recepcao": "A1 — recepção de atestados (agente real, futuro)",
    "a2_bem_estar": "A2 — bem-estar (agente real, futuro)",
    "a3_apoio": "A3 — apoio e alertas (agente real, futuro)",
    "rh_consulta": "Chat de dados do RH: só leitura em relatorio",
    "carga_dados": "Carga dos dados fictícios (db-init)",
    "manutencao": "Backup e restauração dos dados de demonstração",
}


def criar_papeis(con: Connection) -> None:
    senha = carregar().senha_papeis
    for papel, descricao in PAPEIS.items():
        existe = con.execute(text("SELECT 1 FROM pg_roles WHERE rolname = :p"), {"p": papel}).scalar()
        # Identificadores vêm da lista fixa acima; a senha vai como literal escapado pelo próprio PostgreSQL.
        senha_sql = con.execute(text("SELECT quote_literal(:s)"), {"s": senha}).scalar()
        if existe:
            con.execute(text(f'ALTER ROLE "{papel}" WITH LOGIN PASSWORD {senha_sql}'))
        else:
            con.execute(text(f'CREATE ROLE "{papel}" WITH LOGIN PASSWORD {senha_sql}'))
        con.execute(
            text(
                f'COMMENT ON ROLE "{papel}" IS {con.execute(text("SELECT quote_literal(:d)"), {"d": descricao}).scalar()}'
            )
        )
    # O chat de dados do RH nunca pode travar o banco.
    con.execute(text("ALTER ROLE rh_consulta SET statement_timeout = '5s'"))
    # Cada serviço vê os schemas certos sem prefixo (o código sempre usa nome qualificado mesmo assim).
    con.execute(
        text("ALTER ROLE a0_orquestrador SET search_path = orquestracao, configuracao, cadastro, public")
    )
