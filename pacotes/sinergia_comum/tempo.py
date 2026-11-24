"""Relógio do sistema.

Se SINERGIA_DATA_REFERENCIA (AAAA-MM-DD) estiver definida, todo "hoje" do sistema usa
essa data com a hora real (decisão D12). Assim os dados fictícios e as regras de prazo
ficam reproduzíveis. Fuso fixo America/Sao_Paulo.
"""

from __future__ import annotations

import os
from datetime import date, datetime
from zoneinfo import ZoneInfo

FUSO = ZoneInfo("America/Sao_Paulo")


def data_referencia() -> date | None:
    valor = os.environ.get("SINERGIA_DATA_REFERENCIA", "").strip()
    return date.fromisoformat(valor) if valor else None


def agora() -> datetime:
    real = datetime.now(FUSO)
    ref = data_referencia()
    if ref is None:
        return real
    return real.replace(year=ref.year, month=ref.month, day=ref.day)


def hoje() -> date:
    return agora().date()


def iso(dt: datetime) -> str:
    """ISO 8601 com fuso (-03:00), como pede o protocolo."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=FUSO)
    return dt.astimezone(FUSO).isoformat(timespec="seconds")
