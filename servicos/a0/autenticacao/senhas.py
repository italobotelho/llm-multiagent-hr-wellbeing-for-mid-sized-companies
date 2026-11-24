"""Senhas com Argon2id (argon2-cffi)."""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_ph = PasswordHasher()
# Hash de referência para gastar o mesmo tempo quando o usuário não existe (evita descobrir logins pelo tempo).
_HASH_FALSO = _ph.hash("senha-que-nao-existe")


def gerar_hash(senha: str) -> str:
    return _ph.hash(senha)


def conferir(hash_salvo: str | None, senha: str) -> bool:
    try:
        return _ph.verify(hash_salvo or _HASH_FALSO, senha) and hash_salvo is not None
    except (VerificationError, InvalidHashError):
        return False


def senha_aceitavel(senha: str) -> str | None:
    """Devolve o motivo da recusa, ou None se a senha serve."""
    if len(senha) < 4:
        return "A senha precisa ter pelo menos 4 caracteres."
    if len(senha) > 128:
        return "A senha pode ter no máximo 128 caracteres."
    return None
