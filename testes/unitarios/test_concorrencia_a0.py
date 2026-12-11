"""Verificações de concorrência do A0: sessão fora do event loop, pool LangGraph e polling HTMX."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from a0 import principal
from a0.autenticacao import sessao
from a0.web.visual import templates


def test_sessao_carregar_throttla_update_ultimo_acesso(monkeypatch):
    sqls_exec: list[str] = []
    monkeypatch.setattr(
        sessao.bd,
        "linha",
        lambda sql, **k: {
            "id_sessao": "s1",
            "csrf": "c1",
            "id_usuario": 10,
            "login": "10155",
            "nome_exibicao": "Teste",
            "perfil": "COLABORADOR",
            "id_colaborador": 155,
            "ativo": True,
            "trocar_senha": False,
            "aceitou_privacidade_em": None,
        },
    )
    monkeypatch.setattr(sessao.bd, "linhas", lambda sql, **k: [])
    monkeypatch.setattr(sessao.bd, "executar", lambda sql, **k: sqls_exec.append(sql) or 1)

    u = sessao.carregar("token-valido")
    assert u is not None and u["login"] == "10155"
    assert len(sqls_exec) == 1
    assert "interval '60 seconds'" in sqls_exec[0].lower()


@pytest.mark.asyncio
async def test_middleware_sessao_usa_run_in_threadpool(monkeypatch):
    chamadas: list[tuple] = []

    async def fake_threadpool(fn, *args, **kwargs):
        chamadas.append((fn, args))
        return {"id_usuario": 1, "perfil": "COLABORADOR"}

    monkeypatch.setattr(principal, "run_in_threadpool", fake_threadpool)
    req = MagicMock()
    req.url.path = "/chat"
    req.cookies = {sessao.COOKIE: "abc"}
    req.state = MagicMock()

    async def fake_call_next(_req):
        resp = MagicMock()
        resp.headers = {}
        return resp

    mw = principal.Sessao(app=MagicMock())
    await mw.dispatch(req, fake_call_next)
    assert chamadas == [(sessao.carregar, ("abc",))]
    assert req.state.usuario == {"id_usuario": 1, "perfil": "COLABORADOR"}


def test_chat_sentinela_adapta_intervalo_entre_ocioso_e_aguardando():
    tmpl = templates.env.get_template("parciais/chat_sentinela.html")
    ocioso = tmpl.render(depois=10, esperando=[])
    aguardando = tmpl.render(depois=10, esperando=[42])
    assert "every 4s, novas from:body" in ocioso
    assert "every 2s, novas from:body" in aguardando


def test_pool_langgraph_ampliado_para_turma():
    src = Path(principal.__file__).resolve().with_name("grafo") / "conversa.py"
    txt = src.read_text(encoding="utf-8")
    assert "min_size=2" in txt and "max_size=20" in txt
