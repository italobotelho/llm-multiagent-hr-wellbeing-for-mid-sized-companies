"""db-init: papéis → migrações → permissões → data de referência → dados fictícios.

Idempotente: pode rodar várias vezes. Termina com código 0 e a mensagem "carga concluída".
"""

from __future__ import annotations

import sys
import time

from sinergia_comum.bd import criar_engine
from sinergia_comum.config import carregar
from sinergia_comum.logs import configurar
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from . import migrar, papeis

log = configurar("db_init")


def esperar_banco(engine, tentativas: int = 30) -> None:
    for i in range(tentativas):
        try:
            with engine.connect() as con:
                con.execute(text("SELECT 1"))
            return
        except OperationalError:
            log.info("esperando o banco (%s/%s)...", i + 1, tentativas)
            time.sleep(2)
    raise SystemExit("banco indisponível")


def definir_data_referencia(con) -> None:
    """Grava SINERGIA_DATA_REFERENCIA no banco (sinergia.hoje) para as visões usarem o mesmo 'hoje'."""
    cfg = carregar()
    nome = con.execute(text("SELECT current_database()")).scalar()
    if cfg.data_referencia:
        valor = con.execute(text("SELECT quote_literal(:v)"), {"v": cfg.data_referencia}).scalar()
        con.exec_driver_sql(f'ALTER DATABASE "{nome}" SET sinergia.hoje = {valor}')
    else:
        con.exec_driver_sql(f'ALTER DATABASE "{nome}" RESET sinergia.hoje')


def main() -> int:
    super_engine = criar_engine()
    esperar_banco(super_engine)
    with super_engine.begin() as con:
        papeis.criar_papeis(con)
        novas = migrar.aplicar(con)
        definir_data_referencia(con)
    log.info("migrações novas: %s", novas or "nenhuma")
    try:
        from dados_ficticios import semear
    except ImportError:  # gerador ainda não existe (Fase 1)
        semear = None
    if semear is not None:
        semear.executar()
    log.info("carga concluída")
    return 0


if __name__ == "__main__":
    sys.exit(main())
