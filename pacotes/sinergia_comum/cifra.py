"""Cifra simétrica (Fernet) para segredos guardados no banco.

Usado pelo A0 para `configuracao.integracao.chave_cifrada` e `configuracao.agente.token_cifrado`.
A chave vem de CHAVE_MESTRA. A interface só mostra a versão mascarada; nunca logar o valor.
"""

from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken

from .config import carregar


def _fernet() -> Fernet:
    chave = carregar().chave_mestra
    if not chave:
        raise RuntimeError("CHAVE_MESTRA não definida no .env")
    return Fernet(chave.encode())


def cifrar(texto: str) -> str:
    return _fernet().encrypt(texto.encode()).decode()


def decifrar(cifrado: str | None) -> str:
    if not cifrado:
        return ""
    try:
        return _fernet().decrypt(cifrado.encode()).decode()
    except InvalidToken as exc:  # chave mestra trocada
        raise RuntimeError("Não foi possível decifrar o segredo (CHAVE_MESTRA mudou?)") from exc


def mascarar(segredo: str | None) -> str:
    """Mostra só os 4 últimos caracteres: 'gsk_…a1b2'."""
    if not segredo:
        return ""
    if len(segredo) <= 6:
        return "•" * len(segredo)
    return f"{segredo[:4]}…{segredo[-4:]}"
