"""Roteiros 1 a 9 (seção 14.3) pela interface HTTP do A0."""

import httpx
import pytest

from .conftest import (
    AGENTES,
    Sessao,
    _eh_simulado,
    bd,
    colaborador_livre,
    config_agente,
    emails,
    entrar,
    esperar,
    mensagens_chat,
    png_minimo,
    texto_email,
)

pytestmark = pytest.mark.integracao


def _form(s: Sessao, prof_nome="Dra. Helena Prado", numero="123456", dias="2"):
    return s.post(
        "/ausencia",
        hx=False,
        data={
            "tipo": "ATESTADO_MEDICO",
            "inicio": "2026-11-23",
            "dias": dias,
            "data_emissao": "2026-11-23",
            "prof_nome": prof_nome,
            "prof_conselho": "CRM",
            "prof_numero": numero,
            "prof_uf": "SP",
            "clinica": "Clínica Saúde Integrada Campinas",
            "csrf": s.csrf,
        },
    )


def _caso(id_colaborador):
    return bd().linha(
        "SELECT * FROM orquestracao.caso WHERE id_colaborador = :c ORDER BY id_caso DESC LIMIT 1",
        c=id_colaborador,
    )


def _transicoes(id_caso):
    return [
        (t["de"], t["para"], t["quem_moveu"])
        for t in bd().linhas(
            "SELECT * FROM orquestracao.caso_transicao WHERE id_caso = :c AND aceita ORDER BY id_transicao",
            c=id_caso,
        )
    ]


def _acoes(id_caso):
    return [
        t["acao"]
        for t in bd().linhas(
            "SELECT acao FROM orquestracao.tarefa_agente WHERE id_caso = :c ORDER BY enviada_em", c=id_caso
        )
    ]


def test_roteiro_1_formulario_sem_divergencia(aprovados):
    c = colaborador_livre()
    s = entrar(c["login"])
    kw = {}
    if not _eh_simulado("A1"):
        prof = bd().linha(
            "SELECT nome, numero FROM cadastro.profissional_saude "
            "WHERE ativo AND conselho = 'CRM' AND uf = 'SP' ORDER BY id_profissional LIMIT 1"
        )
        kw = {"prof_nome": prof["nome"], "numero": prof["numero"]}
    r = _form(s, **kw)
    assert r.status_code == 303 and "/atestados" in r.headers["location"]
    k = esperar(lambda: (x := _caso(c["id_colaborador"])) and x["estado"] == "EM_ACOMPANHAMENTO" and x)
    assert k, _caso(c["id_colaborador"])
    assert _transicoes(k["id_caso"]) == [
        (None, "NOVO", "A0"),
        ("NOVO", "VALIDADO", "A1"),
        ("VALIDADO", "SEM_PENDENCIAS", "A3"),
        ("SEM_PENDENCIAS", "EM_ACOMPANHAMENTO", "A0"),
    ]
    assert _acoes(k["id_caso"]) == ["a1.registrar_formulario", "a3.abrir_acompanhamento", "a3.verificar_caso"]
    assert esperar(lambda: emails(c["email"], f"Recebemos seu atestado nº {k['id_atestado']}"))
    html = s.get("/atestados").text
    assert f"nº {k['id_atestado']}" in html and "Em acompanhamento" in html and "Entregue o original" in html


def test_roteiro_2_divergencia_e_decisao_do_rh(aprovados):
    config_agente("A1", variantes={"a1.registrar_formulario": "div_profissional"})
    try:
        c = colaborador_livre()
        s = entrar(c["login"])
        numero = "777" + str(c["id_colaborador"])
        _form(s, prof_nome="Dr. Otávio Ramalho", numero=numero)
        k = esperar(lambda: (x := _caso(c["id_colaborador"])) and x["estado"] == "EM_VALIDACAO_RH" and x)
        assert k and k["divergencias"][0]["tipo"] == "PROFISSIONAL_FORA_DA_LISTA"
        rh = Sessao("rh")
        assert f"Caso {k['id_caso']}" in rh.get("/rh/fila").text
        assert "Validar e adicionar à lista" in rh.get(f"/rh/fila/{k['id_caso']}").text
        r = rh.post(f"/rh/fila/{k['id_caso']}/decidir", data={"decisao": "validar_adicionar", "motivo": ""})
        assert r.status_code == 200 and "validado" in r.headers["HX-Trigger"].lower()
        k2 = esperar(lambda: (x := _caso(c["id_colaborador"])) and x["estado"] == "EM_ACOMPANHAMENTO" and x)
        assert k2, _transicoes(k["id_caso"])
        assert ("EM_VALIDACAO_RH", "VALIDADO", "A1") in _transicoes(k["id_caso"])
        assert bd().valor("SELECT count(*) FROM cadastro.profissional_saude WHERE numero = :n", n=numero) == 1
        assert esperar(
            lambda: bd().valor(
                """SELECT count(*) FROM orquestracao.entrega e JOIN cadastro.usuario u ON u.id_usuario = e.destinatario
                                             WHERE u.id_colaborador = :c AND e.titulo LIKE '%validado%'""",
                c=c["id_colaborador"],
            )
        )
    finally:
        config_agente("A1", variantes={"a1.registrar_formulario": "validado"})


