"""Camada de observabilidade (sinergia_observabilidade): privacidade, no-op quando desligada, métricas por rota-modelo
e trace do LangGraph + LLM exportada para a memória (sem Langfuse no ar), inclusive a continuação por traceparent."""

from __future__ import annotations

import json
import uuid
from typing import TypedDict

import pytest
import sinergia_observabilidade as obs
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sinergia_observabilidade import privacidade, rastreamento

DADO_SENSIVEL = "Meu CPF é 123.456.789-09 e estou com dengue"


# --------------------------------------------------------------------------- privacidade
def test_mascara_deixa_passar_so_valores_tecnicos():
    m = privacidade.mascarar(
        data={
            "texto": DADO_SENSIVEL,
            "id_colaborador": 42,
            "nome": "Maria Silva",
            "tipo_rota": "A2",
            "rota": {"como": "llm", "intencao": "F2", "motivo": "perguntou sobre férias"},
            "acao": "a2.responder",
            "status": "Maria Silva",
            "codigo": "12345678909",
            "manual": False,
        }
    )
    assert m["tipo_rota"] == "A2" and m["acao"] == "a2.responder" and m["manual"] is False
    assert m["rota"]["como"] == "llm" and m["rota"]["intencao"] == "F2"
    assert m["texto"].startswith("[omitido") and m["rota"]["motivo"].startswith("[omitido")
    assert m["id_colaborador"] == "[omitido]" and m["nome"].startswith("[omitido")
    assert m["status"].startswith("[omitido")  # chave permitida, mas valor com espaço não é técnico
    assert m["codigo"].startswith("[omitido")  # número longo (CPF sem pontos) nunca passa
    texto = json.dumps(m, ensure_ascii=False)
    assert "123.456" not in texto and "dengue" not in texto and "Maria" not in texto


def test_mascara_mensagens_do_llm():
    m = privacidade.mascarar(
        data=[{"role": "system", "content": "prompt"}, {"role": "user", "content": DADO_SENSIVEL}]
    )
    assert m[1]["role"] == "user" and m[1]["content"].startswith("[omitido")
    assert privacidade.mascarar(data="texto solto") == "[omitido: 11 car.]"


def test_mensagem_de_erro_sem_dados():
    msg = (
        "1 validation error for Tarefa\nnome\n  Input should be a valid integer [type=int_parsing, "
        "input_value='João 123.456.789-09', input_type=str]"
    )
    limpo = privacidade.limpar_mensagem(msg)
    assert "João" not in limpo and "123.456" not in limpo and "int_parsing" in limpo
    assert "[email]" in privacidade.limpar_mensagem("falhou para joao@exemplo.com.br")
    assert "[número]" in privacidade.limpar_mensagem("protocolo 98765432")


def test_pseudonimo_estavel_e_sem_o_id(monkeypatch):
    monkeypatch.delenv("OBS_SAL_PSEUDONIMO", raising=False)
    assert obs.pseudonimo("funcionario-42-abcdef") is None
    monkeypatch.setenv("OBS_SAL_PSEUDONIMO", "segredo-ficticio-do-teste")
    p = obs.pseudonimo("funcionario-42-abcdef")
    assert p == obs.pseudonimo("funcionario-42-abcdef") and p.startswith("conversa-")
    assert "funcionario" not in p and obs.pseudonimo(None) is None


# --------------------------------------------------------------------------- desligada = no-op
def test_desligada_nao_faz_nada(monkeypatch):
    monkeypatch.setattr(rastreamento, "cliente", None)
    monkeypatch.setattr(obs, "_metricas", False)
    with obs.operacao("x", entrada={"a": 1}) as op:
        op.registrar({"b": 2})
    with pytest.raises(ValueError, match="original"), obs.operacao("x"):
        raise ValueError("original")
    assert obs.cabecalhos_rastreamento() == {}

    def f():
        return 1

    assert obs.com_contexto(f) is f
    app = FastAPI()
    assert obs.instrumentar_app(app) is app and app.user_middleware == []


# --------------------------------------------------------------------------- métricas
def test_metricas_http_usam_rota_modelo(monkeypatch):
    from prometheus_client import REGISTRY

    monkeypatch.setattr(rastreamento, "cliente", None)
    monkeypatch.setattr(obs, "_metricas", True)
    monkeypatch.setattr(obs, "_servico", "teste-metricas")
    app = FastAPI()

    @app.get("/itens/{id_item}")
    def item(id_item: int):
        return {"ok": True}

    obs.instrumentar_app(app, rastrear=())
    c = TestClient(app)
    assert c.get("/itens/98765").json() == {"ok": True}
    assert c.get("/nao-existe").status_code == 404
    base = {"servico": "teste-metricas", "metodo": "GET"}
    assert (
        REGISTRY.get_sample_value(
            "sinergia_http_requisicoes_total", {**base, "rota": "/itens/{id_item}", "status": "200"}
        )
        == 1
    )
    assert (
        REGISTRY.get_sample_value(
            "sinergia_http_requisicoes_total", {**base, "rota": "nao_mapeada", "status": "404"}
        )
        == 1
    )
    rotulos = [s.labels for m in REGISTRY.collect() if m.name.startswith("sinergia_http") for s in m.samples]
    assert not any("98765" in v for r in rotulos for v in r.values())


