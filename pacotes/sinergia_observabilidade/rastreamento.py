"""Rastreamento distribuído: Langfuse (SDK OpenTelemetry) + propagação W3C Trace Context (traceparent).

- Um cliente Langfuse por processo, com a máscara de privacidade (privacidade.py) e a limpeza das mensagens
  de erro na exportação. Os spans vão por OTLP/HTTP direto ao Langfuse (sem Collector).
- Toda execução LangChain/LangGraph do processo ganha o CallbackHandler do Langfuse por um "configure hook"
  do langchain-core: nós do grafo, arestas condicionais e chamadas ao LLM (modelo, tokens, latência) aparecem
  sem mudar o código dos agentes nem os callbacks já existentes.
- `cabecalhos()` injeta o traceparent do span atual; o middleware do lado do agente extrai e continua a trace.

Quem chama: __init__.py. Não lê nem grava tabelas. Falhas aqui nunca sobem para o fluxo de negócio.
"""

from __future__ import annotations

import logging
import os
import re
from contextvars import ContextVar

from . import privacidade

log = logging.getLogger("sinergia.obs.rastreamento")

cliente = None  # langfuse.Langfuse quando ativo
_hook_registrado = False
_var_handler: ContextVar = ContextVar("sinergia_obs_langfuse_handler", default=None)
VAR_HOOK = "SINERGIA_OBS_LANGCHAIN"


def iniciar(servico: str) -> bool:
    """Liga o Langfuse se OBS_LANGFUSE=1 e houver chaves. Devolve True se ficou ativo."""
    global cliente
    if cliente is not None:
        return True
    if os.environ.get("OBS_LANGFUSE", "0") != "1":
        return False
    if not (os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY")):
        log.warning("OBS_LANGFUSE=1, mas faltam LANGFUSE_PUBLIC_KEY/LANGFUSE_SECRET_KEY: traces desligadas")
        return False
    try:
        from langfuse import Langfuse
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.sampling import ParentBased, TraceIdRatioBased

        # TracerProvider PRÓPRIO e não global: assim nenhuma outra biblioteca passa a gerar spans sozinha
        # (o FastAPI >= 0.16x liga a telemetria nativa quando encontra um provider global configurado).
        # ParentBased: o agente segue a decisão de amostragem que veio do A0 no traceparent.
        taxa = float(os.environ.get("LANGFUSE_SAMPLE_RATE", "1.0"))
        provider = TracerProvider(
            resource=Resource.create({"service.name": f"sinergia2-{servico}"}),
            sampler=ParentBased(TraceIdRatioBased(taxa)),
        )
        cliente = Langfuse(
            tracer_provider=provider,
            mask=privacidade.mascarar,
            mask_otel_spans=privacidade.mascarar_spans,
            environment=os.environ.get("LANGFUSE_TRACING_ENVIRONMENT") or "desenvolvimento",
            timeout=int(os.environ.get("OBS_LANGFUSE_TIMEOUT_S", "3")),
        )
    except Exception as exc:  # noqa: BLE001 — sem Langfuse o serviço segue normal
        log.warning("Langfuse não iniciou (%s); seguindo sem traces", exc.__class__.__name__)
        cliente = None
        return False
    # O exportador do OpenTelemetry registra cada falha de envio; com o Langfuse fora do ar isso vira ruído.
    logging.getLogger("opentelemetry.exporter.otlp.proto.http.trace_exporter").setLevel(logging.ERROR)
    logging.getLogger("opentelemetry.sdk.trace.export").setLevel(logging.ERROR)
    _registrar_hook_langchain()
    log.info("traces Langfuse ativas para %s em %s", servico, os.environ.get("LANGFUSE_BASE_URL", "(padrão)"))
    return True


def _registrar_hook_langchain() -> None:
    global _hook_registrado
    if _hook_registrado:
        return
    try:
        from langchain_core.tracers.context import register_configure_hook
        from langfuse.langchain import CallbackHandler
    except ImportError:
        return  # serviço sem LangChain (ex.: A3 simulado)
    os.environ[VAR_HOOK] = "1"
    register_configure_hook(_var_handler, True, CallbackHandler, VAR_HOOK)
    _hook_registrado = True


# Única entrada de W3C baggage que atravessa os serviços: o id da trace com que o Langfuse avisa ao serviço
# seguinte que a raiz já existe (sem ela, o span do agente apareceria como uma trace à parte na interface).
CHAVE_BAGGAGE = "langfuse_trace_id"
_ID_TRACE = re.compile(r"[0-9a-f]{32}")


def _so_id_da_trace(baggage: str | None) -> str | None:
    for item in (baggage or "").split(","):
        chave, _, valor = item.strip().partition("=")
        identificador = valor.split(";")[0].strip()
        if chave.strip() == CHAVE_BAGGAGE and _ID_TRACE.fullmatch(identificador):
            return f"{CHAVE_BAGGAGE}={identificador}"
    return None


def cabecalhos() -> dict[str, str]:
    """traceparent/tracestate do span atual + baggage só com langfuse_trace_id (vazio se as traces estiverem desligadas)."""
    if cliente is None:
        return {}
    try:
        from opentelemetry.propagate import inject

        carregador: dict[str, str] = {}
        inject(carregador)
        saida = {k: v for k, v in carregador.items() if k in ("traceparent", "tracestate")}
        baggage = _so_id_da_trace(carregador.get("baggage"))
        if baggage and saida:
            saida["baggage"] = baggage
        return saida
    except Exception:  # noqa: BLE001
        return {}


def contexto_de(cabecalhos_http: dict[str, str]):
    """Contexto OpenTelemetry extraído dos cabeçalhos recebidos (W3C traceparent; do baggage, só langfuse_trace_id)."""
    from opentelemetry.propagate import extract

    carregador = {k: v for k, v in cabecalhos_http.items() if k in ("traceparent", "tracestate")}
    baggage = _so_id_da_trace(cabecalhos_http.get("baggage"))
    if baggage:
        carregador["baggage"] = baggage
    return extract(carregador)


def span_ativo() -> bool:
    if cliente is None:
        return False
    from opentelemetry.trace import get_current_span

    return get_current_span().is_recording()


def encerrar() -> None:
    if cliente is not None:
        try:
            cliente.flush()
        except Exception:  # noqa: BLE001
            pass
