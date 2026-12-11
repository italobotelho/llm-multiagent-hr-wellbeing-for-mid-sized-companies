"""Testes de roteamento composto A1+A2 e consolidação segura no grafo A0 (7 cenários)."""

from __future__ import annotations

import contextlib
import time
import uuid

import pytest
from a0.agentes.cliente import Despacho
from a0.grafo import conversa
from a0.roteamento import assuntos
from langgraph.checkpoint.memory import MemorySaver


def _assunto(id_assunto: int, nome: str, intencao: str, palavras: list[str], ordem: int) -> dict:
    return {
        "id_assunto": id_assunto,
        "nome": nome,
        "intencao": intencao,
        "palavras_chave": palavras,
        "descricao": nome,
        "exemplos": [],
        "agente": "RH" if intencao in ("SENSIVEL", "RH") else ("A1" if intencao == "ATESTADO" else "A2"),
        "acao": None
        if intencao in ("SENSIVEL", "RH")
        else ("a1.conversar" if intencao == "ATESTADO" else "a2.responder"),
        "ordem": ordem,
        "prioridade": "ALTA" if intencao == "SENSIVEL" else "NORMAL",
        "ativo": True,
        "_padroes": [(p, assuntos._padrao(p)) for p in palavras],
    }


ASSUNTOS_FIXOS = [
    _assunto(1, "Mensagem sensível", "SENSIVEL", ["nao aguento", "me matar", "assedio"], 1),
    _assunto(2, "Atestado", "ATESTADO", ["atestado", "faltei", "vou faltar", "registrar ausencia"], 2),
    _assunto(3, "Falar com o RH", "RH", ["holerite", "salario", "falar com o rh"], 3),
    _assunto(4, "Férias e benefícios", "F2", ["ferias", "beneficio", "decimo terceiro", "13º"], 20),
    _assunto(5, "EPI", "F5:avaria", ["rasgou", "quebrou", "epi"], 10),
]


