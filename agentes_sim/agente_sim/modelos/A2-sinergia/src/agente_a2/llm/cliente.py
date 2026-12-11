"""Cliente de LLM.

``ClienteGroq`` usa LangChain (``langchain-groq``) com JSON mode. Qualquer
objeto com ``gerar(mensagens) -> str`` e ``nome`` serve — os testes usam
``LLMFalso`` e o grupo pode trocar o provedor sem mexer no agente.
"""

from __future__ import annotations

import logging
import re
import threading
import time
from collections.abc import Callable, Sequence
from typing import Protocol

log = logging.getLogger(__name__)

Mensagens = list[tuple[str, str]]  # [("system", ...), ("user", ...), ("assistant", ...)]
MODELOS_BACKUP_PADRAO: tuple[str, ...] = ("openai/gpt-oss-20b", "qwen/qwen3.8-27b")
_COOLDOWN_429_S = 45.0
_COOLDOWN_LOCK = threading.Lock()
_COOLDOWN_429: dict[str, float] = {}
_REGEX_THINK = re.compile(r"<think>.*?</think>", re.IGNORECASE | re.DOTALL)


def limpar_cooldowns() -> None:
    """Limpa a janela de cooldown 429 do cliente LLM do A2."""
    with _COOLDOWN_LOCK:
        _COOLDOWN_429.clear()


def _em_cooldown(modelo: str) -> bool:
    agora = time.monotonic()
    with _COOLDOWN_LOCK:
        expira = _COOLDOWN_429.get(modelo)
        if expira is None:
            return False
        if agora >= expira:
            _COOLDOWN_429.pop(modelo, None)
            return False
        return True


def _marcar_cooldown_429(modelo: str, segundos: float = _COOLDOWN_429_S) -> None:
    with _COOLDOWN_LOCK:
        _COOLDOWN_429[modelo] = time.monotonic() + max(1.0, segundos)


def _eh_erro_429(exc: Exception) -> bool:
    status_code = getattr(exc, "status_code", None)
    if status_code == 429:
        return True
    msg = f"{type(exc).__name__} {exc}".lower()
    return any(tok in msg for tok in ("429", "rate limit", "rate_limit", "too many requests", "tpm", "quota"))


def _limpar_think(texto: str) -> str:
    return _REGEX_THINK.sub("", texto or "").strip()


class ClienteLLM(Protocol):
    nome: str

    def gerar(self, mensagens: Mensagens) -> str: ...


class ClienteGroq:
    """Cliente Groq com cascata de fallback entre modelos, max_retries=0 e cooldown 429."""

    def __init__(
        self,
        api_key: str,
        modelo: str,
        temperatura: float = 0.1,
        timeout_s: float = 15,
        modelos_fallback: Sequence[str] | None = None,
    ):
        self._api_key = api_key
        self._temperatura = temperatura
        self._timeout_s = float(timeout_s)
        candidatos = [modelo, *(MODELOS_BACKUP_PADRAO if modelos_fallback is None else modelos_fallback)]
        vistos: list[str] = []
        for item in candidatos:
            m = item.strip()
            if m and m not in vistos:
                vistos.append(m)
        self._cascata = tuple(vistos)
        self.nome = f"groq/{self._cascata[0]}"

    def _criar_chat(self, modelo: str, timeout_s: float):
        from langchain_groq import ChatGroq  # import tardio

        return ChatGroq(
            api_key=self._api_key,
            model=modelo,
            temperature=self._temperatura,
            timeout=timeout_s,
            max_retries=0,
            model_kwargs={"response_format": {"type": "json_object"}},
        )

    def gerar_detalhado(self, mensagens: Mensagens) -> tuple[str, str, str | None]:
        elegiveis = [m for m in self._cascata if not _em_cooldown(m)]
        if not elegiveis:
            raise RuntimeError("todos os modelos da cascata do A2 estão em cooldown 429")

        papel = {"system": "system", "user": "human", "assistant": "ai"}
        mensagens_lc = [(papel[p], c) for p, c in mensagens]
        orcamentos = (12.0, 10.0, 8.0)
        falhas: list[str] = []
        ultimo_erro: Exception | None = None

        for idx, modelo in enumerate(elegiveis):
            timeout_etapa = min(self._timeout_s, orcamentos[min(idx, len(orcamentos) - 1)])
            try:
                chat = self._criar_chat(modelo, timeout_etapa)
                resposta = chat.invoke(mensagens_lc)
                texto = _limpar_think(str(resposta.content))
                motivo_fb = "; ".join(falhas) if falhas else None
                if motivo_fb:
                    log.warning("Fallback LLM no A2: %s assumiu após (%s)", modelo, motivo_fb)
                return texto, f"groq/{modelo}", motivo_fb
            except Exception as exc:
                ultimo_erro = exc
                if _eh_erro_429(exc):
                    _marcar_cooldown_429(modelo)
                falhas.append(f"{modelo}:{type(exc).__name__}")
                log.warning("Falha no A2 LLM (%s): %s", modelo, type(exc).__name__)
                continue

        assert ultimo_erro is not None
        raise ultimo_erro

    def gerar(self, mensagens: Mensagens) -> str:
        texto, _, _ = self.gerar_detalhado(mensagens)
        return texto


class LLMFalso:
    """LLM de teste: devolve respostas programadas (str ou função das mensagens)."""

    def __init__(self, respostas: list[str | Callable[[Mensagens], str]] | None = None):
        self.nome = "falso/teste"
        self.respostas = list(respostas or [])
        self.chamadas: list[Mensagens] = []

    def gerar(self, mensagens: Mensagens) -> str:
        self.chamadas.append(mensagens)
        if not self.respostas:
            raise RuntimeError("LLMFalso sem respostas programadas")
        r = self.respostas.pop(0) if len(self.respostas) > 1 else self.respostas[0]
        return r(mensagens) if callable(r) else r
