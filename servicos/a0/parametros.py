"""Parâmetros do sistema (cadastro.parametro_sistema), com cache curto.

Quem chama: autenticação (bloqueio de login), entrega (tentativas), formulário (tamanho do arquivo)...
O admin edita no painel; `limpar_cache()` é chamado ao salvar.
"""

from __future__ import annotations

import time

from . import bd

_cache: dict[str, tuple[float, dict]] = {}
_TTL = 30.0


def _todos() -> dict:
    agora = time.monotonic()
    if "p" not in _cache or agora - _cache["p"][0] > _TTL:
        _cache["p"] = (agora, {r["chave"]: r for r in bd.linhas("SELECT * FROM cadastro.parametro_sistema")})
    return _cache["p"][1]


def obter(chave: str, padrao=None):
    p = _todos().get(chave)
    if not p:
        return padrao
    v, tipo = p["valor"], p["tipo"]
    if tipo == "INTEIRO":
        return int(v)
    if tipo == "DECIMAL":
        return float(v)
    if tipo == "BOOLEANO":
        return v.strip().lower() in ("true", "1", "sim", "verdadeiro")
    return v


def todos() -> list[dict]:
    return sorted(_todos().values(), key=lambda p: (p["grupo"], p["chave"]))


def limpar_cache() -> None:
    _cache.clear()
