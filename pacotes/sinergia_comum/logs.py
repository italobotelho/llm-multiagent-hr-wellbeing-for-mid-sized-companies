"""Logs padronizados (texto simples, uma linha por evento)."""

from __future__ import annotations

import logging
import os


def configurar(nome: str) -> logging.Logger:
    nivel = os.environ.get("NIVEL_LOG", "INFO").upper()
    logging.basicConfig(
        level=nivel,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    # Bibliotecas barulhentas
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("apscheduler").setLevel(logging.WARNING)
    return logging.getLogger(nome)