def test_roteiro_3_chat_com_anexo_em_modo_manual(aprovados):
    config_agente("A1", modo="manual")
    try:
        c = colaborador_livre(email=False)
        s = entrar(c["login"])
        r = s.post(
            "/chat/mensagem",
            data={"texto": ""},
            files={"arquivo": ("atestado.png", png_minimo(), "image/png")},
        )
        assert r.status_code == 200
        msgs = mensagens_chat(c["id_colaborador"])
        assert msgs[-1]["tipo"] == "AGUARDANDO" and msgs[-1]["dados"]["manual"] is True
        t = bd().linha(
            "SELECT * FROM orquestracao.tarefa_agente WHERE acao = 'a1.processar_documento' ORDER BY enviada_em DESC LIMIT 1"
        )
        assert t["status"] == "AGUARDANDO" and t["tarefa"]["payload"]["arquivo"]["url"].startswith(
            "http://a0:8000/arquivos/"
        )
        # o A1 baixa o anexo pelo link temporário e confere o sha256
        assert esperar(
            lambda: (
                "ok"
                in (
                    httpx.get(f"{AGENTES['A1']}/api/tarefas/{t['id_mensagem']}").json().get("arquivo_status")
                    or ""
                )
            )
        )
        env = httpx.post(
            f"{AGENTES['A1']}/api/tarefas/{t['id_mensagem']}/enviar",
            json={"variante": "leitura_ok"},
            timeout=30,
        ).json()
        assert env["status"] == "respondida", env
        msgs = mensagens_chat(c["id_colaborador"])
        assert any(m["tipo"] == "CAMPOS" for m in msgs)
        assert _caso(c["id_colaborador"])["estado"] == "RECEBIDO"
        s.post("/chat/mensagem", data={"botao": "confirmar_atestado"})
        t2 = bd().linha(
            "SELECT * FROM orquestracao.tarefa_agente WHERE acao = 'a1.confirmar' ORDER BY enviada_em DESC LIMIT 1"
        )
        assert t2["status"] == "AGUARDANDO" and t2["id_caso"] == _caso(c["id_colaborador"])["id_caso"]
        assert "a1.confirmar" in [x["acao"] for x in httpx.get(f"{AGENTES['A1']}/api/tarefas").json()[:3]]
        httpx.post(
            f"{AGENTES['A1']}/api/tarefas/{t2['id_mensagem']}/enviar",
            json={"variante": "validado"},
            timeout=30,
        )
        assert esperar(lambda: _caso(c["id_colaborador"])["estado"] == "EM_ACOMPANHAMENTO")
        assert mensagens_chat(c["id_colaborador"])[-1]["conteudo"] == "Posso ajudar em mais alguma coisa?"
    finally:
        config_agente("A1", modo="automatico")


def test_roteiro_4_pergunta_de_beneficio(aprovados):
    c = colaborador_livre(email=False)
    s = entrar(c["login"])
    s.post("/chat/mensagem", data={"texto": "Posso dividir minhas férias?"})
    msgs = mensagens_chat(c["id_colaborador"])
    resp = msgs[-1]
    assert resp["autor"] == "A2" and resp["dados"]["fontes"]
    assert (
        resp["rastro"]["rota"]["como"] == "palavra" and resp["rastro"]["agentes"][0]["acao"] == "a2.responder"
    )


def test_roteiro_5_sem_palavra_chave_cai_no_menu_sem_llm(aprovados):
    c = colaborador_livre(email=False)
    s = entrar(c["login"])
    antes = bd().valor("SELECT count(*) FROM orquestracao.tarefa_agente")
    s.post("/chat/mensagem", data={"texto": "Tem convênio com academia?"})
    ultima = mensagens_chat(c["id_colaborador"])[-1]
    from a0 import llm

    if llm.estado()["falso"]:
        assert ultima["tipo"] == "BOTOES" and ultima["dados"]["menu"]
        assert bd().valor("SELECT count(*) FROM orquestracao.tarefa_agente") == antes
    else:
        assert ultima["autor"] == "A2"


