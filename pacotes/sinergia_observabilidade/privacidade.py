"""Privacidade da telemetria: decide o que pode sair do processo para o Langfuse.

Regra de lista de permissões (nunca de bloqueio): só passam valores técnicos de chaves conhecidas
(rota, ação, status, nó do grafo, modelo, contagens). Todo texto livre vira "[omitido: N car.]",
números de chaves não permitidas (ids de colaborador, de caso...) viram "[omitido]".
A estrutura (nomes das chaves) continua visível para o diagnóstico.

Quem chama: rastreamento.py (máscara do cliente Langfuse e ajuste dos atributos na exportação).
Não lê nem grava tabelas.
"""

from __future__ import annotations

import dataclasses
import hashlib
import hmac
import json
import os
import re
from typing import Any

# Chaves cujos valores são técnicos (rótulos, contagens, decisões) e podem ser exportados.
CHAVES_PERMITIDAS = frozenset(
    {
        # serviço e HTTP
        "servico",
        "agente",
        "agentes",
        "metodo",
        "rota_http",
        "status_http",
        "destino",
        "origem",
        # roteamento e grafo do A0
        "tipo_rota",
        "como",
        "intencao",
        "acao",
        "status",
        "modo",
        "manual",
        "estado",
        "estado_aceito",
        "estado_proposto",
        "seguintes",
        "resultado",
        "codigo",
        "reprocessavel",
        "duracao_ms",
        "latencia_ms",
        "botao",
        "tem_anexo",
        "caracteres",
        "id_assunto",
        "confianca",
        "decisao",
        "prioridade",
        "interrompido",
        "status_agente",
        "motivo_falha",
        "tentativas",
        # LangGraph / LangChain (metadados técnicos)
        "langgraph_node",
        "langgraph_step",
        "langgraph_triggers",
        "langgraph_path",
        "ls_provider",
        "ls_model_name",
        "ls_model_type",
        "ls_temperature",
        "ls_max_tokens",
        "role",
        "type",
        "model",
        "model_name",
        "modelo",
        "finish_reason",
        "token_usage",
        "usage_metadata",
        "input_tokens",
        "output_tokens",
        "total_tokens",
        "prompt_tokens",
        "completion_tokens",
        # A1 (OCR e extração) e A2 (RAG e embeddings)
        "mime",
        "legibilidade",
        "confianca_media",
        "usou_llm",
        "paginas",
        "trechos",
        "consultas",
        "bases",
        "documentos",
        "sem_resultados",
        "estrategia",
        "pontuacoes",
        "simulado",
        "sistema",
        "versao",
        "base_principal",
        "base_intencao",
        "melhor_pontuacao",
        "dimensao",
        "quantidade",
    }
)

# Strings que passam também fora de chave permitida (nomes de nós do grafo, por exemplo).
_VALORES_PERMITIDOS: set[str] = {"__start__", "__end__"}

# Valor técnico: sem espaços, sem "@", curto. Sequências longas de dígitos (CPF, telefone) nunca passam.
_SEGURO = re.compile(r"^[A-Za-z0-9_.:/\-]{0,80}$")
_SO_DIGITOS = re.compile(r"^[\d.\-/]{6,}$")
# Nomes fixos preservados para orientar a leitura. Os valores seguem mascarados.
_CHAVES_ESTRUTURA = frozenset({"texto", "nome", "content", "id_colaborador", "rota", "motivo"})
_PROFUNDIDADE = 8
_ITENS = 20


def permitir_valores(*valores: str) -> None:
    """Registra strings técnicas que podem sair mesmo soltas (ex.: nomes dos nós do grafo)."""
    _VALORES_PERMITIDOS.update(v for v in valores if isinstance(v, str))


def _texto_omitido(s: str) -> str:
    return f"[omitido: {len(s)} car.]"


def _valor_permitido(v: Any) -> Any:
    if v is None or isinstance(v, bool | int | float):
        return v
    if isinstance(v, str):
        if _SEGURO.match(v) and not _SO_DIGITOS.match(v):
            return v
        return _texto_omitido(v)
    return None  # sinaliza "não escalar"


def _normalizar(obj: Any) -> Any:
    """Converte objetos (Pydantic, dataclass, mensagens LangChain) em dict/list simples."""
    if hasattr(obj, "model_dump") and callable(obj.model_dump):
        try:
            return obj.model_dump()
        except Exception:  # noqa: BLE001
            return f"[{type(obj).__name__}]"
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        try:
            return dataclasses.asdict(obj)
        except Exception:  # noqa: BLE001
            return f"[{type(obj).__name__}]"
    return obj


