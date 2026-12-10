"""Ponta a ponta: os roteiros da seção 14.3 pela interface HTTP do A0, com os agentes em modo automático
(o roteiro 3 usa o modo manual). Reaproveita as fixtures de integração."""

import os
import struct
import zlib

import httpx
import pytest

from ..integracao.conftest import (  # noqa: F401
    A0,
    AGENTES,
    Sessao,
    _eh_simulado,
    admin,
    agentes_aprovados,
    config_agente,
    esperar,
    no_ar,
)

MAILPIT = os.getenv("SINERGIA_MAILPIT_URL", "http://localhost:8025").rstrip("/")


def png_minimo() -> bytes:
    """PNG 2×2 válido, gerado na hora (sem biblioteca de imagem)."""

    def bloco(tipo, dados):
        return (
            struct.pack(">I", len(dados))
            + tipo
            + dados
            + struct.pack(">I", zlib.crc32(tipo + dados) & 0xFFFFFFFF)
        )

    cru = b"".join(b"\x00" + b"\xff\x80\x00" * 2 for _ in range(2))
    return (
        b"\x89PNG\r\n\x1a\n"
        + bloco(b"IHDR", struct.pack(">IIBBBBB", 2, 2, 8, 2, 0, 0, 0))
        + bloco(b"IDAT", zlib.compress(cru))
        + bloco(b"IEND", b"")
    )


def emails(para: str | None = None, assunto: str | None = None) -> list[dict]:
    msgs = httpx.get(f"{MAILPIT}/api/v1/messages?limit=200", timeout=10).json().get("messages", [])
    saida = []
    for m in msgs:
        dest = [t["Address"] for t in m.get("To", [])]
        if para and para not in dest:
            continue
        if assunto and assunto not in m.get("Subject", ""):
            continue
        saida.append(m)
    return saida


def texto_email(id_msg: str) -> str:
    return httpx.get(f"{MAILPIT}/api/v1/message/{id_msg}", timeout=10).json().get("Text", "")


def bd():
    from a0 import bd as _bd

    return _bd


def colaborador_livre(n: int = 0, email: bool = True) -> dict:
    """Colaborador ativo, sem caso aberto, fora dos ids reservados, para não misturar os roteiros."""
    return bd().linhas(
        """SELECT c.*, u.login FROM cadastro.colaborador c JOIN cadastro.usuario u USING (id_colaborador)
        WHERE c.situacao = 'ATIVO' AND c.id_colaborador > 140 AND (:e = false OR c.preferencia_aviso = 'PAINEL_EMAIL')
          AND NOT EXISTS (SELECT 1 FROM orquestracao.caso k WHERE k.id_colaborador = c.id_colaborador)
          AND NOT EXISTS (SELECT 1 FROM orquestracao.conversa v WHERE v.id_usuario = u.id_usuario)
          AND NOT EXISTS (SELECT 1 FROM orquestracao.conversa_humana h WHERE h.id_solicitante = u.id_usuario)
          AND NOT EXISTS (SELECT 1 FROM afastamento.atestado a WHERE a.id_colaborador = c.id_colaborador
                          AND public.hoje_sistema() BETWEEN a.inicio AND a.fim)
        ORDER BY c.id_colaborador LIMIT 1 OFFSET :n""",
        n=n,
        e=email,
    )[0]


def entrar(login: str) -> Sessao:
    s = Sessao(login)
    assert s.status_login == 303, f"login {login} falhou"
    s.post("/privacidade", hx=False)
    s.post("/chat/nova", hx=False)
    return s


def mensagens_chat(id_usuario: int) -> list[dict]:
    c = bd().linha(
        "SELECT * FROM orquestracao.conversa WHERE id_usuario = :u AND ativa ORDER BY id_conversa DESC LIMIT 1",
        u=id_usuario,
    )
    return bd().linhas(
        "SELECT * FROM orquestracao.mensagem WHERE id_conversa = :c ORDER BY id_mensagem", c=c["id_conversa"]
    )


@pytest.fixture
def aprovados(agentes_aprovados):  # noqa: F811
    for ag in AGENTES:
        if _eh_simulado(ag):
            config_agente(ag, modo="automatico", atraso=0, variantes={a: None for a in []})
    yield
    for ag in AGENTES:
        if _eh_simulado(ag):
            config_agente(ag, modo="automatico", atraso=0)
