"""Testes de fallback em cascata e cooldown 429 no LLM do A2."""

from __future__ import annotations

import json
import re
import sys
from types import SimpleNamespace

import pytest
from agente_a2.llm import cliente as cli_mod
from agente_a2.llm.cliente import ClienteGroq, limpar_cooldowns


@pytest.fixture(autouse=True)
def _limpar_cooldown():
    limpar_cooldowns()
    yield
    limpar_cooldowns()


def _tarefa_pergunta(pergunta: str = "Quantos dias de férias eu tenho?") -> dict:
    return {
        "protocolo": "sinergia/1",
        "id_mensagem": "msg-fb-a2-1",
        "tipo": "TAREFA",
        "origem": "A0",
        "destino": "A2",
        "acao": "a2.responder",
        "contexto": {"id_colaborador": 42, "perfil": "colaborador", "canal": "portal"},
        "payload": {"pergunta": pergunta, "intencao": "F2"},
    }


def test_a2_cliente_groq_fallback_429_cooldown_e_strip_think(monkeypatch: pytest.MonkeyPatch) -> None:
    chamadas: list[tuple[str, int, float]] = []

    class FakeChatGroq:
        def __init__(self, *, model: str, max_retries: int, timeout: float, **kwargs):
            self.model = model
            chamadas.append((model, max_retries, timeout))

        def invoke(self, mensagens):
            if self.model == "openai/gpt-oss-120b":
                raise RuntimeError("Error code: 429 - rate limit TPM")
            payload = {
                "resposta": "Você tem direito a férias após 12 meses.",
                "ids_usados": ["F2-Q001"],
                "cobertura": "total",
            }
            return SimpleNamespace(content=f"<think>raciocinio interno</think>\n{json.dumps(payload)}")

    monkeypatch.setitem(sys.modules, "langchain_groq", SimpleNamespace(ChatGroq=FakeChatGroq))

    cli = ClienteGroq("gsk_teste", "openai/gpt-oss-120b", timeout_s=15)
    texto, modelo_usado, motivo_fb = cli.gerar_detalhado([("user", "ferias?")])

    assert modelo_usado == "groq/openai/gpt-oss-20b"
    assert motivo_fb == "openai/gpt-oss-120b:RuntimeError"
    assert "<think>" not in texto
    assert chamadas == [("openai/gpt-oss-120b", 0, 12.0), ("openai/gpt-oss-20b", 0, 10.0)]

    # Na chamada seguinte dentro dos 45s, pula 120b diretamente.
    chamadas.clear()
    _, modelo_usado2, motivo_fb2 = cli.gerar_detalhado([("user", "ferias?")])
    assert modelo_usado2 == "groq/openai/gpt-oss-20b"
    assert motivo_fb2 is None
    assert chamadas == [("openai/gpt-oss-20b", 0, 12.0)]


def test_a2_responder_registra_modelo_fallback_e_cai_para_extrativo_se_todos_falharem(
    agente, store, embedder, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 1) Backup retorna JSON válido com citação real da base recuperada.
    class FakeChatGroqBackup:
        def __init__(self, *, model: str, **kwargs):
            self.model = model

        def invoke(self, mensagens):
            if self.model == "openai/gpt-oss-120b":
                raise RuntimeError("Error code: 429 - rate limit")
            # Pega o primeiro id_pergunta real dos blocos <trecho id="..."> enviados ao LLM.
            user_txt = mensagens[-1][1]
            ids_disp = re.findall(r'<trecho id="([^"]+)"', user_txt)
            id_escolhido = ids_disp[0] if ids_disp else "BEN-Q001"
            payload = {
                "resposta": "Conforme a política vigente de benefícios e férias da empresa.",
                "ids_usados": [id_escolhido],
                "cobertura": "total",
            }
            return SimpleNamespace(content=json.dumps(payload))

    monkeypatch.setitem(sys.modules, "langchain_groq", SimpleNamespace(ChatGroq=FakeChatGroqBackup))
    cli = ClienteGroq("gsk_teste", "openai/gpt-oss-120b", timeout_s=15)
    a2 = agente(llm=cli)
    exec_ok = a2.executar_detalhado(_tarefa_pergunta("Como funciona o benefício de férias?"))
    assert exec_ok.resultado.status == "OK"
    assert exec_ok.resultado.decisao.usou_llm is True
    assert exec_ok.resultado.decisao.modelo == "groq/openai/gpt-oss-20b"
    assert "fallback modelo" in exec_ok.resultado.decisao.motivo

    # 2) Se todos os modelos falham, não quebra: cai para modo extrativo determinístico.
    limpar_cooldowns()

    class FakeChatGroqFalhaTotal:
        def __init__(self, **kwargs):
            pass

        def invoke(self, mensagens):
            raise TimeoutError("timeout em cascata")

    monkeypatch.setitem(sys.modules, "langchain_groq", SimpleNamespace(ChatGroq=FakeChatGroqFalhaTotal))
    cli_falha = ClienteGroq("gsk_teste", "openai/gpt-oss-120b", timeout_s=15)
    a2_ext = agente(llm=cli_falha)
    t2 = _tarefa_pergunta("Como funciona o benefício de férias?")
    t2["id_mensagem"] = "msg-fb-a2-2"
    exec_ext = a2_ext.executar_detalhado(t2)
    assert exec_ext.resultado.status == "OK"
    assert exec_ext.telemetria["modo"] == "extrativo"
    assert cli_mod._em_cooldown("openai/gpt-oss-120b") is False
