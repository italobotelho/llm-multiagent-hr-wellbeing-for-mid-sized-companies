"""Métricas Prometheus do SinergIA 2 (requisições HTTP, chamadas entre agentes, operações, dependências).

As métricas ficam num servidor HTTP interno próprio (OBS_PORTA_METRICAS, padrão 9464), separado da porta da
aplicação: assim /metrics nunca é publicado junto com a porta 8000 do A0 ou 8103 do A3.
Labels sempre de baixa cardinalidade: serviço, método, rota-modelo (ex.: /agentes/{agente}/sinal), código HTTP,
agente, ação do catálogo, resultado. Nunca ids de pessoa, mensagem, caso ou trace.

Quem chama: __init__.py (servidor e middleware), A0 (agentes/cliente via registrar_tarefa_agente).
Não lê nem grava tabelas.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as TempoEsgotado

from prometheus_client import Counter, Gauge, Histogram, start_http_server
from prometheus_client.core import REGISTRY, GaugeMetricFamily

log = logging.getLogger("sinergia.obs.metricas")

_BALDES = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 20, 30, 60, 120)

HTTP_REQUISICOES = Counter(
    "sinergia_http_requisicoes_total",
    "Requisições HTTP recebidas pelo serviço.",
    ["servico", "metodo", "rota", "status"],
)
HTTP_DURACAO = Histogram(
    "sinergia_http_duracao_segundos",
    "Duração das requisições HTTP recebidas (segundos).",
    ["servico", "metodo", "rota"],
    buckets=_BALDES,
)
HTTP_EM_ANDAMENTO = Gauge(
    "sinergia_http_em_andamento", "Requisições HTTP em processamento agora.", ["servico"]
)

AGENTE_TAREFAS = Counter(
    "sinergia_agente_tarefas_total",
    "TAREFAS despachadas pelo A0 aos agentes, por resultado (ok, erro_agente, aguardando, falha).",
    ["agente", "acao", "resultado"],
)
AGENTE_DURACAO = Histogram(
    "sinergia_agente_tarefa_duracao_segundos",
    "Tempo de resposta do agente a um POST /tarefas (segundos).",
    ["agente", "acao"],
    buckets=_BALDES,
)
AGENTE_FALHAS = Counter(
    "sinergia_agente_falhas_comunicacao_total",
    "Falhas de comunicação A0 → agente (nao_cadastrado, nao_aprovado, rede, http, resultado_invalido).",
    ["agente", "motivo"],
)
AGENTE_EM_ANDAMENTO = Gauge(
    "sinergia_agente_tarefas_em_andamento", "TAREFAS aguardando a resposta HTTP do agente agora.", ["agente"]
)

OPERACAO_DURACAO = Histogram(
    "sinergia_operacao_duracao_segundos",
    "Duração de operações relevantes (grafo da conversa, OCR, RAG, embeddings...), por resultado.",
    ["servico", "operacao", "resultado"],
    buckets=_BALDES,
)

_servidor_iniciado = False


def iniciar_servidor(porta: int) -> bool:
    global _servidor_iniciado
    if _servidor_iniciado:
        return True
    try:
        start_http_server(porta, addr="0.0.0.0")
    except OSError as exc:
        log.warning("métricas: não foi possível abrir a porta %s (%s); seguindo sem /metrics", porta, exc)
        return False
    _servidor_iniciado = True
    log.info("métricas Prometheus em :%s/metrics (só rede interna)", porta)
    return True


class _Verificacoes:
    """Coletor: na hora da coleta, testa as dependências registradas (ex.: banco do A0) com tempo-limite."""

    def __init__(self) -> None:
        self.itens: dict[str, tuple[str, Callable[[], object]]] = {}
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="obs-verif")

    def collect(self):
        g = GaugeMetricFamily(
            "sinergia_dependencia_disponivel",
            "1 se a dependência respondeu na última coleta, 0 se não.",
            labels=["servico", "dependencia"],
        )
        for nome, (servico, fn) in list(self.itens.items()):
            ok = 0
            try:
                self._executor.submit(fn).result(timeout=2)
                ok = 1
            except (TempoEsgotado, Exception):  # noqa: BLE001 — qualquer falha conta como indisponível
                ok = 0
            g.add_metric([servico, nome], ok)
        yield g


_verificacoes: _Verificacoes | None = None


def registrar_verificacao(servico: str, nome: str, fn: Callable[[], object]) -> None:
    global _verificacoes
    if _verificacoes is None:
        _verificacoes = _Verificacoes()
        REGISTRY.register(_verificacoes)
    _verificacoes.itens[nome] = (servico, fn)


def iniciar_agente(agente: str) -> None:
    """Cria as séries do agente com zero (o painel mostra 0 em vez de "sem dados")."""
    AGENTE_EM_ANDAMENTO.labels(agente).set(0)


class MiddlewareMetricas:
    """Middleware ASGI puro (não usa BaseHTTPMiddleware): conta e mede cada requisição HTTP."""

    def __init__(self, app, servico: str, ignorar: tuple[str, ...] = ()) -> None:
        self.app = app
        self.servico = servico
        self.ignorar = ignorar

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http" or scope.get("path", "").startswith(self.ignorar):
            await self.app(scope, receive, send)
            return
        estado = {"status": 500}

        async def enviar(msg):
            if msg.get("type") == "http.response.start":
                estado["status"] = msg.get("status", 500)
            await send(msg)

        andamento = HTTP_EM_ANDAMENTO.labels(self.servico)
        andamento.inc()
        inicio = time.perf_counter()
        try:
            await self.app(scope, receive, enviar)
        finally:
            andamento.dec()
            rota = getattr(scope.get("route"), "path", None) or "nao_mapeada"
            metodo = scope.get("method", "GET")
            HTTP_DURACAO.labels(self.servico, metodo, rota).observe(time.perf_counter() - inicio)
            HTTP_REQUISICOES.labels(self.servico, metodo, rota, str(estado["status"])).inc()
