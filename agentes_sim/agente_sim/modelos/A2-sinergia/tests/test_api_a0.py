"""Verifica o cadastro, a chamada REST direta e o reenvio após reinício."""

import json
import threading
import time
from uuid import uuid4

from agente_a2 import api_a0
from fastapi.testclient import TestClient
from httpx import AsyncClient, MockTransport, Response


def test_cadastro_e_resposta_direta(monkeypatch, tmp_path, agente):
    for nome, valor in {
        "A0_URL": "http://a0.invalid",
        "A2_HOST_PUBLICO": "a2-sinergia",
        "CODIGO_REGISTRO": "codigo-ficticio",
        "A2_ESTADO_API": str(tmp_path / "api.sqlite3"),
    }.items():
        monkeypatch.setenv(nome, valor)

    chamadas = []

    def a0(request):
        chamadas.append(request.url.path)
        if request.url.path == "/agentes/registrar":
            corpo = json.loads(request.content)
            assert corpo["cartao"]["agente"] == "A2"
            assert corpo["cartao"]["simulado"] is False
            assert corpo["endereco"]["host"] == "a2-sinergia"
            return Response(200, json={"token": "token-ficticio", "situacao": "AGUARDANDO_APROVACAO"})
        assert request.url.path == "/agentes/A2/sinal"
        assert request.headers["Authorization"] == "Bearer token-ficticio"
        return Response(200, json={"situacao": "APROVADO"})

    monkeypatch.setattr(
        api_a0.httpx, "AsyncClient", lambda **kwargs: AsyncClient(transport=MockTransport(a0), **kwargs)
    )
    real = agente()
    monkeypatch.setattr(api_a0, "criar_agente_a2", lambda: real)
    id_mensagem = str(uuid4())
    tarefa = {
        "protocolo": "sinergia/1",
        "tipo": "TAREFA",
        "id_mensagem": id_mensagem,
        "origem": "A0",
        "destino": "A2",
        "acao": "a2.responder",
        "correlacao": {"thread_id": "portal-42", "id_tarefa": id_mensagem},
        "contexto": {
            "perfil": "FUNCIONARIO",
            "id_colaborador": 42,
            "canal": "portal",
            "data_hora": "2026-11-25T09:00:00-03:00",
        },
        "payload": {"pergunta": "posso vender minhas férias?", "intencao": "F2"},
    }
    bearer = {"Authorization": "Bearer token-ficticio"}
    with TestClient(api_a0.app) as cliente:
        prazo = time.monotonic() + 2
        while cliente.get("/saude").json()["situacao_cadastro"] != "APROVADO":
            assert time.monotonic() < prazo
            time.sleep(0.01)
        assert cliente.get("/cartao").json()["acoes"] == [
            "a2.responder",
            "a2.orientar_epi",
            "a2.acompanhar_afastamento",
        ]
        assert cliente.post("/tarefas", json=tarefa).status_code == 401
        assert cliente.post("/tarefas", json={**tarefa, "destino": "A3"}, headers=bearer).status_code == 422
        resposta = cliente.post("/tarefas", json=tarefa, headers=bearer)
        assert resposta.status_code == 200
        resultado = resposta.json()
        assert resultado["em_resposta_a"] == id_mensagem
        assert resultado["correlacao"]["thread_id"] == "portal-42"
        assert resultado["status"] == "OK"
        saida = resultado["saidas"][0]
        assert saida["para"] == {"perfil": "FUNCIONARIO", "id_colaborador": 42}
        assert saida["titulo"] and saida["texto"] and saida["fontes"]
        assert cliente.post("/tarefas", json=tarefa, headers=bearer).json() == resultado
        assert cliente.post("/tarefas", json={**tarefa, "payload": {}}, headers=bearer).status_code == 409

        id_epi = str(uuid4())
        tarefa_epi = {
            **tarefa,
            "id_mensagem": id_epi,
            "acao": "a2.orientar_epi",
            "correlacao": {"thread_id": "epi-57", "id_tarefa": id_epi},
            "contexto": {**tarefa["contexto"], "id_colaborador": 57},
            "payload": {"id_alerta": 901, "id_colaborador": 57, "id_epi": 12, "situacao": "vida_util_15d"},
        }
        resp_epi = cliente.post("/tarefas", json=tarefa_epi, headers=bearer)
        assert resp_epi.status_code == 200
        assert resp_epi.json()["payload"]["base"] == "epi"

        id_afast = str(uuid4())
        tarefa_afast = {
            **tarefa,
            "id_mensagem": id_afast,
            "acao": "a2.acompanhar_afastamento",
            "correlacao": {"id_caso": 99, "thread_id": "afast-99", "id_tarefa": id_afast},
            "registro_inicial": {"id_colaborador": 42, "nome": "Carla Souza"},
            "payload": {
                "id_caso": 99,
                "marco": "retorno",
                "dias": 30,
                "prazos_legais": ["exame_retorno"],
            },
        }
        resp_afast = cliente.post("/tarefas", json=tarefa_afast, headers=bearer)
        assert resp_afast.status_code == 200
        res_afast = resp_afast.json()
        assert res_afast["status"] == "OK"
        assert res_afast["estado_proposto"] is None
        assert res_afast["em_resposta_a"] == id_afast
        assert res_afast["payload"]["marco"] == "retorno"
        assert res_afast["saidas"][0]["fontes"]
        assert "exame de retorno" in res_afast["saidas"][0]["texto"]
        assert cliente.post("/tarefas", json=tarefa_afast, headers=bearer).json() == res_afast

        id_marco_inv = str(uuid4())
        resp_marco_inv = cliente.post(
            "/tarefas",
            json={
                **tarefa_afast,
                "id_mensagem": id_marco_inv,
                "correlacao": {"id_caso": 99, "thread_id": "afast-99", "id_tarefa": id_marco_inv},
                "payload": {"id_caso": 99, "marco": "meio", "dias": 10},
            },
            headers=bearer,
        )
        assert resp_marco_inv.status_code == 200
        assert resp_marco_inv.json()["status"] == "ERRO"
        assert resp_marco_inv.json()["erro"]["codigo"] == "PAYLOAD_INVALIDO"

    assert chamadas == ["/agentes/registrar", "/agentes/A2/sinal"]
    with TestClient(api_a0.app) as cliente:
        assert cliente.post("/tarefas", json=tarefa, headers=bearer).json() == resultado
        assert chamadas.count("/agentes/registrar") == 1


