"""Fase 6: cada perfil vê só o que pode (403 no resto) e os roteiros 12 a 14."""

import json
import re
import uuid

import pytest

from .conftest import Sessao

pytestmark = pytest.mark.integracao

TODOS = ("10002", "rh", "gestor", "tst", "auditor", "admin")
PAGINAS = {
    "/": ("10002", "rh", "gestor", "tst", "auditor", "admin"),  # os internos são redirecionados
    "/chat": ("10002",),
    "/ausencia": ("10002",),
    "/atestados": ("10002",),
    "/meus-dados": ("10002",),
    "/mensagens": ("10002", "gestor", "tst", "auditor"),
    "/rh": ("rh",),
    "/rh/fila": ("rh",),
    "/rh/casos": ("rh",),
    "/rh/alertas": ("rh",),
    "/rh/mensagens": ("rh",),
    "/rh/referencias": ("rh",),
    "/rh/modelos": ("rh",),
    "/rh/colaboradores": ("rh",),
    "/rh/colaboradores/5": ("rh",),
    "/rh/casos/1": ("rh",),
    "/rh/fila/1": ("rh",),
    "/dashboard": ("rh", "gestor", "tst", "auditor"),
    "/dashboard?aba=absenteismo": ("rh", "gestor", "tst", "auditor"),
    "/dashboard?aba=atestados": ("rh", "gestor", "auditor"),
    "/dashboard?aba=pessoas": ("rh", "gestor", "auditor"),
    "/dashboard?aba=sst": ("rh", "gestor", "tst", "auditor"),
    "/dashboard?aba=mensagens": ("rh", "auditor"),
    "/admin/trafego": ("admin", "rh"),
    "/admin/agentes": ("admin",),
    "/admin/usuarios": ("admin",),
    "/admin/assuntos": ("admin",),
    "/admin/integracoes": ("admin",),
    "/admin/parametros": ("admin",),
    "/admin/agendamentos": ("admin",),
    "/admin/saude": ("admin",),
    "/admin/historico": ("admin",),
    "/admin/restaurar": ("admin",),
}
PARCIAIS = {"/rh/casos/1", "/rh/fila/1"}  # pedaços de página (HTMX): sem o cabeçalho
_sessoes = {}


def sessao(login):
    if login not in _sessoes:
        s = Sessao(login)
        if login == "10002":
            s.post("/privacidade", hx=False)
        _sessoes[login] = s
    return _sessoes[login]


@pytest.mark.parametrize("login", TODOS)
def test_cada_perfil_ve_so_o_que_pode(no_ar, login):
    s = sessao(login)
    erros = []
    for url, quem in PAGINAS.items():
        r = s.get(url, follow_redirects=True)
        esperado = 200 if login in quem else 403
        if r.status_code != esperado:
            erros.append(f"{url}: {r.status_code} (esperado {esperado})")
        elif esperado == 200 and url not in PARCIAIS and "Sinerg" not in r.text:
            erros.append(f"{url}: sem o nome SinergIA")
    assert not erros, erros


def test_nenhuma_tela_mostra_cid(no_ar):
    s = sessao("rh")
    for url in ("/rh/fila/1", "/rh/casos/1", "/rh/colaboradores/101", "/rh/fila"):
        html = s.get(url).text
        assert not re.search(r"\bCID\s*[:=]?\s*[A-Z]\d{2}", html)


def test_gestor_so_ve_os_seus_setores(no_ar):
    s = sessao("gestor")
    html = s.get("/dashboard").text
    assert "Seus setores: Montagem e Pintura" in html
    assert "Usinagem" not in html.split('id="f-setor"')[1].split("</select>")[0]
    outro = __import__("a0.bd", fromlist=["x"]).valor(
        "SELECT id_setor FROM cadastro.setor WHERE nome = 'Usinagem'"
    )
    html2 = s.get(f"/dashboard?setor={outro}").text  # setor de outro gestor: ignora e mostra os dele
    assert "Seus setores: Montagem e Pintura" in html2


def test_dashboard_tem_dados(no_ar):
    html = sessao("rh").get("/dashboard?aba=absenteismo").text
    dados = json.loads(html.split('id="dados-graficos">')[1].split("</script>")[0])
    assert (
        dados[0]["tipo"] == "line"
        and len(dados[0]["rotulos"]) == 12
        and any(v for v in dados[0]["series"][0]["valores"])
    )


