"""Proteção de dados em texto livre (LGPD).

Antes de qualquer chamada ao LLM ou gravação de mensagem, o A0 troca CPF por
"[CPF removido]" e senha por "senha: [removida]" (seção 10.3).
"""

from __future__ import annotations

import re

_CPF = re.compile(r"(?<!\d)(\d{3}[.\s]?\d{3}[.\s]?\d{3}[-.\s]?\d{2})(?!\d)")
_SENHA = re.compile(r"(?i)\b(senha|password|pwd)\b(\s*(?:é|e|:|=|eh)?\s*)(\S+)")


def remover_dados_sensiveis(texto: str) -> str:
    if not texto:
        return texto
    texto = _SENHA.sub(lambda m: f"{m.group(1)}: [removida]", texto)
    return _CPF.sub("[CPF removido]", texto)
