"""Textos editados pelo RH (configuracao.modelo_mensagem) com variáveis {nome}, {numero}, {prazo}..."""

from __future__ import annotations

from collections import defaultdict

from . import bd


def texto(codigo: str, **variaveis) -> tuple[str, str]:
    m = bd.linha("SELECT titulo, texto FROM configuracao.modelo_mensagem WHERE codigo = :c AND ativo", c=codigo)
    if not m:
        return codigo.replace("_", " ").capitalize(), ""
    vars_ = defaultdict(str, {k: ("" if v is None else v) for k, v in variaveis.items()})
    return m["titulo"].format_map(vars_), m["texto"].format_map(vars_)
