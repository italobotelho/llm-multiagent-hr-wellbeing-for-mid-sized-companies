"""Camada opcional de observabilidade do SinergIA 2: métricas Prometheus + traces Langfuse (OpenTelemetry).

Transversal e à prova de falhas: com as variáveis desligadas (padrão) toda função aqui vira no-op; se o
Langfuse, o Prometheus ou as bibliotecas faltarem, o serviço sobe e atende do mesmo jeito.

Variáveis (arquivo observabilidade/.env.instrumentacao, lido pelos serviços quando existe):
- OBS_METRICAS=1          → servidor interno de métricas em OBS_PORTA_METRICAS (padrão 9464).
- OBS_LANGFUSE=1          → traces no Langfuse (precisa de LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_BASE_URL).
- LANGFUSE_SAMPLE_RATE    → fração das traces enviadas (padrão 1.0).
- OBS_SAL_PSEUDONIMO      → sal do pseudônimo da conversa (session_id no Langfuse).

Quem chama: A0 (principal, agentes/cliente, grafo/conversa, fundo, chat_rh, llm) e o lançador `servir`
(A1, A2 e A3, sem mudar o código deles). Não lê nem grava tabelas.
"""

from __future__ import annotations

import functools
import logging
import os
import time
from collections.abc import Callable
from contextlib import contextmanager
from typing import Any

from . import privacidade, rastreamento
from .privacidade import limpar_mensagem, permitir_valores, pseudonimo

__all__ = [
    "configurar",
    "instrumentar_app",
    "operacao",
    "rastreado",
    "cabecalhos_rastreamento",
    "com_contexto",
    "tarefa_em_andamento",
    "registrar_tarefa_agente",
    "registrar_verificacao",
    "encerrar",
    "pseudonimo",
    "permitir_valores",
    "limpar_mensagem",
    "langfuse_ativo",
    "metricas_ativas",
]

log = logging.getLogger("sinergia.obs")
_servico = os.environ.get("OBS_SERVICO", "sinergia")
_simulado = False
_metricas = False
_SEM_VALOR = object()


def langfuse_ativo() -> bool:
    return rastreamento.cliente is not None


def metricas_ativas() -> bool:
    return _metricas


def configurar(servico: str | None = None, *, simulado: bool = False) -> None:
    """Liga o que estiver habilitado no ambiente. Idempotente; nunca levanta exceção."""
    global _servico, _metricas, _simulado
    _servico = servico or os.environ.get("OBS_SERVICO") or _servico
    _simulado = simulado
    if os.environ.get("OBS_METRICAS", "0") == "1" and not _metricas:
        try:
            from . import metricas

            _metricas = metricas.iniciar_servidor(int(os.environ.get("OBS_PORTA_METRICAS", "9464")))
        except Exception as exc:  # noqa: BLE001 — sem prometheus_client o serviço segue
            log.warning("métricas desligadas (%s)", exc.__class__.__name__)
            _metricas = False
    try:
        rastreamento.iniciar(_servico)
    except Exception as exc:  # noqa: BLE001
        log.warning("traces desligadas (%s)", exc.__class__.__name__)


def instrumentar_app(app, rastrear: tuple[str, ...] = ("/tarefas",)):
    """Acrescenta ao app FastAPI/Starlette: métricas HTTP e, nas rotas `rastrear`, um span que continua a trace
    recebida no traceparent. Não muda rotas, respostas nem a ordem dos middlewares existentes."""
    if not (_metricas or langfuse_ativo()):
        return app
    try:
        if langfuse_ativo() and rastrear:
            app.add_middleware(MiddlewareRastreamento, rastrear=rastrear)
        if _metricas:
            from .metricas import MiddlewareMetricas

            app.add_middleware(MiddlewareMetricas, servico=_servico)
    except Exception as exc:  # noqa: BLE001
        log.warning("não foi possível instrumentar o app (%s)", exc.__class__.__name__)
    return app