def test_warmup_startup_saude_503_e_trava_livre_durante_io(monkeypatch, tmp_path, agente):
    for nome, valor in {
        "A2_ESTADO_API": str(tmp_path / "api_warmup.sqlite3"),
    }.items():
        monkeypatch.setenv(nome, valor)
    monkeypatch.delenv("A0_URL", raising=False)

    estado_frio = api_a0.Estado(tmp_path / "estado_frio.sqlite3")
    real = agente()
    entrou_io = threading.Event()
    liberar_io = threading.Event()
    chamadas_criacao = 0

    def criar_lento():
        nonlocal chamadas_criacao
        chamadas_criacao += 1
        entrou_io.set()
        assert liberar_io.wait(timeout=2)
        return real

    monkeypatch.setattr(api_a0, "criar_agente_a2", criar_lento)

    # Enquanto carregar_agente executa I/O de download, self.trava permanece livre (não bloqueia SQLite).
    t = threading.Thread(target=estado_frio.carregar_agente, daemon=True)
    t.start()
    assert entrou_io.wait(timeout=1)
    assert estado_frio.pronto is False
    adquiriu_trava = estado_frio.trava.acquire(timeout=0.1)
    assert adquiriu_trava is True
    estado_frio.trava.release()
    liberar_io.set()
    t.join(timeout=2)
    assert estado_frio.pronto is True
    assert chamadas_criacao == 1

    # Lifespan pré-carrega o agente no startup e /saude reflete estado.pronto (503 se falso, 200 se verdadeiro).
    criacoes_startup = 0

    def criar_startup():
        nonlocal criacoes_startup
        criacoes_startup += 1
        return real

    monkeypatch.setattr(api_a0, "criar_agente_a2", criar_startup)
    with TestClient(api_a0.app) as cliente:
        assert criacoes_startup == 1
        assert cliente.get("/saude").status_code == 200
        assert cliente.get("/saude").json()["pronto"] is True

        estado_app = api_a0.app.state.protocolo
        estado_app.pronto = False
        r_503 = cliente.get("/saude")
        assert r_503.status_code == 503
        assert r_503.json()["ok"] is False and r_503.json()["pronto"] is False
        estado_app.pronto = True

        estado_app.salvar_token("tok-warm")
        r_ok = cliente.post(
            "/tarefas",
            json={
                "protocolo": "sinergia/1",
                "tipo": "TAREFA",
                "id_mensagem": str(uuid4()),
                "origem": "A0",
                "destino": "A2",
                "acao": "a2.responder",
                "correlacao": {"thread_id": "portal-warm"},
                "contexto": {
                    "perfil": "COLABORADOR",
                    "id_colaborador": 42,
                    "canal": "portal",
                    "data_hora": "2026-11-25T09:00:00-03:00",
                },
                "payload": {"pergunta": "posso dividir minhas férias?", "intencao": "F2"},
            },
            headers={"Authorization": "Bearer tok-warm"},
        )
        assert r_ok.status_code == 200
        assert criacoes_startup == 1  # primeiro POST /tarefas não re-inicializou o modelo


