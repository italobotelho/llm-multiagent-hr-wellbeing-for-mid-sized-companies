"""Tokens assinados (HMAC-SHA256 com SEGREDO_SESSAO) para links temporários.

Usado em: download de anexo pelos agentes (15 min) e "marcar como lida" nos e-mails.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import time

from sinergia_comum.config import carregar


def _assinar(mensagem: str) -> str:
    chave = carregar().segredo_sessao.encode()
    return (
        base64.urlsafe_b64encode(hmac.new(chave, mensagem.encode(), hashlib.sha256).digest()[:20])
        .decode()
        .rstrip("=")
    )


def gerar(finalidade: str, ident: str | int, validade_s: int | None = None) -> str:
    expira = int(time.time()) + validade_s if validade_s else 0
    corpo = f"{finalidade}:{ident}:{expira}"
    return f"{expira}.{_assinar(corpo)}"


def conferir(finalidade: str, ident: str | int, token: str | None) -> bool:
    if not token or "." not in token:
        return False
    expira_txt, assinatura = token.split(".", 1)
    try:
        expira = int(expira_txt)
    except ValueError:
        return False
    if expira and expira < time.time():
        return False
    return hmac.compare_digest(assinatura, _assinar(f"{finalidade}:{ident}:{expira}"))


def aleatorio(n: int = 32) -> str:
    return secrets.token_urlsafe(n)


def sha256(texto: str) -> str:
    return hashlib.sha256(texto.encode()).hexdigest()
