"""Execução em segundo plano (ThreadPoolExecutor) para o que não precisa segurar a resposta da pessoa:
ações seguintes da tabela de eventos, envio de e-mail. Com A0_FUNDO_SINCRONO=1 (testes), roda na hora.
"""

from __future__ import annotations

import logging
import os
from concurrent.futures import ThreadPoolExecutor

log = logging.getLogger("a0.fundo")
_executor = ThreadPoolExecutor(max_workers=6, thread_name_prefix="a0-fundo")


def _seguro(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except Exception:  # noqa: BLE001 — erro em segundo plano não pode sumir: vai para o log
        log.exception("erro em segundo plano em %s", getattr(fn, "__name__", fn))


def enviar(fn, *args, **kw) -> None:
    if os.environ.get("A0_FUNDO_SINCRONO") == "1":
        _seguro(fn, *args, **kw)
    else:
        _executor.submit(_seguro, fn, *args, **kw)
