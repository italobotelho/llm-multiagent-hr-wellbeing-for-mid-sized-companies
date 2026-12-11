"""Testes da página /amostras-teste e dos arquivos sintéticos estáticos para download na LAN."""

from __future__ import annotations

from pathlib import Path

from a0 import principal
from fastapi.testclient import TestClient


def test_pagina_amostras_teste_sem_login_e_arquivos_validos():
    cli = TestClient(principal.app)
    r = cli.get("/amostras-teste", follow_redirects=False)
    assert r.status_code == 200
    assert "nunca envie fotos de atestados reais" in r.text
    for nome in (
        "atestado_turma_legivel.png",
        "atestado_turma_legivel.pdf",
        "atestado_turma_ilegivel_divergente.png",
        "atestado_turma_ilegivel_divergente.pdf",
    ):
        assert f"/static/amostras_turma/{nome}" in r.text
        dl = cli.get(f"/static/amostras_turma/{nome}", follow_redirects=False)
        assert dl.status_code == 200

    pasta = Path(principal.__file__).resolve().parent / "static" / "amostras_turma"
    for png in ("atestado_turma_legivel.png", "atestado_turma_ilegivel_divergente.png"):
        dados = (pasta / png).read_bytes()
        assert dados.startswith(b"\x89PNG\r\n\x1a\n")
    for pdf in ("atestado_turma_legivel.pdf", "atestado_turma_ilegivel_divergente.pdf"):
        dados = (pasta / pdf).read_bytes()
        assert dados.startswith(b"%PDF-")
