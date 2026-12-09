"""Agenda os jobs de configuracao.job no APScheduler (BackgroundScheduler, fuso America/Sao_Paulo).

`reprogramar()` relê a tabela (chamado ao salvar no painel); `executar_agora(nome)` roda na hora.
"""

from __future__ import annotations

import logging
import threading

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sinergia_comum.tempo import FUSO

from .. import bd
from .jobs import JOBS

log = logging.getLogger("a0.agendador")
_agenda: BackgroundScheduler | None = None
_travas = {nome: threading.Lock() for nome in JOBS}


def gatilho(tipo: str, agendamento: str):
    if tipo == "INTERVALO":
        return IntervalTrigger(minutes=max(1, int(agendamento)), timezone=FUSO)
    return CronTrigger.from_crontab(agendamento, timezone=FUSO)


def executar(nome: str) -> str:
    """Roda o job (um de cada vez por nome) e grava o resultado."""
    trava = _travas.get(nome)
    if trava is None:
        return "job desconhecido"
    if not trava.acquire(blocking=False):
        return "já está rodando"
    try:
        try:
            resultado = JOBS[nome]()
        except Exception as exc:  # noqa: BLE001 — o erro aparece no painel de agendamentos
            log.exception("job %s falhou", nome)
            resultado = f"ERRO: {exc.__class__.__name__}: {str(exc)[:200]}"
        bd.executar(
            "UPDATE configuracao.job SET ultima_execucao = now(), ultimo_resultado = :r WHERE nome = :n",
            r=resultado[:500],
            n=nome,
        )
        return resultado
    finally:
        trava.release()


def reprogramar() -> None:
    if _agenda is None:
        return
    for j in _agenda.get_jobs():
        j.remove()
    for j in bd.linhas("SELECT * FROM configuracao.job"):
        if j["ativo"] and j["nome"] in JOBS:
            try:
                _agenda.add_job(
                    executar,
                    gatilho(j["tipo"], j["agendamento"]),
                    args=[j["nome"]],
                    id=j["nome"],
                    max_instances=1,
                    coalesce=True,
                    misfire_grace_time=300,
                )
            except ValueError as exc:
                log.error("agendamento inválido para %s: %s", j["nome"], exc)


def proxima_execucao(nome: str):
    if _agenda is None:
        return None
    j = _agenda.get_job(nome)
    return j.next_run_time if j else None


def iniciar() -> None:
    global _agenda
    _agenda = BackgroundScheduler(timezone=FUSO)
    _agenda.start()
    reprogramar()
    log.info("agendador iniciado com %s job(s)", len(_agenda.get_jobs()))


def parar() -> None:
    if _agenda:
        _agenda.shutdown(wait=False)