def test_roteiro_12_admin_assunto_ordem_codigo_job(no_ar):
    from a0 import bd

    s = sessao("admin")
    nome = f"Assunto teste {uuid.uuid4().hex[:5]}"
    r = s.post(
        "/admin/assuntos/salvar",
        data={
            "nome": nome,
            "descricao": "teste",
            "palavras_chave": "zebrafusa, unicórnio",
            "exemplos": "frase",
            "agente_destino": "A2",
            "acao_destino": "a2.responder",
            "intencao": "F3",
            "ordem": "5",
            "prioridade": "NORMAL",
            "ativo": "true",
        },
    )
    assert r.status_code == 200 and nome in r.text
    r = s.post("/admin/assuntos/testar", data={"frase": "tenho uma dúvida sobre zebrafusa"})
    assert nome in r.text and "palavra" in r.text
    ida = bd.valor("SELECT id_assunto FROM configuracao.assunto WHERE nome = :n", n=nome)
    ordem_antes = bd.valor("SELECT ordem FROM configuracao.assunto WHERE id_assunto = :i", i=ida)
    s.post(f"/admin/assuntos/{ida}/mover", data={"direcao": "descer"})
    assert bd.valor("SELECT ordem FROM configuracao.assunto WHERE id_assunto = :i", i=ida) != ordem_antes
    assert s.post(f"/admin/assuntos/{ida}/excluir").status_code == 200
    fixo = bd.valor("SELECT id_assunto FROM configuracao.assunto WHERE fixo LIMIT 1")
    assert s.post(f"/admin/assuntos/{fixo}/excluir").status_code == 400
    r = s.post("/admin/agentes/codigo", data={"agente": "A2", "validade_h": "2"})
    assert re.search(r"reg-[\w-]{8,}", r.text)
    r = s.post("/admin/agendamentos/entregas/executar")
    assert "entregas:" in json.loads(r.headers["HX-Trigger"])["aviso"]["texto"]
    assert bd.valor("SELECT ultima_execucao IS NOT NULL FROM configuracao.job WHERE nome = 'entregas'")
    assert (
        bd.valor("SELECT count(*) FROM configuracao.historico WHERE quem = 'admin' AND objeto = 'assunto'")
        >= 3
    )


def test_roteiro_13_bloqueio_e_desbloqueio_pelo_admin(no_ar):
    from a0 import bd

    login = "10398"
    bd.executar(
        "UPDATE cadastro.usuario SET falhas_login = 0, bloqueado_ate = NULL WHERE login = :l", l=login
    )
    for _ in range(5):
        Sessao(login, "errada")
    assert Sessao(login).status_login == 401
    idu = bd.valor("SELECT id_usuario FROM cadastro.usuario WHERE login = :l", l=login)
    assert "bloqueado" in sessao("admin").get(f"/admin/usuarios?busca={login}").text
    sessao("admin").post(f"/admin/usuarios/{idu}/desbloquear")
    assert Sessao(login).status_login == 303


def test_admin_nao_se_desativa(no_ar):
    from a0 import bd

    idu = bd.valor("SELECT id_usuario FROM cadastro.usuario WHERE login = 'admin'")
    r = sessao("admin").post(f"/admin/usuarios/{idu}", data={"nome_exibicao": "Admin", "perfil": "ADMIN"})
    assert r.status_code == 400
    assert bd.valor("SELECT ativo FROM cadastro.usuario WHERE id_usuario = :i", i=idu)


def test_roteiro_14_gestor_manda_mensagem_ao_rh(no_ar):
    from a0 import bd

    assunto = f"Escala {uuid.uuid4().hex[:5]}"
    r = sessao("gestor").post(
        "/mensagens/nova", data={"assunto": assunto, "texto": "Preciso da escala de dezembro."}
    )
    assert r.status_code == 200
    assert (
        bd.valor(
            "SELECT count(*) FROM orquestracao.conversa_humana WHERE assunto = :a AND NOT lida_rh", a=assunto
        )
        == 1
    )
    assert assunto in sessao("rh").get("/rh/mensagens").text


def test_parametro_e_modelo_editaveis(no_ar):
    from a0 import bd

    s = sessao("admin")
    assert s.post("/admin/parametros/sessao_horas", data={"valor": "abc"}).status_code == 400
    assert s.post("/admin/parametros/sessao_horas", data={"valor": "8"}).status_code == 200
    rh = sessao("rh")
    r = rh.post(
        "/rh/modelos/retorno_afastamento/previa", data={"titulo": "Oi {nome}", "texto": "Prazo {prazo}"}
    )
    assert "Oi Marina" in r.text
    assert (
        "Variável mal escrita"
        in rh.post("/rh/modelos/retorno_afastamento/previa", data={"titulo": "Oi {nome", "texto": ""}).text
    )
    assert bd.valor("SELECT titulo FROM configuracao.modelo_mensagem WHERE codigo = 'retorno_afastamento'")
