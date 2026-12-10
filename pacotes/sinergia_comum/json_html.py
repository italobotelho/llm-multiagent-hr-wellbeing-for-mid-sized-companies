"""JSON bonito e colorido em HTML (usado no console dos agentes e no monitor de tráfego do A0)."""

from __future__ import annotations

import html
import json
import re

_TOKEN = re.compile(
    r'("(?:\\.|[^"\\])*")(\s*:)?|\b(true|false)\b|\b(null)\b|(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)'
)


def json_colorido(dados) -> str:
    texto = dados if isinstance(dados, str) else json.dumps(dados, ensure_ascii=False, indent=2, default=str)

    def troca(m: re.Match) -> str:
        if m.group(1):
            classe = "chave" if m.group(2) else "texto"
            return f'<span class="{classe}">{html.escape(m.group(1))}</span>{m.group(2) or ""}'
        if m.group(3):
            return f'<span class="bool">{m.group(3)}</span>'
        if m.group(4):
            return '<span class="nulo">null</span>'
        return f'<span class="numero">{m.group(5)}</span>'

    partes, pos = [], 0
    for m in _TOKEN.finditer(texto):
        partes.append(html.escape(texto[pos : m.start()]))
        partes.append(troca(m))
        pos = m.end()
    partes.append(html.escape(texto[pos:]))
    return "".join(partes)
