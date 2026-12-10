"""Fixtures dos testes de banco. Precisam do núcleo no ar (make up)."""

import pytest
from psycopg import errors
from sinergia_comum.bd import criar_engine
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, OperationalError

_engines: dict = {}


def engine(papel: str | None = None):
    if papel not in _engines:
        _engines[papel] = criar_engine(
            papel, poolclass=__import__("sqlalchemy.pool", fromlist=["NullPool"]).NullPool
        )
    return _engines[papel]


@pytest.fixture(scope="session", autouse=True)
def _banco_no_ar():
    try:
        with engine().connect() as con:
            con.execute(text("SELECT 1"))
    except OperationalError:
        pytest.skip("PostgreSQL fora do ar: rode `make up`", allow_module_level=True)


def pode(papel: str, sql: str, params: dict | None = None) -> bool:
    """Executa o SQL com o papel dentro de uma transação desfeita.
    True = permitido; False = recusado por falta de privilégio (outros erros sobem)."""
    with engine(papel).connect() as con:
        tx = con.begin()
        try:
            con.execute(text(sql), params or {})
            return True
        except DBAPIError as exc:
            if isinstance(exc.orig, errors.InsufficientPrivilege):
                return False
            raise
        finally:
            tx.rollback()