@pytest.fixture
def ambiente_grafo(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setitem(assuntos._cache, "assuntos", list(ASSUNTOS_FIXOS))
    monkeypatch.setitem(assuntos._cache, "quando", time.monotonic() + 3600)

    publicadas: list[dict] = []
    chamadas_despacho: list[dict] = []
    conversas_rh: list[dict] = []
    concluidas: list[dict] = []

    def fake_publicar(id_conversa, autor, conteudo, tipo="TEXTO", dados=None, *, id_caso=None, rastro=None):
        publicadas.append(
            {
                "id_conversa": id_conversa,
                "autor": autor,
                "conteudo": conteudo,
                "tipo": tipo,
                "dados": dados or {},
                "id_caso": id_caso,
                "rastro": rastro,
            }
        )
        return len(publicadas)

    def fake_concluir_espera(id_conversa, id_tarefa, texto):
        concluidas.append({"id_conversa": id_conversa, "id_tarefa": id_tarefa, "texto": texto})

    monkeypatch.setattr(conversa.mensagens, "publicar", fake_publicar)
    monkeypatch.setattr(conversa.mensagens, "ultimas", lambda id_conv: [])
    monkeypatch.setattr(conversa.mensagens, "concluir_espera", fake_concluir_espera)
    monkeypatch.setattr(conversa.modelos_mensagem, "texto", lambda chave, **kw: (chave, f"[{chave}]"))
    monkeypatch.setattr(conversa.entrega, "avisar_perfil", lambda *a, **k: None)

    @contextlib.contextmanager
    def fake_transacao():
        yield object()

    monkeypatch.setattr(conversa.bd, "transacao", fake_transacao)
    monkeypatch.setattr(conversa.bd, "linha", lambda *a, **k: None)
    monkeypatch.setattr(conversa.bd, "linhas", lambda *a, **k: [])
    monkeypatch.setattr(conversa.bd, "executar", lambda *a, **k: 1)

    def fake_valor(sql, *a, **k):
        if "INSERT INTO orquestracao.conversa_humana" in sql:
            conversas_rh.append(dict(k))
            return 901
        return "Colaborador Teste"

    monkeypatch.setattr(conversa.bd, "valor", fake_valor)
    monkeypatch.setattr(conversa.estados, "abrir", lambda con, colab, origem, reg, id_conversa=None: 501)
    monkeypatch.setattr(conversa.estados, "mover", lambda *a, **k: True)
    monkeypatch.setattr(
        conversa.processador,
        "caso",
        lambda id_caso: {
            "id_caso": id_caso,
            "estado": "NOVO",
            "dados_atestado": {},
            "registro_inicial": {"nome": "Colaborador Teste", "tem_documento": False},
        },
    )
    monkeypatch.setattr(conversa.processador, "tarefa", lambda id_msg: {"id_mensagem": id_msg, "acao": "x"})

    def fake_aplicar(t, resultado, *, chat=None, seguir_em_fundo=True):
        return {
            "aplicado": True,
            "estado": resultado.get("estado_proposto"),
            "estado_aceito": True,
            "saidas_chat": list(resultado.get("saidas") or []),
            "eventos": [],
            "seguintes": [],
        }

    monkeypatch.setattr(conversa.processador, "aplicar", fake_aplicar)

    grafo = conversa.construir(MemorySaver())
    monkeypatch.setattr(conversa, "_grafo", grafo)

    def configurar_despacho(fn):
        def wrapper(
            acao, *, contexto, payload, id_caso=None, thread_id=None, registro_inicial=None, teste=False
        ):
            chamadas_despacho.append(
                {
                    "acao": acao,
                    "payload": dict(payload),
                    "id_caso": id_caso,
                    "thread_id": thread_id,
                    "registro_inicial": dict(registro_inicial or {}),
                }
            )
            return fn(acao, payload=payload, id_caso=id_caso)

        monkeypatch.setattr(conversa.cliente, "despachar", wrapper)

    def invocar(texto: str, thread_id: str | None = None):
        tid = thread_id or f"th-{uuid.uuid4()}"
        u = {"id_usuario": 77, "id_colaborador": 177, "nome_exibicao": "Teste", "perfil": "COLABORADOR"}
        conv = {"id_conversa": 300, "thread_id": tid}
        return conversa.conversar(u, {"texto": texto}, conv), tid

    return {
        "invocar": invocar,
        "configurar_despacho": configurar_despacho,
        "publicadas": publicadas,
        "chamadas": chamadas_despacho,
        "conversas_rh": conversas_rh,
        "concluidas": concluidas,
        "grafo": grafo,
    }


def test_1_composto_a1_200_mais_a2_200_consolida_blocos_e_preserva_fontes(ambiente_grafo):
    fontes_literais = [{"base": "beneficios", "titulo": "Política de Férias", "versao": "v1.0"}]

    def fake_desp(acao, *, payload, id_caso):
        if acao == "a1.conversar":
            return Despacho(
                id_mensagem="msg-a1-1",
                acao=acao,
                destino="A1",
                status="RESPONDIDA",
                modo="sincrono",
                duracao_ms=12,
                resultado={
                    "origem": "A1",
                    "status": "OK",
                    "saidas": [{"tipo": "mensagem", "texto": "Envie a foto do seu atestado.", "fontes": []}],
                },
            )
        return Despacho(
            id_mensagem="msg-a2-1",
            acao=acao,
            destino="A2",
            status="RESPONDIDA",
            modo="sincrono",
            duracao_ms=15,
            resultado={
                "origem": "A2",
                "status": "OK",
                "saidas": [
                    {
                        "tipo": "mensagem",
                        "texto": "Você pode dividir férias em até 3 períodos.",
                        "fontes": fontes_literais,
                    }
                ],
            },
        )

    ambiente_grafo["configurar_despacho"](fake_desp)
    ambiente_grafo["invocar"]("Faltei e quero mandar atestado; também quero saber das férias.")

    assert [c["acao"] for c in ambiente_grafo["chamadas"]] == ["a1.conversar", "a2.responder"]
    msgs_texto = [m for m in ambiente_grafo["publicadas"] if m["autor"] == "A0" and m["tipo"] == "TEXTO"]
    assert len(msgs_texto) == 1
    msg = msgs_texto[0]
    assert "Atestado e ausência (A1)" in msg["conteudo"]
    assert "Regras e orientação (A2)" in msg["conteudo"]
    assert "Envie a foto do seu atestado." in msg["conteudo"]
    assert "dividir férias em até 3 períodos" in msg["conteudo"]
    assert msg["dados"]["fontes"] == fontes_literais
    assert [a["agente"] for a in msg["rastro"]["agentes"]] == ["A1", "A2"]


def test_2_a1_202_aguardando_mais_a2_200_sem_replay_na_retomada(ambiente_grafo):
    fontes_literais = [{"base": "beneficios", "titulo": "CLT Art. 134", "versao": "v1.0"}]

    def fake_desp(acao, *, payload, id_caso):
        if acao.startswith("a1."):
            return Despacho(
                id_mensagem="msg-a1-async",
                acao=acao,
                destino="A1",
                status="AGUARDANDO",
                modo="assincrono",
                duracao_ms=5,
            )
        return Despacho(
            id_mensagem="msg-a2-sync",
            acao=acao,
            destino="A2",
            status="RESPONDIDA",
            modo="sincrono",
            duracao_ms=10,
            resultado={
                "origem": "A2",
                "status": "OK",
                "saidas": [
                    {
                        "tipo": "mensagem",
                        "texto": "Férias têm direito após 12 meses.",
                        "fontes": fontes_literais,
                    }
                ],
            },
        )

    ambiente_grafo["configurar_despacho"](fake_desp)
    _, tid = ambiente_grafo["invocar"]("Vou faltar e quero enviar atestado e também tirar dúvida de férias")

    a2_calls_antes = [c for c in ambiente_grafo["chamadas"] if c["acao"] == "a2.responder"]
    assert len(a2_calls_antes) == 1
    assert any(
        m["autor"] == "A2" and m["dados"].get("fontes") == fontes_literais
        for m in ambiente_grafo["publicadas"]
    )
    assert any(m["tipo"] == "AGUARDANDO" for m in ambiente_grafo["publicadas"])

    # Retomada assíncrona do callback do A1 NÃO pode re-executar nem duplicar o A2!
    ok = conversa.retomar_se_esperando(
        tid,
        "msg-a1-async",
        {
            "origem": "A1",
            "status": "OK",
            "saidas": [{"tipo": "mensagem", "texto": "Atestado recebido pelo A1.", "fontes": []}],
        },
    )
    assert ok is True
    a2_calls_depois = [c for c in ambiente_grafo["chamadas"] if c["acao"] == "a2.responder"]
    assert len(a2_calls_depois) == 1
    msgs_a2 = [m for m in ambiente_grafo["publicadas"] if m["autor"] == "A2"]
    assert len(msgs_a2) == 1
    assert any(
        m["autor"] == "A1" and "Atestado recebido pelo A1." in m["conteudo"]
        for m in ambiente_grafo["publicadas"]
    )


def test_3_composto_rh_mais_a2_publica_a2_e_botoes_rh(ambiente_grafo):
    fontes_literais = [{"base": "beneficios", "titulo": "Benefícios", "versao": "v1.0"}]

    def fake_desp(acao, *, payload, id_caso):
        return Despacho(
            id_mensagem="msg-a2-rh",
            acao=acao,
            destino="A2",
            status="RESPONDIDA",
            modo="sincrono",
            duracao_ms=11,
            resultado={
                "origem": "A2",
                "status": "OK",
                "saidas": [
                    {
                        "tipo": "mensagem",
                        "texto": "Regra de férias respondida pelo A2.",
                        "fontes": fontes_literais,
                    }
                ],
            },
        )

    ambiente_grafo["configurar_despacho"](fake_desp)
    ambiente_grafo["invocar"]("Quero ver meu holerite e também tenho dúvida sobre férias")

    assert [c["acao"] for c in ambiente_grafo["chamadas"]] == ["a2.responder"]
    assert any(
        m["autor"] == "A2" and m["dados"].get("fontes") == fontes_literais
        for m in ambiente_grafo["publicadas"]
    )
    botoes = [m for m in ambiente_grafo["publicadas"] if m["tipo"] == "BOTOES"]
    assert len(botoes) == 1
    assert [b["botao"] for b in botoes[0]["dados"]["botoes"]] == ["rh_sim", "rh_nao"]


def test_4_sensivel_tem_precedencia_absoluta_sem_despacho_a1_ou_a2(ambiente_grafo):
    ambiente_grafo["configurar_despacho"](lambda *a, **k: pytest.fail("SENSIVEL não deve despachar A1/A2"))
    ambiente_grafo["invocar"]("Não aguento mais, quero mandar atestado e saber das férias")

    assert ambiente_grafo["chamadas"] == []
    assert len(ambiente_grafo["conversas_rh"]) == 1
    assert any(
        m["autor"] == "A0" and "[acolhimento_sensivel]" in m["conteudo"] for m in ambiente_grafo["publicadas"]
    )


def test_5_antifalso_positivo_mencao_normativa_atestado_vai_so_para_a2(ambiente_grafo):
    def fake_desp(acao, *, payload, id_caso):
        assert acao == "a2.responder"
        return Despacho(
            id_mensagem="msg-a2-norma",
            acao=acao,
            destino="A2",
            status="RESPONDIDA",
            modo="sincrono",
            duracao_ms=9,
            resultado={
                "origem": "A2",
                "status": "OK",
                "saidas": [
                    {"tipo": "mensagem", "texto": "Até 15 dias não interfere nas férias.", "fontes": []}
                ],
            },
        )

    ambiente_grafo["configurar_despacho"](fake_desp)
    ambiente_grafo["invocar"]("Quem está de atestado perde férias?")

    assert [c["acao"] for c in ambiente_grafo["chamadas"]] == ["a2.responder"]
    assert all(c["id_caso"] is None for c in ambiente_grafo["chamadas"])


def test_6_falha_parcial_preserva_agente_saudavel_nos_dois_sentidos(ambiente_grafo):
    # Sentido 1: A1 falha (ERRO HTTP), A2 responde OK
    def a1_falha(acao, *, payload, id_caso):
        if acao.startswith("a1."):
            return Despacho(
                id_mensagem="m1", acao=acao, destino="A1", status="ERRO", modo="sincrono", erro="timeout"
            )
        return Despacho(
            id_mensagem="m2",
            acao=acao,
            destino="A2",
            status="RESPONDIDA",
            modo="sincrono",
            resultado={
                "origem": "A2",
                "status": "OK",
                "saidas": [
                    {"tipo": "mensagem", "texto": "Orientação A2 preservada.", "fontes": [{"base": "b"}]}
                ],
            },
        )

    ambiente_grafo["configurar_despacho"](a1_falha)
    ambiente_grafo["invocar"]("Faltei e quero enviar atestado e saber das férias")
    assert any("Orientação A2 preservada." in m["conteudo"] for m in ambiente_grafo["publicadas"])
    assert any("indisponível" in m["conteudo"].lower() for m in ambiente_grafo["publicadas"])

    # Sentido 2: A1 responde OK, A2 falha (ERRO HTTP)
    ambiente_grafo["publicadas"].clear()

    def a2_falha(acao, *, payload, id_caso):
        if acao.startswith("a1."):
            return Despacho(
                id_mensagem="m3",
                acao=acao,
                destino="A1",
                status="RESPONDIDA",
                modo="sincrono",
                resultado={
                    "origem": "A1",
                    "status": "OK",
                    "saidas": [{"tipo": "mensagem", "texto": "Fluxo A1 preservado.", "fontes": []}],
                },
            )
        return Despacho(id_mensagem="m4", acao=acao, destino="A2", status="ERRO", modo="sincrono", erro="503")

    ambiente_grafo["configurar_despacho"](a2_falha)
    ambiente_grafo["invocar"]("Faltei e quero enviar atestado e saber das férias")
    assert any("Fluxo A1 preservado." in m["conteudo"] for m in ambiente_grafo["publicadas"])
    assert any("orientação complementar (a2)" in m["conteudo"].lower() for m in ambiente_grafo["publicadas"])


def test_7_isolamento_lgpd_a2_nunca_recebe_caso_ou_campos_clinicos(ambiente_grafo):
    def fake_desp(acao, *, payload, id_caso):
        return Despacho(
            id_mensagem=f"m-{acao}",
            acao=acao,
            destino="A1" if acao.startswith("a1.") else "A2",
            status="RESPONDIDA",
            modo="sincrono",
            resultado={"origem": "A1" if acao.startswith("a1.") else "A2", "status": "OK", "saidas": []},
        )

    ambiente_grafo["configurar_despacho"](fake_desp)
    ambiente_grafo["invocar"]("Faltei e quero enviar atestado, e também quero saber das férias.")

    a1_call = next(c for c in ambiente_grafo["chamadas"] if c["acao"].startswith("a1."))
    a2_call = next(c for c in ambiente_grafo["chamadas"] if c["acao"] == "a2.responder")
    assert a1_call["id_caso"] == 501
    assert a2_call["id_caso"] is None
    for proibido in ("id_caso", "arquivo", "arquivo_uri", "sha256", "cid", "atestado_extraido"):
        assert proibido not in a2_call["payload"]
        assert proibido not in a2_call["registro_inicial"]