class Operacao:
    """O que o bloco instrumentado informa ao sair: saída resumida, resultado (label da métrica) e erro."""

    def __init__(self) -> None:
        self.saida: Any = None
        self.metadados: dict = {}
        self.resultado: str | None = None
        self.erro: str | None = None

    def registrar(
        self, saida: Any = None, *, resultado: str | None = None, erro: str | None = None, **metadados
    ) -> None:
        if saida is not None:
            self.saida = saida
        if resultado:
            self.resultado = resultado
        if erro:
            self.erro = erro
        self.metadados.update(metadados)


@contextmanager
def operacao(
    nome: str,
    *,
    tipo: str = "span",
    entrada: Any = None,
    metadados: dict | None = None,
    metrica: Any = _SEM_VALOR,
    sessao: str | None = None,
    nome_trace: str | None = None,
):
    """Span no Langfuse (se ativo) + histograma sinergia_operacao_duracao_segundos (se `metrica` não for None).

    A exceção do bloco é registrada (mensagem limpa) e relançada sem alteração. O nome da métrica precisa ser fixo
    (baixa cardinalidade); por padrão é o próprio `nome`.
    """
    op = Operacao()
    pilha: list = []
    span = None
    if rastreamento.cliente is not None:
        try:
            cm = rastreamento.cliente.start_as_current_observation(
                name=nome, as_type=tipo, input=entrada, metadata={"servico": _servico, **(metadados or {})}
            )
            span = cm.__enter__()
            pilha.append(cm)
            from langfuse import propagate_attributes

            prop = propagate_attributes(
                session_id=sessao,
                trace_name=nome_trace,
                metadata={
                    "sistema": "Sinergia",
                    "agente": _servico.upper(),
                    "implantacao": "simulado" if _simulado else "integracao",
                },
            )
            prop.__enter__()
            pilha.append(prop)
        except Exception as exc:  # noqa: BLE001
            log.debug("span %s não iniciou: %s", nome, type(exc).__name__)
    inicio = time.perf_counter()
    falha: BaseException | None = None
    try:
        yield op
    except BaseException as exc:  # noqa: BLE001 — preserva cancelamento e encerra o contexto
        falha = exc
        op.erro = op.erro or exc.__class__.__name__
    duracao = time.perf_counter() - inicio
    resultado = op.resultado or ("excecao" if falha else ("erro" if op.erro else "ok"))
    if _metricas and metrica is not None:
        try:
            from .metricas import OPERACAO_DURACAO

            OPERACAO_DURACAO.labels(_servico, nome if metrica is _SEM_VALOR else metrica, resultado).observe(
                duracao
            )
        except Exception:  # noqa: BLE001
            pass
    if span is not None:
        try:
            atualizar: dict = {"metadata": {"resultado": resultado, **op.metadados}}
            if op.saida is not None:
                atualizar["output"] = op.saida
            if op.erro:
                atualizar.update(level="ERROR", status_message=privacidade.categoria_erro(op.erro))
            span.update(**atualizar)
        except Exception:  # noqa: BLE001
            pass
    for cm in reversed(pilha):
        try:
            cm.__exit__(None, None, None)
        except Exception:  # noqa: BLE001
            pass
    if falha is not None:
        raise falha


def rastreado(
    nome: str,
    *,
    tipo: str = "span",
    metrica: Any = _SEM_VALOR,
    nome_trace: str | None = None,
    somente_em_trace: bool = False,
):
    """Decorador: executa a função dentro de `operacao(nome)` (sem registrar argumentos nem retorno)."""

    def decorador(fn):
        @functools.wraps(fn)
        def envolvida(*args, **kwargs):
            if somente_em_trace and not rastreamento.span_ativo():
                return fn(*args, **kwargs)
            with operacao(nome, tipo=tipo, metrica=metrica, nome_trace=nome_trace):
                return fn(*args, **kwargs)

        return envolvida

    return decorador


def cabecalhos_rastreamento() -> dict[str, str]:
    """Cabeçalhos W3C (traceparent) para mandar junto numa chamada HTTP a outro serviço."""
    return rastreamento.cabecalhos()


@contextmanager
def continuar_trace(cabecalhos: dict[str, str]):
    """Restaura o contexto de um despacho anterior durante o envio de resultado."""
    if not cabecalhos or not langfuse_ativo():
        yield
        return
    try:
        from opentelemetry import context as otel_contexto

        token = otel_contexto.attach(rastreamento.contexto_de(cabecalhos))
    except Exception:  # noqa: BLE001
        yield
        return
    try:
        yield
    finally:
        otel_contexto.detach(token)


