"""Fase 7: jobs aparecem no tráfego; chat de dados do RH com rastro; ações só depois do "Sim, executar"."""

import json

import pytest

from .conftest import Sessao

pytestmark = pytest.mark.integracao


def _bd():
    from a0 import bd

    return bd


def _conv_rh():
    return _bd().linha("""SELECT c.* FROM orquestracao.conversa c JOIN cadastro.usuario u USING (id_usuario)
                          WHERE u.login = 'rh' AND c.tipo = 'RH' AND c.ativa ORDER BY id_conversa DESC LIMIT 1""")


def _msgs():
    return _bd().linhas(
        "SELECT * FROM orquestracao.mensagem WHERE id_conversa = :c ORDER BY id_mensagem",
        c=_conv_rh()["id_conversa"],
    )


@pytest.fixture
def rh(agentes_aprovados):
    s = Sessao("rh")
    s.post("/rh/chat/nova", hx=False)
    assert s.get("/rh/chat").status_code == 200
    return s


def test_consulta_de_dados_com_rastro(rh):
    rh.post("/rh/chat/mensagem", data={"texto": "Qual o absenteísmo por setor este mês?"})
    m = _msgs()[-1]
    assert m["tipo"] == "TABELA" and m["autor"] == "A3" and m["dados"]["tabela"]["colunas"]
    assert (
        m["rastro"]["agentes"][0]["acao"] == "a3.consultar_dados" and m["rastro"]["rota"]["como"] == "palavra"
    )
    assert "rastro" in rh.get("/rh/chat").text and "/admin/trafego?mensagem=" in rh.get("/rh/chat").text


def test_consulta_de_alertas_e_norma(rh):
    rh.post("/rh/chat/mensagem", data={"texto": "Quais alertas estão abertos?"})
    assert _msgs()[-1]["rastro"]["agentes"][0]["acao"] == "a3.consultar_alertas"
    rh.post("/rh/chat/mensagem", data={"texto": "O que diz a política de férias sobre dividir?"})
    m = _msgs()[-1]
    assert m["autor"] == "A2" and m["dados"]["fontes"]
    t = _bd().linha(
        "SELECT tarefa FROM orquestracao.tarefa_agente WHERE id_mensagem::text = :i",
        i=m["rastro"]["agentes"][0]["id_tarefa"],
    )
    assert t["tarefa"]["payload"]["perfil"] == "RH" and t["tarefa"]["payload"]["intencao"] == "F2"


def test_ajuda_sem_palavra_chave(rh):
    rh.post("/rh/chat/mensagem", data={"texto": "bom dia"})
    from a0 import llm

    if llm.estado()["falso"]:
        assert "Experimente" in _msgs()[-1]["conteudo"]


def test_acao_so_executa_depois_da_confirmacao(rh):
    bd = _bd()
    idch = bd.valor(
        "SELECT id_conversa_humana FROM orquestracao.conversa_humana WHERE status <> 'FECHADA' ORDER BY id_conversa_humana LIMIT 1"
    )
    rh.post("/rh/chat/mensagem", data={"texto": f"Fechar a conversa {idch}"})
    proposta = _msgs()[-1]
    assert proposta["dados"]["acao_proposta"]["tipo"] == "fechar_conversa"
    assert (
        bd.valor("SELECT status FROM orquestracao.conversa_humana WHERE id_conversa_humana = :i", i=idch)
        != "FECHADA"
    )
    r = rh.post("/rh/chat/executar", data={"id_mensagem": proposta["id_mensagem"]})
    assert "fechada" in json.loads(r.headers["HX-Trigger"])["aviso"]["texto"]
    assert (
        bd.valor("SELECT status FROM orquestracao.conversa_humana WHERE id_conversa_humana = :i", i=idch)
        == "FECHADA"
    )
    r = rh.post("/rh/chat/executar", data={"id_mensagem": proposta["id_mensagem"]})  # não repete
    assert "já foi tratada" in json.loads(r.headers["HX-Trigger"])["aviso"]["texto"]


