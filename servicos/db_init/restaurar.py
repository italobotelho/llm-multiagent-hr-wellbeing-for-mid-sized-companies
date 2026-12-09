"""Restaura os dados de demonstração (seção 10.12). Só com AMBIENTE=desenvolvimento.

1. pg_dump do banco com o papel `manutencao` para PASTA_BACKUPS (volume `backups`).
2. Limpa os dados fictícios (mantém a configuração do painel) e grava de novo com o mesmo papel.
Quem chama: `make restaurar-demo` e a página "Restaurar dados de demonstração" do admin.
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
from pathlib import Path

from sinergia_comum import tempo
from sinergia_comum.bd import criar_engine
from sinergia_comum.config import carregar

log = logging.getLogger("db_init.restaurar")


def fazer_backup() -> Path:
    cfg = carregar()
    pasta = Path(cfg.pasta_backups)
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = pasta / f"sinergia_{tempo.agora().strftime('%Y%m%d_%H%M%S')}.dump"
    env = dict(os.environ, PGPASSWORD=cfg.senha_papeis)
    subprocess.run(
        [
            "pg_dump",
            "-h",
            cfg.db_host,
            "-p",
            str(cfg.db_porta),
            "-U",
            "manutencao",
            "-d",
            cfg.db_nome,
            "-Fc",
            "--no-owner",
            "--no-privileges",
            "-f",
            str(arquivo),
        ],
        check=True,
        env=env,
        capture_output=True,
    )
    return arquivo


def restaurar() -> dict:
    from dados_ficticios import semear

    cfg = carregar()
    if not cfg.desenvolvimento:
        raise PermissionError("Restauração só é permitida com AMBIENTE=desenvolvimento")
    backup = fazer_backup()
    log.info("backup gravado em %s", backup)
    engine = criar_engine("manutencao")
    with engine.begin() as con:
        semear.limpar(con)
    engine.dispose()
    resumo = semear.executar("manutencao")
    return {"backup": str(backup), "plantados": resumo.get("plantados")}


if __name__ == "__main__":
    from sinergia_comum.logs import configurar

    configurar("db_init")
    print(restaurar())
    sys.exit(0)