def com_contexto(fn: Callable) -> Callable:
    """Leva o contexto da trace atual para uma função que vai rodar em outra thread (ex.: fundo.enviar)."""
    if rastreamento.cliente is None:
        return fn
    try:
        from opentelemetry import context as otel_contexto

        capturado = otel_contexto.get_current()
    except Exception:  # noqa: BLE001
        return fn

    @functools.wraps(fn)
    def envolvida(*args, **kwargs):
        token = otel_contexto.attach(capturado)
        try:
            return fn(*args, **kwargs)
        finally:
            otel_contexto.detach(token)

    return envolvida


def registrar_tarefa_agente(
    agente: str, acao: str, resultado: str, duracao_s: float | None, motivo_falha: str | None = None
) -> None:
    """Métricas de uma TAREFA despachada pelo A0 (resultado: ok, erro_agente, aguardando, falha)."""
    if not _metricas:
        return
    try:
        from . import metricas as m

        m.AGENTE_TAREFAS.labels(agente, acao, resultado).inc()
        if duracao_s is not None:
            m.AGENTE_DURACAO.labels(agente, acao).observe(duracao_s)
        if motivo_falha:
            m.AGENTE_FALHAS.labels(agente, motivo_falha).inc()
    except Exception:  # noqa: BLE001
        pass


@contextmanager
def tarefa_em_andamento(agente: str):
    """Gauge de TAREFAS aguardando resposta HTTP do agente."""
    gauge = None
    if _metricas:
        try:
            from .metricas import AGENTE_EM_ANDAMENTO

            gauge = AGENTE_EM_ANDAMENTO.labels(agente)
            gauge.inc()
        except Exception:  # noqa: BLE001
            gauge = None
    try:
        yield
    finally:
        if gauge is not None:
            gauge.dec()


def registrar_verificacao(nome: str, fn: Callable[[], object]) -> None:
    """Dependência verificada a cada coleta do Prometheus (sinergia_dependencia_disponivel)."""
    if not _metricas:
        return
    try:
        from .metricas import registrar_verificacao as registrar

        registrar(_servico, nome, fn)
    except Exception:  # noqa: BLE001
        pass


def encerrar() -> None:
    rastreamento.encerrar()


class MiddlewareRastreamento:
    """Middleware ASGI: nas rotas escolhidas, continua a trace do traceparent recebido (ou abre uma nova).

    O span registra só método, rota e código HTTP — nunca o corpo da requisição ou da resposta.
    """

    def __init__(self, app, rastrear: tuple[str, ...]) -> None:
        self.app = app
        self.rastrear = set(rastrear)

    async def __call__(self, scope, receive, send):
        if (
            scope.get("type") != "http"
            or scope.get("path") not in self.rastrear
            or rastreamento.cliente is None
        ):
            await self.app(scope, receive, send)
            return
        estado = {"status": 500}

        async def enviar(msg):
            if msg.get("type") == "http.response.start":
                estado["status"] = msg.get("status", 500)
            await send(msg)

        token = None
        try:
            from opentelemetry import context as otel_contexto

            recebidos = {
                k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers") or []
            }
            token = otel_contexto.attach(rastreamento.contexto_de(recebidos))
        except Exception:  # noqa: BLE001
            token = None
        metodo, caminho = scope.get("method", "POST"), scope.get("path", "")
        try:
            with operacao(
                f"{_servico.upper()} · {metodo} {caminho}",
                entrada={"metodo": metodo, "rota_http": caminho},
                metrica=None,
            ) as op:
                await self.app(scope, receive, enviar)
                op.registrar(
                    {"status_http": estado["status"]},
                    erro=f"HTTP {estado['status']}" if estado["status"] >= 500 else None,
                )
        finally:
            if token is not None:
                from opentelemetry import context as otel_contexto

                otel_contexto.detach(token)


# reexporta para quem só quer o pseudônimo/máscara
mascarar = privacidade.mascarar