def test_baixa_do_original_pelo_chat_e_cancelamento(rh):
    bd = _bd()
    k = bd.linha("""SELECT * FROM orquestracao.caso WHERE id_atestado IS NOT NULL AND estado = 'EM_ACOMPANHAMENTO'
                    AND NOT (COALESCE(dados_atestado, '{}'::jsonb) ? 'baixa_fisica') ORDER BY id_caso LIMIT 1""")
    rh.post("/rh/chat/mensagem", data={"texto": f"Dar baixa no original do atestado {k['id_atestado']}"})
    proposta = _msgs()[-1]
    assert proposta["dados"]["acao_proposta"]["id_caso"] == k["id_caso"]
    antes = bd.valor(
        "SELECT count(*) FROM orquestracao.tarefa_agente WHERE acao = 'a1.registrar_baixa_fisica' AND id_caso = :c",
        c=k["id_caso"],
    )
    assert antes == 0
    rh.post("/rh/chat/executar", data={"id_mensagem": proposta["id_mensagem"]})
    assert (
        bd.valor(
            "SELECT count(*) FROM orquestracao.tarefa_agente WHERE acao = 'a1.registrar_baixa_fisica' AND id_caso = :c",
            c=k["id_caso"],
        )
        == 1
    )
    assert "baixa_fisica" in bd.valor(
        "SELECT dados_atestado FROM orquestracao.caso WHERE id_caso = :c", c=k["id_caso"]
    )
    rh.post("/rh/chat/mensagem", data={"texto": "Fechar a conversa 1"})
    p2 = _msgs()[-1]
    rh.post("/rh/chat/cancelar", data={"id_mensagem": p2["id_mensagem"]})
    assert "cancelada" in bd.valor(
        "SELECT dados -> 'acao_proposta' ->> 'executada' FROM orquestracao.mensagem WHERE id_mensagem = :i",
        i=p2["id_mensagem"],
    )


@pytest.mark.parametrize(
    "job,acao",
    [
        ("rotina_a3", "a3.rotina_diaria"),
        ("lembretes_pausa", "a2.gerar_lembretes"),
        ("recomendacao", "a2.recomendar_beneficios"),
    ],
)
def test_jobs_que_chamam_agentes_aparecem_no_trafego(agentes_aprovados, admin, job, acao):
    bd = _bd()
    antes = bd.valor("SELECT count(*) FROM orquestracao.tarefa_agente WHERE acao = :a", a=acao)
    r = admin.post(f"/admin/agendamentos/{job}/executar")
    assert acao in json.loads(r.headers["HX-Trigger"])["aviso"]["texto"]
    assert bd.valor("SELECT count(*) FROM orquestracao.tarefa_agente WHERE acao = :a", a=acao) == antes + 1


def test_rotina_a3_entrega_avisos_e_trata_eventos(agentes_aprovados, admin):
    bd = _bd()
    admin.post("/admin/agendamentos/rotina_a3/executar")
    t = bd.linha(
        "SELECT * FROM orquestracao.tarefa_agente WHERE acao = 'a3.rotina_diaria' ORDER BY enviada_em DESC LIMIT 1"
    )
    origem = t["resultado"]["id_mensagem"]
    assert (
        bd.valor("SELECT count(*) FROM orquestracao.entrega WHERE id_saida_origem LIKE :o", o=f"{origem}:%")
        >= 3
    )
    assert (
        bd.valor(
            "SELECT count(*) FROM orquestracao.entrega WHERE id_saida_origem LIKE :o", o=f"prazo:{origem}%"
        )
        >= 1
    )
    assert (
        bd.valor(
            "SELECT count(*) FROM orquestracao.entrega WHERE id_saida_origem LIKE :o",
            o=f"reescala:%:{origem}",
        )
        >= 1
    )


def test_job_confirmacoes_lembra_e_encerra(admin):
    bd = _bd()
    r = admin.post("/admin/agendamentos/confirmacoes/executar")
    texto = json.loads(r.headers["HX-Trigger"])["aviso"]["texto"]
    assert "lembretes:" in texto
    recebido = bd.valor("""SELECT id_caso FROM orquestracao.caso WHERE estado = 'RECEBIDO' AND aberto_em < now() - interval '24 hours'
                           ORDER BY id_caso LIMIT 1""")
    if recebido:
        assert (
            bd.valor(
                "SELECT count(*) FROM orquestracao.entrega WHERE id_saida_origem = :o",
                o=f"lembrete-conferencia:{recebido}",
            )
            >= 1
        )
