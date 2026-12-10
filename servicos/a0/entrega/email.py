"""Envio de e-mail por SMTP (Mailpit nesta fase). Configuração em configuracao.integracao (nome='smtp')."""

from __future__ import annotations

import smtplib
from email.message import EmailMessage
from email.utils import make_msgid

from sinergia_comum.config import carregar

from .. import bd


def config_smtp() -> dict:
    cfg = carregar()
    p = bd.valor("SELECT parametros FROM configuracao.integracao WHERE nome = 'smtp' AND ativo") or {}
    return {
        "host": p.get("host") or cfg.smtp_host,
        "porta": int(p.get("porta") or cfg.smtp_porta),
        "remetente": p.get("remetente") or cfg.email_remetente,
    }


def enviar(para: str, assunto: str, texto: str, html: str | None = None) -> str:
    c = config_smtp()
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = c["remetente"], para, assunto
    msg["Message-ID"] = make_msgid(domain="sinergia.horizonte.example")
    msg.set_content(texto)
    if html:
        msg.add_alternative(html, subtype="html")
    with smtplib.SMTP(c["host"], c["porta"], timeout=10) as s:
        s.send_message(msg)
    return msg["Message-ID"]


def testar() -> tuple[bool, str]:
    c = config_smtp()
    try:
        with smtplib.SMTP(c["host"], c["porta"], timeout=5) as s:
            s.noop()
        return True, f"SMTP ok em {c['host']}:{c['porta']}"
    except OSError as exc:
        return False, f"SMTP indisponível em {c['host']}:{c['porta']}: {exc}"
