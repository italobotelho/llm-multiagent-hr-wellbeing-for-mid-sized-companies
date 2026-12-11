"""Testes da página /amostras-teste, geração personalizada e filtro chat_texto."""

from __future__ import annotations

from a0 import bd, principal
from a0.autenticacao import sessao
from a0.web.visual import chat_texto
from fastapi.testclient import TestClient

_USUARIO_COLAB = {
    "id_usuario": 142,
    "id_colaborador": 142,
    "login": "10142",
    "nome": "João D'Ávila",
    "nome_exibicao": "João D'Ávila",
    "perfil": "COLABORADOR",
    "trocar_senha": False,
    "aceitou_privacidade_em": "2026-12-11T12:00:00",
    "csrf": "csrf-teste",
}


def _mock_bd(monkeypatch):
    def fake_linha(sql: str, **kwargs):
        if "FROM cadastro.colaborador" in sql:
            return {"nome": "João D'Ávila"}
        if "FROM cadastro.profissional_saude" in sql:
            return {"nome": "Dra. Beatriz Macedo", "numero": "29700", "uf": "SP"}
        return None

    def fake_valor(sql: str, **kwargs):
        if "FROM cadastro.clinica" in sql:
            return "Clínica Saúde Integrada Campinas"
        if "count(*)" in sql:
            return 0
        return None

    monkeypatch.setattr(bd, "linha", fake_linha)
    monkeypatch.setattr(bd, "valor", fake_valor)


def test_amostras_teste_exige_login_e_redireciona_estaticos_antigos():
    cli = TestClient(principal.app)

    r = cli.get("/amostras-teste", follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"] == "/entrar?proximo=/amostras-teste"

    r_static = cli.get("/static/amostras_turma/atestado_turma_legivel.png", follow_redirects=False)
    assert r_static.status_code == 303
    assert r_static.headers["location"] == "/amostras-teste"


def test_pagina_amostras_teste_autenticada_sem_duplo_escape(monkeypatch):
    monkeypatch.setattr(sessao, "carregar", lambda _cookie: dict(_USUARIO_COLAB))
    _mock_bd(monkeypatch)
    cli = TestClient(principal.app)
    cli.cookies.set(sessao.COOKIE, "sessao-ok")

    r = cli.get("/amostras-teste", follow_redirects=False)
    assert r.status_code == 200
    assert r.headers["cache-control"] == "private, no-store"
    assert "&amp;#" not in r.text
    assert "D&#39;Ávila" in r.text or "D&#x27;Ávila" in r.text or "D'Ávila" in r.text
    for rota in (
        "/amostras-teste/legivel/pdf",
        "/amostras-teste/legivel/png",
        "/amostras-teste/divergente/png",
        "/amostras-teste/divergente/pdf",
    ):
        assert rota in r.text


def test_baixar_amostra_teste_gera_pdf_e_png_validos(monkeypatch):
    monkeypatch.setattr(sessao, "carregar", lambda _cookie: dict(_USUARIO_COLAB))
    _mock_bd(monkeypatch)
    cli = TestClient(principal.app)
    cli.cookies.set(sessao.COOKIE, "sessao-ok")

    for cenario in ("legivel", "divergente"):
        r_pdf = cli.get(f"/amostras-teste/{cenario}/pdf")
        assert r_pdf.status_code == 200
        assert r_pdf.headers["content-type"] == "application/pdf"
        assert r_pdf.headers["cache-control"] == "private, no-store"
        assert r_pdf.content.startswith(b"%PDF-")

        r_png = cli.get(f"/amostras-teste/{cenario}/png")
        assert r_png.status_code == 200
        assert r_png.headers["content-type"] == "image/png"
        assert r_png.headers["cache-control"] == "private, no-store"
        assert r_png.content.startswith(b"\x89PNG\r\n\x1a\n")

    assert cli.get("/amostras-teste/outro/pdf").status_code == 404
    assert cli.get("/amostras-teste/legivel/docx").status_code == 404


def test_chat_texto_escapa_html_e_renderiza_negrito():
    saida = str(chat_texto("**Atenção**: teste <script>alert(1)</script>"))
    assert "<strong>Atenção</strong>" in saida
    assert "<script>" not in saida
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in saida