def test_roteiro_6_mensagem_sensivel(aprovados):
    c = colaborador_livre(email=False)
    s = entrar(c["login"])
    antes = bd().valor("SELECT count(*) FROM orquestracao.tarefa_agente")
    s.post("/chat/mensagem", data={"texto": "Não aguento mais, estou sofrendo assédio"})
    ultima = mensagens_chat(c["id_colaborador"])[-1]
    assert ultima["autor"] == "A0" and "188" in ultima["conteudo"]
    assert bd().valor("SELECT count(*) FROM orquestracao.tarefa_agente") == antes
    ch = bd().linha(
        """SELECT * FROM orquestracao.conversa_humana ch JOIN cadastro.usuario u ON u.id_usuario = ch.id_solicitante
                       WHERE u.id_colaborador = :c ORDER BY id_conversa_humana DESC LIMIT 1""",
        c=c["id_colaborador"],
    )
    assert ch["prioridade"] == "ALTA" and ch["origem"] == "SENSIVEL" and not ch["lida_rh"]


def test_roteiro_7_falar_com_o_rh_e_resposta(aprovados):
    c = colaborador_livre()
    s = entrar(c["login"])
    s.post("/chat/mensagem", data={"texto": "Quero falar sobre meu holerite"})
    assert mensagens_chat(c["id_colaborador"])[-1]["dados"]["botoes"][0]["botao"] == "rh_sim"
    s.post("/chat/mensagem", data={"botao": "rh_sim", "rotulo": "Sim, abrir conversa"})
    ch = bd().linha(
        """SELECT ch.* FROM orquestracao.conversa_humana ch JOIN cadastro.usuario u ON u.id_usuario = ch.id_solicitante
                       WHERE u.id_colaborador = :c ORDER BY id_conversa_humana DESC LIMIT 1""",
        c=c["id_colaborador"],
    )
    assert ch and "holerite" in ch["assunto"]
    rh = Sessao("rh")
    r = rh.post(
        f"/rh/mensagens/{ch['id_conversa_humana']}/responder",
        data={"texto": "Olá! Vamos verificar o seu holerite."},
    )
    assert r.status_code == 200
    assert esperar(
        lambda: bd().valor(
            """SELECT count(*) FROM orquestracao.tarefa_agente WHERE acao = 'a3.avisar_evento'
                                         AND tarefa -> 'payload' ->> 'id_conversa_humana' = :i""",
            i=str(ch["id_conversa_humana"]),
        )
    )
    assert esperar(lambda: emails(c["email"], "Nova mensagem do RH"))
    assert "Vamos verificar" in s.get(f"/mensagens/conversa/{ch['id_conversa_humana']}").text


def test_roteiro_8_fora_do_escopo(aprovados):
    c = colaborador_livre(email=False)
    s = entrar(c["login"])
    s.post("/chat/mensagem", data={"texto": "Quem ganhou o jogo?"})
    msgs = mensagens_chat(c["id_colaborador"])
    assert "foge do que eu sei fazer" in msgs[-2]["conteudo"] and msgs[-1]["tipo"] == "BOTOES"
    assert not bd().valor(
        "SELECT count(*) FROM orquestracao.conversa_humana ch JOIN cadastro.usuario u ON u.id_usuario = ch.id_solicitante "
        "WHERE u.id_colaborador = :c",
        c=c["id_colaborador"],
    )


def test_roteiro_9_troca_de_email_com_codigo(aprovados):
    c = colaborador_livre()
    s = entrar(c["login"])
    novo = f"novo.{c['id_colaborador']}@pessoal.example"
    r = s.post("/meus-dados/email", data={"email_novo": novo})
    assert r.status_code == 200 and "Código enviado" in r.text
    m = esperar(lambda: emails(novo, "Código de confirmação"))
    import re

    codigo = re.search(r"\b(\d{6})\b", texto_email(m[0]["ID"])).group(1)
    assert (
        "Código errado"
        in s.post(
            "/meus-dados/email/confirmar", data={"codigo": "000000" if codigo != "000000" else "111111"}
        ).text
    )
    r = s.post("/meus-dados/email/confirmar", data={"codigo": codigo})
    assert "confirmado" in r.text
    assert (
        bd().valor("SELECT email FROM cadastro.colaborador WHERE id_colaborador = :c", c=c["id_colaborador"])
        == novo
    )
    assert esperar(lambda: emails(c["email"], "e-mail no SinergIA foi alterado"))


def test_formulario_nunca_pede_doenca(aprovados):
    c = colaborador_livre()
    html = entrar(c["login"]).get("/ausencia").text.lower()
    assert "não informe doença" in html and "cid" not in html.replace("não informe doença nem cid", "")