def test_store_exige_aprovacao_antes_e_libera_apos_homologacao(tmp_path):
    import sys
    from datetime import date
    from pathlib import Path

    from agente_a2.rag.stores import StoreMemoria

    scripts_dir = Path(__file__).resolve().parents[5] / "scripts"
    sys.path.insert(0, str(scripts_dir))
    from homologar_bases_a2 import homologar_indice_local

    indice = tmp_path / "indice.json"
    trecho = {
        "id_trecho": "EPI-Q001#1",
        "id_pergunta": "EPI-Q001",
        "parte": 1,
        "base": "epi",
        "documento_titulo": "EPI Demo",
        "documento_versao": "1.0",
        "documento_sha256": "abc123",
        "vigencia_inicio": "2026-01-01",
        "aprovacao": "PENDENTE",
        "secao": "1. Uso",
        "titulo": "Troca de luva",
        "variacoes": ["luva rasgada"],
        "resposta": "Solicite reposição ao TST.",
        "fonte": "NR-6 (OFICIAL)",
        "tipos_fonte": ["OFICIAL"],
        "ordem": 1,
        "texto_indexado": "Troca de luva",
        "variacoes_extras": [],
        "embedding": [0.1, 0.2],
    }
    indice.write_text(json.dumps({"versao_indice": 1, "bases": {"epi": [trecho]}}), encoding="utf-8")
    hoje = date(2026, 12, 10)
    assert StoreMemoria(tmp_path, exigir_aprovacao=True).trechos_vigentes(hoje) == []
    homologar_indice_local(indice, responsavel="RH Teste", confirmar=True)
    vigentes = StoreMemoria(tmp_path, exigir_aprovacao=True).trechos_vigentes(hoje)
    assert len(vigentes) == 1 and vigentes[0].aprovacao == "APROVADA"


def _criar_tarefa_a0(id_mensagem: str | None = None) -> api_a0.TarefaA0:
    idm = id_mensagem or str(uuid4())
    return api_a0.TarefaA0.model_validate(
        {
            "protocolo": "sinergia/1",
            "tipo": "TAREFA",
            "id_mensagem": idm,
            "origem": "A0",
            "destino": "A2",
            "acao": "a2.responder",
            "correlacao": {"thread_id": f"portal-{idm[:8]}", "id_tarefa": idm},
            "contexto": {
                "perfil": "FUNCIONARIO",
                "id_colaborador": 42,
                "canal": "portal",
                "data_hora": "2026-11-25T09:00:00-03:00",
            },
            "payload": {"pergunta": "posso dividir minhas férias?", "intencao": "F2"},
        }
    )


def _resposta_mock(id_mensagem: str, marcador: int):
    class _Resp:
        def model_dump(self, mode: str = "json") -> dict:
            return {
                "protocolo": "sinergia/1",
                "tipo": "RESPOSTA",
                "id_mensagem": str(uuid4()),
                "em_resposta_a": id_mensagem,
                "origem": "A2",
                "destino": "A0",
                "acao": "a2.responder",
                "status": "OK",
                "estado_proposto": None,
                "correlacao": {"thread_id": f"portal-{id_mensagem[:8]}", "id_tarefa": id_mensagem},
                "payload": {"chamada": marcador, "id_origem": id_mensagem},
                "saidas": [
                    {
                        "para": {"perfil": "colaborador", "id_colaborador": 42},
                        "titulo": "Original",
                        "texto": f"Resposta #{marcador}",
                        "fontes": [{"titulo": "Direitos", "versao": "1.0"}],
                    }
                ],
                "erro": None,
            }

    return _Resp()


