"""Fixtures do agente simulado: sobe o app em memória (TestClient), sem cadastro automático no A0."""

import importlib
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

EXEMPLOS = Path(__file__).resolve().parents[1] / "tarefas_exemplo"


def exemplo(acao: str) -> dict:
    return json.loads((EXEMPLOS / f"{acao}.json").read_text())


@pytest.fixture
def agente(tmp_path, monkeypatch):
    """Fábrica: agente("A1") devolve (cliente, módulo servidor)."""
    abertos = []

    def criar(nome: str):
        monkeypatch.setenv("AGENTE", nome)
        monkeypatch.setenv("SEM_CADASTRO", "1")
        monkeypatch.setenv("PASTA_DADOS", str(tmp_path / nome))
        import agente_sim.servidor as srv

        srv = importlib.reload(srv)
        cliente = TestClient(srv.app)
        cliente.__enter__()
        abertos.append(cliente)
        return cliente, srv

    yield criar
    for c in abertos:
        c.__exit__(None, None, None)


TESTE = {"X-Sinergia-Teste": "1"}