def test_metricas_de_tarefa_por_agente(monkeypatch):
    from prometheus_client import REGISTRY

    monkeypatch.setattr(obs, "_metricas", True)
    obs.registrar_tarefa_agente("A9", "a9.teste", "falha", 0.2, "rede")
    assert (
        REGISTRY.get_sample_value(
            "sinergia_agente_tarefas_total", {"agente": "A9", "acao": "a9.teste", "resultado": "falha"}
        )
        == 1
    )
    assert (
        REGISTRY.get_sample_value(
            "sinergia_agente_falhas_comunicacao_total", {"agente": "A9", "motivo": "rede"}
        )
        == 1
    )


# --------------------------------------------------------------------------- traces (exportador em memória)
@pytest.fixture
def langfuse_memoria(monkeypatch):
    from langfuse import Langfuse
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    # o SDK guarda um cliente por chave pública: chave nova por teste para ter um exportador novo
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", f"pk-lf-teste-{uuid.uuid4().hex[:8]}")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-teste-unitario")
    monkeypatch.setenv("LANGFUSE_BASE_URL", "http://127.0.0.1:9")
    monkeypatch.setenv(rastreamento.VAR_HOOK, "1")  # desfeito no fim: o hook do LangChain fica inerte depois
    exportador = InMemorySpanExporter()
    cliente = Langfuse(
        tracer_provider=TracerProvider(),
        span_exporter=exportador,
        mask=privacidade.mascarar,
        mask_otel_spans=privacidade.mascarar_spans,
    )
    monkeypatch.setattr(rastreamento, "cliente", cliente)
    monkeypatch.setattr(obs, "_metricas", False)
    rastreamento._registrar_hook_langchain()
    yield cliente, exportador
    cliente.flush()


def test_trace_do_grafo_com_llm_mascarada_e_continuada_em_outro_servico(langfuse_memoria):
    from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
    from langchain_core.messages import AIMessage
    from langgraph.graph import END, START, StateGraph
    from opentelemetry import context as otel_contexto

    cliente, exportador = langfuse_memoria
    llm = GenericFakeChatModel(
        messages=iter(
            [
                AIMessage(
                    content="resposta com CPF 123.456.789-09",
                    usage_metadata={"input_tokens": 11, "output_tokens": 7, "total_tokens": 18},
                )
            ]
        )
    )

    class E(TypedDict, total=False):
        texto: str
        tipo_rota: str
        resposta: str

    g = StateGraph(E)
    g.add_node("classificar", lambda s: {"tipo_rota": "A2"})
    g.add_node("responder", lambda s: {"resposta": llm.invoke([("human", s["texto"])]).content})
    g.add_edge(START, "classificar")
    g.add_conditional_edges(
        "classificar", lambda s: "responder" if s["tipo_rota"] == "A2" else END, ["responder", END]
    )
    g.add_edge("responder", END)
    obs.permitir_valores(*g.nodes)
    grafo = g.compile()

    with obs.operacao(
        "A0 · conversa", sessao=obs.pseudonimo("funcionario-42-x"), nome_trace="sinergia.conversa"
    ):
        grafo.invoke({"texto": DADO_SENSIVEL})
        cabecalhos = obs.cabecalhos_rastreamento()
    assert cabecalhos["traceparent"].startswith("00-")
    # do baggage W3C só atravessa o id da trace do Langfuse (avisa ao agente que a raiz já existe)
    assert set(cabecalhos) <= {"traceparent", "tracestate", "baggage"}
    assert cabecalhos["baggage"].startswith("langfuse_trace_id=") and "," not in cabecalhos["baggage"]

    # "outro contêiner": continua a trace a partir do traceparent recebido
    token = otel_contexto.attach(rastreamento.contexto_de(cabecalhos))
    try:
        with obs.operacao("A2 · POST /tarefas", metrica=None):
            pass
    finally:
        otel_contexto.detach(token)
    cliente.flush()

    spans = exportador.get_finished_spans()
    nomes = {s.name for s in spans}
    assert {"A0 · conversa", "classificar", "responder", "A2 · POST /tarefas"} <= nomes, nomes
    assert len({s.context.trace_id for s in spans}) == 1  # uma trace só, do A0 ao "A2"
    raiz = next(s for s in spans if s.name == "A0 · conversa")
    remoto = next(s for s in spans if s.name == "A2 · POST /tarefas")
    assert remoto.parent.span_id == raiz.context.span_id
    # o span do "outro serviço" não pode virar uma raiz própria (seria uma trace duplicada na interface)
    assert raiz.attributes.get("langfuse.internal.is_app_root") is True
    assert not remoto.attributes.get("langfuse.internal.is_app_root")

    tudo = json.dumps([dict(s.attributes) for s in spans], ensure_ascii=False, default=str)
    assert "123.456.789" not in tudo and "dengue" not in tudo and "funcionario-42" not in tudo
    assert '\\"A2\\"' in tudo or '"A2"' in tudo  # a decisão de rota continua visível
    geracoes = [s for s in spans if s.attributes.get("langfuse.observation.type") == "generation"]
    assert len(geracoes) == 1, "cada chamada ao LLM deve produzir uma única generation"
    uso = json.loads(geracoes[0].attributes["langfuse.observation.usage_details"])
    assert uso.get("input") == 11 and uso.get("output") == 7


