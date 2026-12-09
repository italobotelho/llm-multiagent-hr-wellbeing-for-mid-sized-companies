"""Fase 4: cadastro e aprovação dos agentes, despacho síncrono e assíncrono, idempotência, expiração,
link de arquivo, permissões por perfil e bloqueio de login."""

import json
import re
import uuid

import httpx
import pytest

from .conftest import A0, AGENTES, Sessao, config_agente, esperar

pytestmark = pytest.mark.integracao


def _db():
    from a0 import bd

    return bd


def test_agentes_aprovados_e_online(agentes_aprovados, admin):
    bd = _db()
    linhas = bd.linhas("SELECT agente, situacao, online FROM configuracao.vw_agente ORDER BY agente")
    assert [(r["agente"], r["situacao"], r["online"]) for r in linhas] == [
        ("A1", "APROVADO", True),
        ("A2", "APROVADO", True),
        ("A3", "APROVADO", True),
    ]
    html = admin.get("/admin/agentes").text
    assert html.count("Aprovado") >= 3


def test_testar_conexao(agentes_aprovados, admin):
    r = admin.post("/admin/agentes/A2/testar")
    assert r.status_code == 200
    assert "Conexão ok" in json.loads(r.headers["HX-Trigger"])["aviso"]["texto"]


def _ultima_tarefa(acao):
    return _db().linha(
        "SELECT * FROM orquestracao.tarefa_agente WHERE acao = :a ORDER BY enviada_em DESC LIMIT 1", a=acao
    )


def test_tarefa_de_teste_sincrona(agentes_aprovados, admin):
    r = admin.post("/admin/agentes/A3/tarefa-teste", data={"acao": "a3.consultar_alertas"})
    assert "síncrono" in json.loads(r.headers["HX-Trigger"])["aviso"]["texto"]
    t = _ultima_tarefa("a3.consultar_alertas")
    assert (
        t["status"] == "RESPONDIDA"
        and t["modo"] == "SINCRONO"
        and t["resultado"]["em_resposta_a"] == str(t["id_mensagem"])
    )
    assert admin.get(f"/admin/trafego/{t['id_tarefa_agente']}").status_code == 200


def test_tarefa_de_teste_assincrona_modo_manual(agentes_aprovados, admin):
    config_agente("A2", modo="manual")
    try:
        r = admin.post("/admin/agentes/A2/tarefa-teste", data={"acao": "a2.gerar_lembretes"})
        assert "202" in json.loads(r.headers["HX-Trigger"])["aviso"]["texto"]
        t = _ultima_tarefa("a2.gerar_lembretes")
        assert t["status"] == "AGUARDANDO" and t["modo"] == "ASSINCRONO" and t["expira_em"]
        env = httpx.post(
            f"{AGENTES['A2']}/api/tarefas/{t['id_mensagem']}/enviar", json={"variante": "nenhum"}, timeout=20
        ).json()
        assert env["status"] == "respondida", env
        t2 = _db().linha(
            "SELECT * FROM orquestracao.tarefa_agente WHERE id_mensagem = :i", i=t["id_mensagem"]
        )
        assert (
            t2["status"] == "RESPONDIDA" and t2["resultado"]["id_mensagem"] == env["resultado"]["id_mensagem"]
        )
        # repetir o mesmo RESULTADO é idempotente; outro RESULTADO para a mesma tarefa é recusado
        from a0.agentes import resultados

        assert resultados.receber(env["resultado"], "A2") == {"ok": True, "repetido": True}
        outro = dict(env["resultado"], id_mensagem=str(uuid.uuid4()))
        with pytest.raises(resultados.ResultadoRecusado) as exc:
            resultados.receber(outro, "A2")
        assert exc.value.status == 409
    finally:
        config_agente("A2", modo="automatico")


def test_resultado_assincrono_exige_token(no_ar):
    r = httpx.post(f"{A0}/agentes/resultados", json={}, headers={"Authorization": "Bearer errado"})
    assert r.status_code == 401
    assert httpx.post(f"{A0}/agentes/A1/sinal", json={}).status_code == 401


def test_registro_com_codigo_errado(no_ar):
    r = httpx.post(
        f"{A0}/agentes/registrar",
        json={
            "codigo_registro": "errado",
            "cartao": {"agente": "A1"},
            "endereco": {"esquema": "http", "host": "x", "porta": 1},
        },
    )
    assert r.status_code == 403


