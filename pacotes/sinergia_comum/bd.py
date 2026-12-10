"""Conexão com o PostgreSQL usando o papel de cada serviço.

Cada serviço conecta só com o seu papel (seção 6.3): o A0 usa `a0_orquestrador`, a carga usa
`carga_dados`, a restauração usa `manutencao`. O superusuário só é usado pelo db-init para
criar papéis e schemas.
"""

from __future__ import annotations

from urllib.parse import quote

from sqlalchemy import Engine, create_engine

from .config import carregar


def url(papel: str | None = None, senha: str | None = None, driver: str = "postgresql+psycopg") -> str:
    cfg = carregar()
    if papel is None:
        papel, senha = cfg.db_superusuario, cfg.db_senha_superusuario
    elif senha is None:
        senha = cfg.senha_papeis
    return f"{driver}://{quote(papel)}:{quote(senha)}@{cfg.db_host}:{cfg.db_porta}/{cfg.db_nome}"


def url_psycopg(papel: str | None = None, senha: str | None = None) -> str:
    """URL no formato aceito pelo psycopg puro (usado pelo checkpoint do LangGraph)."""
    return url(papel, senha, driver="postgresql")


def criar_engine(papel: str | None = None, **kw) -> Engine:
    kw.setdefault("pool_pre_ping", True)
    kw.setdefault("future", True)
    kw.setdefault("connect_args", {"connect_timeout": 3})
    return create_engine(url(papel), **kw)