def test_baggage_recebido_so_aceita_o_id_da_trace():
    from opentelemetry import baggage

    ctx = rastreamento.contexto_de(
        {
            "traceparent": "00-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-01",
            "baggage": "usuario=maria,langfuse_trace_id=0af7651916cd43dd8448eb211c80319c,cpf=12345678909",
        }
    )
    assert baggage.get_baggage("langfuse_trace_id", ctx) == "0af7651916cd43dd8448eb211c80319c"
    assert baggage.get_baggage("usuario", ctx) is None and baggage.get_baggage("cpf", ctx) is None


def test_erro_no_bloco_vira_nivel_error_com_mensagem_limpa(langfuse_memoria):
    cliente, exportador = langfuse_memoria
    with pytest.raises(RuntimeError), obs.operacao("A1 · OCR do documento", metrica=None):
        raise RuntimeError("falhou lendo o CPF 123.456.789-09 de joao@exemplo.com")
    cliente.flush()
    span = next(s for s in exportador.get_finished_spans() if s.name == "A1 · OCR do documento")
    assert span.attributes["langfuse.observation.level"] == "ERROR"
    msg = span.attributes["langfuse.observation.status_message"]
    assert "RuntimeError" in msg and "123.456" not in msg and "joao@" not in msg
    assert not span.events  # sem evento de exceção com traceback e mensagem crua


def test_telemetria_oculta_chaves_livres_e_mensagem_de_excecao():
    dados = privacidade.mascarar(data={"pessoa@exemplo.com": {"modelo": "dado-secreto"}, "trechos": 3})
    assert dados == {"[campo 1]": "[omitido]", "trechos": 3}
    assert privacidade.categoria_erro("RuntimeError: Maria Silva tomou um medicamento") == "RuntimeError"
    assert privacidade.categoria_erro("Maria Silva tomou um medicamento") == "Falha de execução"
    assert privacidade.categoria_erro("HTTP 504") == "HTTP 504"


def test_continuacao_restaura_contexto_anterior(langfuse_memoria):
    cliente, exportador = langfuse_memoria
    with obs.operacao("Tarefa manual", metrica=None):
        anterior = obs.cabecalhos_rastreamento()["traceparent"]
    with obs.operacao("Trace independente", metrica=None):
        independente = obs.cabecalhos_rastreamento()["traceparent"]
        with obs.continuar_trace({"traceparent": anterior}):
            with obs.operacao("Callback", metrica=None):
                callback = obs.cabecalhos_rastreamento()["traceparent"]
        assert obs.cabecalhos_rastreamento()["traceparent"] == independente
    assert callback.split("-")[1] == anterior.split("-")[1]
    assert callback.split("-")[1] != independente.split("-")[1]
    cliente.flush()
    spans = {s.name: s for s in exportador.get_finished_spans()}
    assert spans["Callback"].parent.span_id == spans["Tarefa manual"].context.span_id


def test_falha_ao_abrir_observacao_nao_interrompe_execucao(monkeypatch):
    class ClienteIndisponivel:
        def start_as_current_observation(self, **kwargs):
            raise ConnectionError("exportador indisponível")

    monkeypatch.setattr(rastreamento, "cliente", ClienteIndisponivel())
    with obs.operacao("Processamento", metrica=None) as op:
        op.registrar({"trechos": 2})
    assert op.saida == {"trechos": 2}
