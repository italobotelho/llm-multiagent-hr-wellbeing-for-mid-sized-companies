"""Proteção de dados em texto livre (LGPD).

Antes de qualquer chamada ao LLM ou gravação de mensagem, o A0 troca CPF, senha,
e-mail, telefone e códigos CID por marcadores neutros (preservando códigos
previdenciários B31/B91).
"""

from __future__ import annotations

import re

_CPF = re.compile(r"(?<!\d)(\d{3}[.\s]?\d{3}[.\s]?\d{3}[-.\s]?\d{2})(?!\d)")
_SENHA = re.compile(r"(?i)\b(senha|password|pwd)\b(\s*(?:é|e|:|=|eh)?\s*)(\S+)")
_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_TELEFONE = re.compile(r"(?<!\d)(?:\+?55\s*)?(?:\(?\d{2}\)?\s*9?\d{4}[-\s]?\d{4}|9?\d{4}[-\s]\d{4})(?!\d)")
_CID_ROTULO = re.compile(
    r"\bCID(?:-1[01])?\s*[:\-]?\s*([1-9A-Z][A-Z0-9]{2,3}(?:\.[A-Z0-9]{1,2})?)\b",
    re.IGNORECASE,
)
_CID10_ISOLADO = re.compile(
    r"(?<![A-Za-z0-9\-])(?!B31\b|B91\b)(?:[A-TV-Z]\d{2}\.\d{1,2}|[A-TV-Z]\d{3})(?![A-Za-z0-9])",
    re.IGNORECASE,
)
_CID10_TRES_CHARS = re.compile(r"(?<![A-Za-z0-9\-])[FGJKMNSZ]\d{2}(?![A-Za-z0-9.])")


def remover_dados_sensiveis(texto: str) -> str:
    if not texto:
        return texto
    texto = _SENHA.sub(lambda m: f"{m.group(1)}: [removida]", texto)
    texto = _CPF.sub("[CPF removido]", texto)
    texto = _EMAIL.sub("[e-mail removido]", texto)
    texto = _TELEFONE.sub("[telefone removido]", texto)
    texto = _CID_ROTULO.sub("[CID removido]", texto)
    texto = _CID10_ISOLADO.sub("[CID removido]", texto)
    return _CID10_TRES_CHARS.sub("[CID removido]", texto)
