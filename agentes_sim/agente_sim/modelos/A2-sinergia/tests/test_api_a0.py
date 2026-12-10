"""Verifica o cadastro, a chamada REST direta e o reenvio após reinício."""

import json
import time
from uuid import uuid4

from agente_a2 import api_a0
from fastapi.testclient import TestClient
from httpx import AsyncClient, MockTransport, Response


def test_cadastro_e_resposta_direta(monkeypatch, tmp_path, agente):
    for nome, valor in {
        "A0_URL": "http://a0.invalid",
        "A2_HOST_PUBLICO": "a2-sinergia",
        "CODIGO_REGISTRO": "codigo-ficticio",
        "A2_ESTADO_API": str(tmp_path / "api.sqlite3"),
    }.items():
        monkeypatch.setenv(nome, valor)

    chamadas = []

    def a0(request):
        chamadas.append(request.url.path)
        if request.url.path == "/agentes/registrar":
            corpo = json.loads(request.content)
            assert corpo["cartao"]["agente"] == "A2"
            assert corpo["cartao"]["simulado"] is False
            assert corpo["endereco"]["host"] == "a2-sinergia"
            return Response(200, json={"token": "token-ficticio", "situacao": "AGUARDANDO_APROVACAO"})
        assert request.url.path == "/agentes/A2/sinal"
        assert request.headers["Authorization"] == "Bearer token-ficticio"
        return Response(200, json={"situacao": "APROVADO"})

    monkeypatch.setattr(
        api_a0.httpx, "AsyncClient", lambda **kwargs: AsyncClient(transport=MockTransport(a0), **kwargs)
    )
    real = agente()
    monkeypatch.setattr(api_a0, "criar_agente_a2", lambda: real)
    id_mensagem = str(uuid4())
    tarefa = {
        "protocolo": "sinergia/1",
        "tipo": "TAREFA",
        "id_mensagem": id_mensagem,
        "origem": "A0",
        "destino": "A2",
        "acao": "a2.responder",
        "correlacao": {"thread_id": "portal-42", "id_tarefa": id_mensagem},
        "contexto": {
            "perfil": "FUNCIONARIO",
            "id_colaborador": 42,
            "canal": "portal",
            "data_hora": "2026-11-25T09:00:00-03:00",
        },
        "payload": {"pergunta": "posso vender minhas férias?", "intencao": "F2"},
    }
    bearer = {"Authorization": "Bearer token-ficticio"}
    with TestClient(api_a0.app) as cliente:
        prazo = time.monotonic() + 2
        while cliente.get("/saude").json()["situacao_cadastro"] != "APROVADO":
            assert time.monotonic() < prazo
            time.sleep(0.01)
        assert cliente.get("/cartao").json()["acoes"] == [
            "a2.responder",
            "a2.orientar_epi",
            "a2.acompanhar_afastamento",
        ]
        assert cliente.post("/tarefas", json=tarefa).status_code == 401
        assert cliente.post("/tarefas", json={**tarefa, "destino": "A3"}, headers=bearer).status_code == 422
        resposta = cliente.post("/tarefas", json=tarefa, headers=bearer)
        assert resposta.status_code == 200
        resultado = resposta.json()
        assert resultado["em_resposta_a"] == id_mensagem
        assert resultado["correlacao"]["thread_id"] == "portal-42"
        assert resultado["status"] == "OK"
        saida = resultado["saidas"][0]
        assert saida["para"] == {"perfil": "FUNCIONARIO", "id_colaborador": 42}
        assert saida["titulo"] and saida["texto"] and saida["fontes"]
        assert cliente.post("/tarefas", json=tarefa, headers=bearer).json() == resultado
        assert cliente.post("/tarefas", json={**tarefa, "payload": {}}, headers=bearer).status_code == 409

        id_epi = str(uuid4())
        tarefa_epi = {
            **tarefa,
            "id_mensagem": id_epi,
            "acao": "a2.orientar_epi",
            "correlacao": {"thread_id": "epi-57", "id_tarefa": id_epi},
            "contexto": {**tarefa["contexto"], "id_colaborador": 57},
            "payload": {"id_alerta": 901, "id_colaborador": 57, "id_epi": 12, "situacao": "vida_util_15d"},
        }
        resp_epi = cliente.post("/tarefas", json=tarefa_epi, headers=bearer)
        assert resp_epi.status_code == 200
        assert resp_epi.json()["payload"]["base"] == "epi"

        id_afast = str(uuid4())
        tarefa_afast = {
            **tarefa,
            "id_mensagem": id_afast,
            "acao": "a2.acompanhar_afastamento",
            "correlacao": {"id_caso": 99, "thread_id": "afast-99", "id_tarefa": id_afast},
            "registro_inicial": {"id_colaborador": 42, "nome": "Carla Souza"},
            "payload": {
                "id_caso": 99,
                "marco": "retorno",
                "dias": 30,
                "prazos_legais": ["exame_retorno"],
            },
        }
        resp_afast = cliente.post("/tarefas", json=tarefa_afast, headers=bearer)
        assert resp_afast.status_code == 200
        res_afast = resp_afast.json()
        assert res_afast["status"] == "OK"
        assert res_afast["estado_proposto"] is None
        assert res_afast["em_resposta_a"] == id_afast
        assert res_afast["payload"]["marco"] == "retorno"
        assert res_afast["saidas"][0]["fontes"]
        assert "exame de retorno" in res_afast["saidas"][0]["texto"]
        assert cliente.post("/tarefas", json=tarefa_afast, headers=bearer).json() == res_afast

        id_marco_inv = str(uuid4())
        resp_marco_inv = cliente.post(
            "/tarefas",
            json={
                **tarefa_afast,
                "id_mensagem": id_marco_inv,
                "correlacao": {"id_caso": 99, "thread_id": "afast-99", "id_tarefa": id_marco_inv},
                "payload": {"id_caso": 99, "marco": "meio", "dias": 10},
            },
            headers=bearer,
        )
        assert resp_marco_inv.status_code == 200
        assert resp_marco_inv.json()["status"] == "ERRO"
        assert resp_marco_inv.json()["erro"]["codigo"] == "PAYLOAD_INVALIDO"

    assert chamadas == ["/agentes/registrar", "/agentes/A2/sinal"]
    with TestClient(api_a0.app) as cliente:
        assert cliente.post("/tarefas", json=tarefa, headers=bearer).json() == resultado
        assert chamadas.count("/agentes/registrar") == 1
