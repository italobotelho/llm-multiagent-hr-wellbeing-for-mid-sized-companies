"""Fumaça da observabilidade: um percurso sintético pelo A0 → A1, A2 e A3 com dados fictícios.

Parte funcional (sempre): login de funcionário e do RH fictícios, mensagens que o A0 responde sozinho e que vão
ao A1 (atestado), ao A2 (pergunta de benefício) e ao A3 (chat de dados do RH); confere que as TAREFAS foram
respondidas. Serve para comparar o sistema com a observabilidade ligada e desligada.

Parte de telemetria (só com `make obs-up` e observabilidade/.env.instrumentacao ativo): métricas no Prometheus,
trace distribuída no Langfuse (mesma trace no A0 e no agente) e ausência do CPF sintético e do texto das mensagens.
Precisa de `make up && make agentes`. Grava conversas e tarefas no banco fictício, como os testes e2e.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import httpx
import pytest

from ..e2e.conftest import bd, colaborador_livre, entrar
from ..integracao.conftest import A0, Sessao, esperar

RAIZ = Path(__file__).resolve().parents[2]
ARQ_INSTRUMENTACAO = Path(
    os.getenv("SINERGIA_OBS_INSTR_FILE", str(RAIZ / "observabilidade" / ".env.instrumentacao"))
)
PROMETHEUS = os.getenv("SINERGIA_PROMETHEUS_URL", "http://localhost:9090").rstrip("/")
LANGFUSE = os.getenv("SINERGIA_LANGFUSE_URL", "http://localhost:3000").rstrip("/")
CPF_SINTETICO = "529.982.247-25"
PERGUNTA_A2 = "Posso dividir minhas férias?"


def _env_instrumentacao() -> dict[str, str]:
    if not ARQ_INSTRUMENTACAO.exists():
        return {}
    pares = (
        linha.split("=", 1)
        for linha in ARQ_INSTRUMENTACAO.read_text().splitlines()
        if "=" in linha and not linha.lstrip().startswith("#")
    )
    return {k.strip(): v.strip() for k, v in pares}


@pytest.fixture(scope="module")
def percurso():
    try:
        httpx.get(f"{A0}/saude", timeout=3).raise_for_status()
    except httpx.HTTPError:
        pytest.skip("núcleo fora do ar: rode `make up && make agentes`")
    inicio = bd().valor("SELECT now()")
    t0 = time.time()  # antes de enviar: a 1ª chamada ao A2 pode levar ~10 s (carga do modelo de embeddings)
    c = colaborador_livre(email=False)
    s = entrar(c["login"])
    s.post("/chat/mensagem", data={"texto": "oi"})
    s.post("/chat/mensagem", data={"texto": PERGUNTA_A2})
    s.post("/chat/mensagem", data={"texto": f"Quero enviar um atestado. Meu CPF é {CPF_SINTETICO}"})
    rh = Sessao("rh")
    rh.post("/rh/chat/nova", hx=False)
    rh.post("/rh/chat/mensagem", data={"texto": "Quantos atestados tivemos este mês?"})
    return {"inicio": inicio, "colaborador": c, "t0": t0}


def _tarefas(desde) -> list[dict]:
    return bd().linhas(
        """SELECT destino, acao, status, duracao_ms FROM orquestracao.tarefa_agente
                          WHERE enviada_em >= :d ORDER BY id_tarefa_agente""",
        d=desde,
    )


def test_percurso_funcional_a1_a2_a3(percurso):
    tarefas = esperar(lambda: (t := _tarefas(percurso["inicio"])) and len(t) >= 3 and t, segundos=30)
    feitas = {(t["destino"], t["acao"]): t["status"] for t in tarefas}
    assert feitas.get(("A2", "a2.responder")) == "RESPONDIDA", tarefas
    assert feitas.get(("A1", "a1.conversar")) == "RESPONDIDA", tarefas
    assert feitas.get(("A3", "a3.consultar_dados")) == "RESPONDIDA", tarefas


# --------------------------------------------------------------------------- telemetria
@pytest.fixture(scope="module")
def obs_ligada():
    env = _env_instrumentacao()
    if env.get("OBS_METRICAS") != "1" and env.get("OBS_LANGFUSE") != "1":
        pytest.skip("observabilidade desligada (sem observabilidade/.env.instrumentacao ativo)")
    return env


def _promql(consulta: str) -> list[dict]:
    r = httpx.get(f"{PROMETHEUS}/api/v1/query", params={"query": consulta}, timeout=10)
    r.raise_for_status()
    return r.json()["data"]["result"]


def test_prometheus_coleta_os_servicos_e_as_tarefas(percurso, obs_ligada):
    if obs_ligada.get("OBS_METRICAS") != "1":
        pytest.skip("OBS_METRICAS desligado")
    try:
        httpx.get(f"{PROMETHEUS}/-/ready", timeout=3).raise_for_status()
    except httpx.HTTPError:
        pytest.skip("Prometheus fora do ar: rode `make obs-up`")
    alvos = {r["metric"]["job"]: r["value"][1] for r in _promql('up{camada=~"nucleo|agente"}')}
    assert {"sinergia-a0", "sinergia-a1", "sinergia-a2", "sinergia-a3"} <= set(alvos), alvos
    assert all(v == "1" for v in alvos.values()), alvos
    agentes = esperar(
        lambda: (
            {r["metric"]["agente"] for r in _promql("sinergia_agente_tarefas_total")} >= {"A1", "A2", "A3"}
        ),
        segundos=40,
        passo=3,
    )
    assert agentes, _promql("sinergia_agente_tarefas_total")
    # labels de baixa cardinalidade: nenhuma série com id de pessoa, de conversa ou de trace
    series = httpx.get(
        f"{PROMETHEUS}/api/v1/series", params={"match[]": '{__name__=~"sinergia_.*"}'}, timeout=10
    ).json()["data"]
    proibidos = {"id_colaborador", "id_usuario", "thread_id", "trace_id", "id_mensagem", "cpf"}
    assert not proibidos & {k for s in series for k in s}


def _observacoes(env: dict, desde: str) -> list[dict]:
    """Observações recentes pela API v2 do Langfuse v4 (leitura em tempo real), com entrada, saída e metadados."""
    saida, cursor = [], None
    for _ in range(20):
        params = {"limit": 100, "fromStartTime": desde, "fields": "core,basic,io,metadata,model,usage"}
        if cursor:
            params["cursor"] = cursor
        r = httpx.get(
            f"{LANGFUSE}/api/public/v2/observations",
            params=params,
            timeout=15,
            auth=(env["LANGFUSE_PUBLIC_KEY"], env["LANGFUSE_SECRET_KEY"]),
        )
        r.raise_for_status()
        corpo = r.json()
        saida += corpo.get("data", [])
        cursor = (corpo.get("meta") or {}).get("cursor")
        if not cursor or not corpo.get("data"):
            break
    return saida


def test_langfuse_trace_distribuida_e_sem_dados_sensiveis(percurso, obs_ligada):
    if obs_ligada.get("OBS_LANGFUSE") != "1":
        pytest.skip("OBS_LANGFUSE desligado")
    try:
        httpx.get(f"{LANGFUSE}/api/public/health", timeout=3).raise_for_status()
    except httpx.HTTPError:
        pytest.skip("Langfuse fora do ar: rode `make obs-up`")
    desde = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(percurso["t0"] - 5))
    pares = {
        "A2": ("A0 → A2 · a2.responder", "A2 · POST /tarefas"),
        "A1": ("A0 → A1 · a1.conversar", "A1 · POST /tarefas"),
        "A3": ("A0 → A3 · a3.consultar_dados", "A3 · POST /tarefas"),
    }

    def _ancestral_com_nome(obs_o: dict, nome_esperado: str, por_id: dict[str, dict]) -> dict | None:
        atual = por_id.get(obs_o.get("parentObservationId") or "")
        vistos = set()
        while atual and atual["id"] not in vistos:
            vistos.add(atual["id"])
            if atual["name"] == nome_esperado and atual["traceId"] == obs_o["traceId"]:
                return atual
            atual = por_id.get(atual.get("parentObservationId") or "")
        return None

    def ligacoes():
        obs = _observacoes(obs_ligada, desde)
        por_id = {o["id"]: o for o in obs}
        achou = {}
        for agente, (chamada, recebida) in pares.items():
            for o in obs:
                if o["name"] != recebida:
                    continue
                pai = _ancestral_com_nome(o, chamada, por_id)
                if pai:
                    achou[agente] = (pai, o)
        return (obs, achou) if len(achou) == len(pares) else None

    resultado = esperar(
        ligacoes, segundos=240, passo=5
    )  # ingestão assíncrona do Langfuse (fila + ClickHouse)
    assert resultado, "o Langfuse não recebeu a tempo as traces distribuídas A0 → A1, A2 e A3"
    obs, achou = resultado
    # o span do agente (outro contêiner) é filho do span do A0 que fez a chamada, na mesma trace
    # e não aparece como uma trace à parte (raiz) na interface do Langfuse
    assert all(not recebida.get("isRootObservation") for _, recebida in achou.values())
    trace_a2 = achou["A2"][0]["traceId"]
    nomes_a2 = {o["name"] for o in obs if o["traceId"] == trace_a2}
    assert {"A0 · conversa", "A2 · executar TAREFA", "A2 · RAG busca híbrida"} <= nomes_a2, nomes_a2
    texto = json.dumps(obs, ensure_ascii=False)
    assert CPF_SINTETICO not in texto and CPF_SINTETICO.replace(".", "").replace("-", "") not in texto
    assert PERGUNTA_A2 not in texto and "dividir minhas férias" not in texto
    assert percurso["colaborador"]["login"] not in texto
