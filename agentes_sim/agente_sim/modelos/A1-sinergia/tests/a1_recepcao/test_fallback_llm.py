"""Testes de fallback em cascata e HITL no A1 (`extrator_llm.py` e `servico.py`)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from sinergia.agentes.a1_recepcao import (
    A1Config,
    AnaliseConversaA1,
    RepositorioA1Memoria,
    ResultadoOCR,
    ServicoA1,
    analisar_conversa_atestado,
    extrator_llm,
)
from sinergia.agentes.a1_recepcao import servico as servico_a1

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def _carregar_fixture(relpath: str) -> dict[str, Any]:
    return json.loads((FIXTURES_DIR / relpath).read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def _limpar_estado_llm():
    extrator_llm.limpar_cooldowns()
    extrator_llm._criar_chat_groq_cacheado.cache_clear()
    yield
    extrator_llm.limpar_cooldowns()
    extrator_llm._criar_chat_groq_cacheado.cache_clear()


def test_a1_cascata_429_salta_para_backup_e_aplica_cooldown(monkeypatch: pytest.MonkeyPatch) -> None:
    tentativas: list[tuple[str, int]] = []

    class CascataChatGroq:
        def __init__(self, *, model: str, max_retries: int, **kwargs: Any):
            self.model = model
            tentativas.append((model, max_retries))

        def with_structured_output(self, schema: type[AnaliseConversaA1], **kwargs: Any):
            return self

        def invoke(self, mensagens: Any) -> AnaliseConversaA1:
            if self.model == "openai/gpt-oss-120b":
                raise RuntimeError("Error code: 429 - rate limit exceeded")
            return AnaliseConversaA1(
                texto_resposta="Recebi seu aviso, por favor envie a foto do atestado.",
                faltando=["arquivo"],
                solicitou_alteracao_contato=False,
                confianca=0.92,
                motivo="ok via backup",
            )

    monkeypatch.setattr(extrator_llm, "ChatGroq", CascataChatGroq)
    cfg = A1Config(groq_api_key="gsk_teste", llm_model="openai/gpt-oss-120b")

    analise, decisao = analisar_conversa_atestado("vou faltar hoje", config=cfg)
    assert decisao.usou_llm is True
    assert decisao.modelo == "openai/gpt-oss-20b"
    assert "fallback apos openai/gpt-oss-120b" in decisao.motivo
    assert tentativas == [("openai/gpt-oss-120b", 0), ("openai/gpt-oss-20b", 0)]
    assert "envie a foto" in analise.texto_resposta

    # Segunda chamada dentro do cooldown pula o modelo 120b em 429.
    tentativas.clear()
    _, decisao2 = analisar_conversa_atestado("vou enviar ja", config=cfg)
    assert decisao2.modelo == "openai/gpt-oss-20b"
    assert tentativas == [("openai/gpt-oss-20b", 0)]


def test_a1_esgotamento_cascata_cai_para_hitl_e_deterministico(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class FalhaTotalGroq:
        chamadas: list[str] = []

        def __init__(self, *, model: str, **kwargs: Any):
            self.model = model
            FalhaTotalGroq.chamadas.append(model)

        def with_structured_output(self, schema: type[Any], **kwargs: Any):
            return self

        def invoke(self, mensagens: Any) -> Any:
            raise TimeoutError("timeout na Groq")

    monkeypatch.setattr(extrator_llm, "ChatGroq", FalhaTotalGroq)

    arq = tmp_path / "atestado_teste.png"
    arq.write_bytes(b"fake-png")
    monkeypatch.setattr(
        servico_a1,
        "processar_arquivo_atestado",
        lambda *a, **k: ResultadoOCR(
            arquivo_uri=str(arq),
            mime="image/png",
            texto_extraido="ATESTADO MEDICO CRM 123456 SP 2 dias",
            confianca_media=0.95,
            legibilidade="ok",
            sha256="abc123",
        ),
    )

    cfg = A1Config(groq_api_key="gsk_teste", politica_extrair_cid=False)
    srv = ServicoA1(config=cfg, repositorio=RepositorioA1Memoria(), persistir_extracao=False)

    t_doc = _carregar_fixture("a1.processar_documento/carla_divergencia_dias.tarefa.json")
    t_doc["id_mensagem"] = "msg-fallback-doc-1"
    t_doc["payload"]["arquivo_uri"] = str(arq)
    t_doc["payload"]["sha256"] = "abc123"
    res_doc = srv.executar(t_doc)
    assert res_doc["status"] == "PRECISA_HUMANO"
    assert res_doc["estado_proposto"] == "EM_VALIDACAO_RH"
    assert res_doc["decisao"]["usou_llm"] is False
    assert "validação manual do RH" in res_doc["saidas"][0]["texto"]
    assert FalhaTotalGroq.chamadas == [
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
        "qwen/qwen3.8-27b",
    ]

    # Em a1.conversar, quando a cascata falha, cai para orientação determinística sem erro 500.
    extrator_llm.limpar_cooldowns()
    t_conv = _carregar_fixture("a1.conversar/falta_arquivo.tarefa.json")
    t_conv["id_mensagem"] = "msg-fallback-conv-1"
    res_conv = srv.executar(t_conv)
    assert res_conv["status"] == "OK"
    assert res_conv["decisao"]["usou_llm"] is False
    assert "/ausencia" in res_conv["saidas"][0]["texto"]