def test_expiracao_de_tarefa_assincrona(agentes_aprovados):
    bd = _db()
    from a0.agentes import resultados

    id_msg = str(uuid.uuid4())
    bd.executar(
        """INSERT INTO orquestracao.tarefa_agente (id_mensagem, acao, destino, status, modo, tarefa, expira_em, thread_id)
                   VALUES (:i, 'a2.gerar_lembretes', 'A2', 'AGUARDANDO', 'ASSINCRONO', '{}'::jsonb, now() - interval '1 minute',
                           'teste:pytest')""",
        i=id_msg,
    )
    vencidas = resultados.expirar_vencidas()
    assert id_msg in [str(v["id_mensagem"]) for v in vencidas]
    assert (
        bd.valor("SELECT status FROM orquestracao.tarefa_agente WHERE id_mensagem = :i", i=id_msg)
        == "EXPIRADA"
    )


def test_link_de_arquivo(tmp_path, monkeypatch):
    monkeypatch.setenv("PASTA_ARQUIVOS", str(tmp_path))
    from a0 import bd, seguranca
    from a0.principal import app
    from fastapi.testclient import TestClient

    (tmp_path / "t.txt").write_bytes(b"conteudo")
    ida = bd.valor("""INSERT INTO orquestracao.arquivo (caminho, nome_original, mime, tamanho, sha256)
                      VALUES ('t.txt', 't.txt', 'text/plain', 8, repeat('a', 64)) RETURNING id_arquivo""")
    c = TestClient(app)
    assert c.get(f"/arquivos/{ida}?token={seguranca.gerar('arquivo', ida, 900)}").content == b"conteudo"
    assert c.get(f"/arquivos/{ida}?token={seguranca.gerar('arquivo', ida + 1, 900)}").status_code == 403
    assert c.get(f"/arquivos/{ida}?token=1.abc").status_code == 403
    bd.executar("DELETE FROM orquestracao.arquivo WHERE id_arquivo = :i", i=ida)


@pytest.mark.parametrize(
    "login,url,esperado",
    [
        ("10002", "/admin/agentes", 403),
        ("10002", "/admin/trafego", 403),
        ("rh", "/admin/trafego", 200),
        ("rh", "/admin/agentes", 403),
        ("gestor", "/admin/saude", 403),
        ("tst", "/admin/agentes", 403),
        ("auditor", "/admin/trafego", 403),
        ("admin", "/admin/saude", 200),
    ],
)
def test_permissoes_por_perfil(no_ar, login, url, esperado):
    s = Sessao(login)
    if login == "10002":  # primeiro acesso: aceita o aviso de privacidade
        s.post("/privacidade", hx=False)
    assert s.get(url).status_code == esperado


def test_sem_sessao_vai_para_o_login(no_ar):
    r = httpx.get(f"{A0}/admin/agentes", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/entrar")
    r = httpx.get(f"{A0}/admin/trafego/lista", headers={"HX-Request": "true"})
    assert r.status_code == 401 and r.headers["HX-Redirect"].startswith("/entrar")


def test_post_sem_csrf_recusado(admin):
    r = admin.c.post("/admin/agentes/A1/testar")
    assert r.status_code == 403


def test_login_bloqueia_depois_de_5_falhas(no_ar):
    bd = _db()
    login = "10399"
    bd.executar(
        "UPDATE cadastro.usuario SET falhas_login = 0, bloqueado_ate = NULL WHERE login = :l", l=login
    )
    try:
        for _ in range(5):
            assert Sessao(login, "errada").status_login == 401
        assert bd.valor("SELECT bloqueado_ate > now() FROM cadastro.usuario WHERE login = :l", l=login)
        assert Sessao(login, "1234").status_login == 401  # bloqueado: nem a senha certa entra
        assert Sessao("nao-existe", "1234").status_login == 401
        eventos = [
            r["evento"]
            for r in bd.linhas(
                "SELECT evento FROM orquestracao.log_acesso WHERE login = :l ORDER BY id_log DESC LIMIT 7",
                l=login,
            )
        ]
        assert "LOGIN_BLOQUEIO" in eventos
    finally:
        bd.executar(
            "UPDATE cadastro.usuario SET falhas_login = 0, bloqueado_ate = NULL WHERE login = :l", l=login
        )
    assert Sessao(login, "1234").status_login == 303


def test_cabecalhos_de_seguranca(no_ar):
    r = httpx.get(f"{A0}/entrar")
    assert (
        r.headers["x-frame-options"] == "DENY" and "script-src 'self'" in r.headers["content-security-policy"]
    )
    assert re.search(r"HttpOnly", r.headers.get("set-cookie", ""), re.I)


def test_trafego_lista_atualiza(agentes_aprovados, admin):
    r = admin.get("/admin/trafego/lista?destino=A3")
    assert r.status_code == 200 and "a3." in r.text
    esperar(lambda: True)