def _mascarar(obj: Any, permitido: bool, nivel: int) -> Any:
    if nivel > _PROFUNDIDADE:
        return "[...]"
    obj = _normalizar(obj)
    if isinstance(obj, dict):
        saida = {}
        for i, (k, v) in enumerate(obj.items()):
            if i >= 40:
                saida["[...]"] = f"mais {len(obj) - 40} chave(s)"
                break
            chave = str(k)
            if chave in CHAVES_PERMITIDAS or chave in _CHAVES_ESTRUTURA:
                saida[chave] = _mascarar(v, chave in CHAVES_PERMITIDAS, nivel + 1)
            else:
                saida[f"[campo {i + 1}]"] = "[omitido]"
        return saida
    if isinstance(obj, list | tuple | set | frozenset):
        itens = list(obj)
        saida = [_mascarar(v, permitido, nivel + 1) for v in itens[:_ITENS]]
        if len(itens) > _ITENS:
            saida.append(f"[mais {len(itens) - _ITENS} item(ns)]")
        return saida
    if isinstance(obj, str) and obj in _VALORES_PERMITIDOS:
        return obj
    if permitido:
        v = _valor_permitido(obj)
        return v if v is not None or obj is None else f"[{type(obj).__name__}]"
    if obj is None or isinstance(obj, bool):
        return obj
    if isinstance(obj, str):
        return _texto_omitido(obj)
    if isinstance(obj, int | float):
        return "[omitido]"
    return f"[{type(obj).__name__}]"


def mascarar(*, data: Any, **_kwargs: Any) -> Any:
    """Máscara do cliente Langfuse (aplicada a input, output e metadata de toda observação)."""
    return _mascarar(data, False, 0)


# --------------------------------------------------------------------------- mensagens de erro
_CPF = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_NUMERO = re.compile(r"\d{6,}")
_ENTRADA_PYDANTIC = re.compile(r"input_value=.*?(?=, input_type=|\]|$)", re.S)
_ENTRE_ASPAS = re.compile(r"(['\"])(?:(?!\1).){1,500}\1", re.S)


def limpar_mensagem(texto: str | None, limite: int = 200) -> str | None:
    """Mensagem de erro sem dados: tira CPF, e-mail, números longos, trechos entre aspas e entrada do Pydantic."""
    if not texto:
        return texto
    t = _ENTRADA_PYDANTIC.sub("input_value=[omitido]", str(texto))
    t = _ENTRE_ASPAS.sub("'[texto]'", t)
    t = _EMAIL.sub("[email]", t)
    t = _CPF.sub("[cpf]", t)
    t = _NUMERO.sub("[número]", t)
    t = " ".join(t.split())
    return t[:limite] + ("…" if len(t) > limite else "")


_CLASSE_ERRO = re.compile(r"^([A-Za-z][A-Za-z0-9]{0,60}(?:Error|Exception|Timeout))(?=[:( ]|$)")
_CODIGO_HTTP = re.compile(r"^HTTP [45]\d{2}$")


def categoria_erro(texto: str) -> str:
    """Exporta somente a classe técnica ou um código HTTP reconhecido."""
    if _CODIGO_HTTP.fullmatch(texto):
        return texto
    classe = _CLASSE_ERRO.match(texto)
    return classe[1] if classe else "Falha de execução"


_ATRIBUTO_STATUS = "langfuse.observation.status_message"


def mascarar_spans(*, params: Any) -> Any:
    """Última barreira na exportação: limpa a mensagem de erro de todo span (inclusive dos callbacks do LangChain)."""
    from langfuse.types import MaskOtelSpansResult, OtelSpanPatch

    patches = {}
    for ident, span in params.spans.items():
        valor = span.attributes.get(_ATRIBUTO_STATUS)
        remover = tuple(
            k for k in span.attributes if k.startswith(("exception.", "db.statement", "db.query.text"))
        )
        alterar = {_ATRIBUTO_STATUS: categoria_erro(valor)} if isinstance(valor, str) and valor else {}
        if remover or alterar:
            patches[ident] = OtelSpanPatch(set_attributes=alterar, delete_attributes=remover)
    return MaskOtelSpansResult(span_patches=patches)


def pseudonimo(valor: str | None, prefixo: str = "conversa") -> str | None:
    """Identificador estável e não reversível (agrupa as mensagens de uma conversa sem expor o id do usuário)."""
    if not valor:
        return None
    sal = os.environ.get("OBS_SAL_PSEUDONIMO")
    if not sal:
        return None
    digest = hmac.new(sal.encode(), f"{prefixo}:{valor}".encode(), hashlib.sha256).hexdigest()
    return f"{prefixo}-{digest[:24]}"


def resumo_seguro(dados: dict) -> str:
    """Representação JSON já mascarada (para logs de diagnóstico)."""
    return json.dumps(mascarar(data=dados), ensure_ascii=False, default=str)
