"""Regras de entrega (seção 10.7): espera fora da jornada, afastado, férias."""

from datetime import datetime, time

import pytest
from a0.entrega import servico
from sinergia_comum.tempo import FUSO

C = {"id_colaborador": 9, "jornada_inicio": time(8), "jornada_fim": time(17)}
NOITE = {"id_colaborador": 9, "jornada_inicio": time(14), "jornada_fim": time(23)}


@pytest.fixture
def sem_ausencia(monkeypatch):
    monkeypatch.setattr(servico.bd, "valor", lambda *a, **k: None)


def dt(dia, h, m=0):
    return datetime(2026, 11, dia, h, m, tzinfo=FUSO)  # 23/11/2026 é segunda-feira


def test_dentro_da_jornada_sai_na_hora(sem_ausencia):
    assert servico.motivo_espera(C, dt(24, 10)) == (None, dt(24, 10))


def test_fora_da_jornada_espera_o_proximo_turno(sem_ausencia):
    motivo, quando = servico.motivo_espera(C, dt(24, 20))
    assert motivo.startswith("Fora da jornada") and quando == dt(25, 8)


def test_fim_de_semana_espera_segunda(sem_ausencia):
    motivo, quando = servico.motivo_espera(C, dt(28, 10))  # sábado
    assert motivo and quando == dt(30, 8)


def test_turno_da_tarde(sem_ausencia):
    assert servico.motivo_espera(NOITE, dt(24, 22))[0] is None
    assert servico.motivo_espera(NOITE, dt(24, 9))[1] == dt(24, 14)


def test_turno_noturno_sexta_para_sabado(sem_ausencia):
    madrugada = {"id_colaborador": 9, "jornada_inicio": time(22), "jornada_fim": time(6)}
    # 27/11/2026 é sexta-feira 23h; 28/11/2026 é sábado 03h (ainda no turno iniciado na sexta) e 10h (fora)
    assert servico.motivo_espera(madrugada, dt(27, 23))[0] is None
    assert servico.motivo_espera(madrugada, dt(28, 3))[0] is None
    assert servico.motivo_espera(madrugada, dt(28, 10))[0].startswith("Fora da jornada")


def test_afastado_espera_o_retorno(monkeypatch):
    from datetime import date

    respostas = iter([date(2026, 11, 26)])
    monkeypatch.setattr(servico.bd, "valor", lambda *a, **k: next(respostas, None))
    motivo, quando = servico.motivo_espera(C, dt(24, 10))
    assert motivo.startswith("Afastado") and quando == dt(27, 8)


def test_usuario_interno_nao_espera():
    assert servico.motivo_espera({"id_colaborador": None}, dt(24, 3)) == (None, dt(24, 3))