def test_reenvio_concorrente_mesmo_id_executa_uma_vez_e_devolve_gravada(tmp_path):
    estado = api_a0.Estado(tmp_path / "conc_mesmo.sqlite3")
    iniciou = threading.Event()
    liberar = threading.Event()
    chamadas = 0
    trava_cont = threading.Lock()

    class _AgenteLento:
        def executar(self, dados: dict, origem: str = "a0"):
            nonlocal chamadas
            with trava_cont:
                chamadas += 1
                atual = chamadas
            iniciou.set()
            assert liberar.wait(timeout=2)
            return _resposta_mock(dados["id_mensagem"], atual)

    estado.agente = _AgenteLento()
    estado.pronto = True

    tarefa = _criar_tarefa_a0()
    resultados: list[dict] = []
    erros: list[BaseException] = []

    def chamar():
        try:
            resultados.append(estado.responder(tarefa, teste=False))
        except BaseException as exc:  # pragma: no cover
            erros.append(exc)

    t1 = threading.Thread(target=chamar)
    t2 = threading.Thread(target=chamar)
    t1.start()
    assert iniciou.wait(timeout=1)
    t2.start()
    time.sleep(0.05)
    liberar.set()
    t1.join(timeout=2)
    t2.join(timeout=2)

    assert not erros
    assert chamadas == 1
    assert len(resultados) == 2
    assert resultados[0] == resultados[1]
    assert resultados[0]["payload"]["chamada"] == 1
    assert estado._travas_msg == {}


def test_requisicoes_concorrentes_ids_diferentes_executam_io_em_paralelo(
    tmp_path, store, embedder, config, repositorio
):
    import re

    from agente_a2.agente import AgenteA2
    from agente_a2.interacoes import RegistroInteracoes

    ativos = 0
    max_ativos = 0
    chamadas = 0
    trava_cont = threading.Lock()
    ambos_em_voo = threading.Barrier(2, timeout=2.0)

    class _LLMLentoParalelo:
        nome = "falso/lento"

        def gerar(self, mensagens):
            nonlocal ativos, max_ativos, chamadas
            with trava_cont:
                ativos += 1
                max_ativos = max(max_ativos, ativos)
                chamadas += 1
            ambos_em_voo.wait()
            time.sleep(1.0)
            with trava_cont:
                ativos -= 1
            prompt_txt = mensagens[-1][1]
            m = re.search(r"\b([A-Z]{2,3}(?:-[A-Z]{3})?-Q\d{3})\b", prompt_txt)
            tid = m.group(1) if m else "DB-Q001"
            return json.dumps(
                {
                    "resposta": "Orientação verificada conforme a política vigente.",
                    "ids_usados": [tid],
                    "cobertura": "total",
                    "complemento": None,
                    "relato_epi": None,
                    "sensivel": False,
                }
            )

    registro = RegistroInteracoes(f"sqlite:///{(tmp_path / 'interacoes.db').as_posix()}")
    agente_real = AgenteA2(
        llm=_LLMLentoParalelo(),
        store=store,
        embedder=embedder,
        repositorio=repositorio,
        config=config,
        registro=registro,
    )
    estado = api_a0.Estado(tmp_path / "conc_diff.sqlite3")
    estado.agente = agente_real
    estado.pronto = True

    tarefa_1 = _criar_tarefa_a0()
    tarefa_1.payload = {"pergunta": "posso dividir minhas férias em períodos?", "intencao": "F2"}
    tarefa_2 = _criar_tarefa_a0()
    tarefa_2.payload = {"pergunta": "como funcionam as pausas de descanso e alongamento?", "intencao": "F1"}

    respostas: dict[str, dict] = {}
    erros: list[BaseException] = []

    def chamar(tarefa: api_a0.TarefaA0):
        try:
            respostas[str(tarefa.id_mensagem)] = estado.responder(tarefa, teste=False)
        except BaseException as exc:  # pragma: no cover
            erros.append(exc)

    t1 = threading.Thread(target=chamar, args=(tarefa_1,))
    t2 = threading.Thread(target=chamar, args=(tarefa_2,))
    inicio = time.perf_counter()
    t1.start()
    t2.start()
    t1.join(timeout=5)
    t2.join(timeout=5)
    decorrido = time.perf_counter() - inicio

    assert not erros
    assert chamadas == 2
    assert max_ativos == 2  # I/O de rede LLM rodou em paralelo, sem trava global
    assert decorrido < 1.8  # ~1.0s em paralelo (vs >= 2.0s se serial)
    assert respostas[str(tarefa_1.id_mensagem)]["em_resposta_a"] == str(tarefa_1.id_mensagem)
    assert respostas[str(tarefa_2.id_mensagem)]["em_resposta_a"] == str(tarefa_2.id_mensagem)
    assert registro.listar()["total"] == 2
    assert estado._travas_msg == {}
