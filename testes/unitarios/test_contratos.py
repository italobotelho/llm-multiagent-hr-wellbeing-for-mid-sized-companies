"""Validação do envelope sinergia/1."""

import uuid
from datetime import datetime

import pytest
from pydantic import ValidationError
from sinergia_comum.json_html import json_colorido
from sinergia_contratos import Contexto, Resultado, Tarefa, nova_tarefa, resultado_para

CTX = Contexto(
    id_colaborador=2, perfil="COLABORADOR", canal="portal", data_hora=datetime(2026, 11, 24, 10, 0)
)


def test_nova_tarefa_preenche_destino_e_correlacao():
    t = nova_tarefa("a2.responder", contexto=CTX, payload={"pergunta": "x"}, id_caso=None, thread_id="th")
    assert t.destino == "A2" and t.origem == "A0" and t.correlacao.id_tarefa == str(t.id_mensagem)
    assert Tarefa.model_validate_json(t.model_dump_json()) == t


def test_acao_desconhecida_e_destino_errado():
    with pytest.raises(ValidationError, match="ação desconhecida"):
        Tarefa(acao="a9.nada", origem="A0", destino="A1", contexto=CTX)
    with pytest.raises(ValidationError, match="é do A1"):
        Tarefa(acao="a1.conversar", origem="A0", destino="A2", contexto=CTX)


def test_campo_extra_recusado():
    with pytest.raises(ValidationError):
        Tarefa(acao="a1.conversar", origem="A0", destino="A1", contexto=CTX, inventado=1)


def test_resultado_erro_exige_erro_e_evento_conhecido():
    t = nova_tarefa("a1.conversar", contexto=CTX)
    with pytest.raises(ValidationError, match="exige o campo erro"):
        resultado_para(t, status="ERRO")
    with pytest.raises(ValidationError, match="evento desconhecido"):
        resultado_para(t, eventos=[{"tipo": "nao.existe"}])
    r = resultado_para(t, estado_proposto="NOVO", eventos=[{"tipo": "atestado.invalido", "dados": {}}])
    assert r.em_resposta_a == t.id_mensagem and r.origem == "A1" and r.destino == "A0"


def test_resultado_de_outro_agente_recusado():
    with pytest.raises(ValidationError):
        Resultado(acao="a1.conversar", origem="A2", destino="A0", em_resposta_a=uuid.uuid4(), status="OK")


def test_estado_invalido_recusado():
    t = nova_tarefa("a1.conversar", contexto=CTX)
    with pytest.raises(ValidationError):
        resultado_para(t, estado_proposto="INVENTADO")


def test_json_colorido_escapa_html():
    html = json_colorido({"a": "<script>", "n": 1, "b": True, "z": None})
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert (
        'class="chave"' in html
        and 'class="numero">1' in html
        and 'class="bool">true' in html
        and 'class="nulo"' in html
    )
