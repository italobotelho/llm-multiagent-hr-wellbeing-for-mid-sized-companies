"""Compatibilidade HTTP do A1-Sinergia com o contrato do A0."""

import asyncio
from datetime import UTC, datetime
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient
from PIL import Image

pytest.importorskip("sinergia_contratos")

from sinergia.agentes.a1_recepcao import api_a0  # noqa: E402
from sinergia_contratos import ACOES, Contexto, Resultado, nova_tarefa  # noqa: E402

CABECALHOS = {"Authorization": "Bearer token-ficticio"}


@pytest.fixture
def cliente(monkeypatch):
    monkeypatch.setenv("A0_URL", "http://a0-laboratorio:8000")
    monkeypatch.setenv("A1_MODO_LLM", "mock")
    monkeypatch.setenv("A1_CODIGO_REGISTRO", "")
    monkeypatch.setenv("CODIGO_REGISTRO", "")
    app = api_a0.criar_app()
    with TestClient(app) as cliente:
        app.state.token = "token-ficticio"
        yield cliente


def tarefa(acao, *, teste=False, payload=None):
    return nova_tarefa(
        acao,
        contexto=Contexto(
            id_colaborador=None if teste else 1042,
            perfil="ADMIN" if teste else "COLABORADOR",
            canal="painel" if teste else "portal",
            data_hora=datetime.now(UTC),
        ),
        thread_id="teste:admin" if teste else "conversa-ficticia",
        id_caso=None if teste else 9,
        registro_inicial=None if teste else {"origem": "CHAT"},
        payload=ACOES[acao][2] if payload is None else payload,
    )


def test_painel_testa_conversa_antes_da_aprovacao(cliente):
    assert cliente.get("/saude").json()["agente"] == "A1"
    cartao = cliente.get("/cartao").json()
    assert cartao["simulado"] is False
    assert {item["acao"] for item in cartao["acoes"]} == set(api_a0.ACOES)
    entrada = tarefa("a1.conversar", teste=True)
    dados = entrada.model_dump(mode="json")
    assert cliente.post("/tarefas", json=dados, headers={"X-Sinergia-Teste": "1"}).status_code == 401
    resposta = cliente.post("/tarefas", json=dados, headers=CABECALHOS)
    assert resposta.status_code == 200
    resultado = Resultado.model_validate(resposta.json())
    assert resultado.em_resposta_a == entrada.id_mensagem
    assert resultado.status == "OK"
    assert resultado.saidas[0].para.perfil == "ADMIN"
    assert resultado.saidas[0].para.id_colaborador is None


@pytest.mark.parametrize(
    "extensao,mime", [("pdf", "application/pdf"), ("png", "image/png"), ("webp", "image/webp")]
)
def test_anexo_usa_ocr_do_agente_e_remove_copia_temporaria(cliente, monkeypatch, extensao, mime):
    sufixo_amostra = "png" if extensao == "webp" else extensao
    amostra = Path(__file__).parents[2] / ".storage" / "atestados" / f"atestado_sem_cid_crm.{sufixo_amostra}"
    bytes_amostra = amostra.read_bytes()
    original = bytes_amostra
    if extensao == "webp":
        convertido = BytesIO()
        with Image.open(amostra) as imagem:
            imagem.save(convertido, format="WEBP", lossless=True)
        original = convertido.getvalue()
    baixados = []
    caminhos = []
    cliente_http = httpx.Client

    def responder(request):
        baixados.append(request.url.path)
        return httpx.Response(200, content=original)

    monkeypatch.setattr(
        api_a0.httpx, "Client", lambda **kw: cliente_http(transport=httpx.MockTransport(responder), **kw)
    )
    baixar = api_a0.baixar_anexo

    def capturar(*args):
        payload = baixar(*args)
        caminhos.append(Path(payload["arquivo_uri"]))
        return payload

    monkeypatch.setattr(api_a0, "baixar_anexo", capturar)
    entrada = tarefa(
        "a1.processar_documento",
        payload={
            "arquivo": {
                "url": "http://a0-laboratorio:8000/arquivos/9?token=ficticio",
                "mime": mime,
                "sha256": sha256(original).hexdigest(),
            },
        },
    )
    dados = entrada.model_dump(mode="json")
    cliente.app.state.situacao = "APROVADO"
    resposta = cliente.post("/tarefas", json=dados, headers=CABECALHOS)
    assert resposta.status_code == 200
    resultado = Resultado.model_validate(resposta.json())
    assert resultado.em_resposta_a == entrada.id_mensagem
    assert resultado.estado_proposto == "RECEBIDO", resultado.erro
    assert "cid" not in resultado.payload["atestado_extraido"]
    assert baixados == ["/arquivos/9"]
    assert len(caminhos) == 1 and not caminhos[0].exists()
    assert amostra.read_bytes() == bytes_amostra


def test_link_para_outra_origem_e_recusado(cliente):
    cliente.app.state.situacao = "APROVADO"
    entrada = tarefa(
        "a1.processar_documento",
        payload={
            "arquivo": {"url": "http://outro/arquivos/9", "mime": "image/png", "sha256": "0" * 64},
        },
    )
    resposta = cliente.post("/tarefas", json=entrada.model_dump(mode="json"), headers=CABECALHOS)
    assert resposta.status_code == 200
    assert resposta.json()["erro"]["codigo"] == "TAREFA_INVALIDA"


@pytest.mark.parametrize(
    "estado_http,hash_esperado,codigo",
    [
        (403, "0" * 64, "ANEXO_INDISPONIVEL"),
        (200, "0" * 64, "TAREFA_INVALIDA"),
    ],
)
def test_falha_no_download_devolve_resultado_correlacionado(
    cliente, monkeypatch, estado_http, hash_esperado, codigo
):
    cliente.app.state.situacao = "APROVADO"
    cliente_http = httpx.Client
    transporte = httpx.MockTransport(lambda request: httpx.Response(estado_http, content=b"sintetico"))
    monkeypatch.setattr(api_a0.httpx, "Client", lambda **kw: cliente_http(transport=transporte, **kw))
    entrada = tarefa(
        "a1.processar_documento",
        payload={
            "arquivo": {
                "url": "http://a0-laboratorio:8000/arquivos/9",
                "mime": "image/png",
                "sha256": hash_esperado,
            },
        },
    )
    resposta = cliente.post("/tarefas", json=entrada.model_dump(mode="json"), headers=CABECALHOS)
    resultado = Resultado.model_validate(resposta.json())
    assert resultado.em_resposta_a == entrada.id_mensagem
    assert resultado.erro.codigo == codigo
    assert resultado.estado_proposto is None


def test_cadastro_e_sinal_usam_a_identidade_a1(monkeypatch):
    requisicoes = []

    def responder(request):
        requisicoes.append(request)
        if request.url.path == "/agentes/registrar":
            return httpx.Response(200, json={"token": "token-ficticio", "situacao": "AGUARDANDO_APROVACAO"})
        assert request.url.path == "/agentes/A1/sinal"
        return httpx.Response(200, json={"situacao": "APROVADO"})

    async def verificar():
        cliente_http = httpx.AsyncClient
        transporte = httpx.MockTransport(responder)
        monkeypatch.setattr(
            api_a0.httpx, "AsyncClient", lambda **kw: cliente_http(transport=transporte, **kw)
        )
        estado = SimpleNamespace(token=None, situacao="sem_cadastro")
        loop = asyncio.create_task(
            api_a0.manter_cadastro(
                estado,
                "http://a0-laboratorio:8000",
                "codigo-ficticio",
                {"esquema": "http", "host": "a1-sinergia", "porta": 8101},
            )
        )
        try:
            await asyncio.sleep(0)
            assert estado.situacao == "APROVADO"
        finally:
            loop.cancel()
            await asyncio.gather(loop, return_exceptions=True)

    asyncio.run(verificar())
    assert len(requisicoes) == 2
    assert requisicoes[1].headers["Authorization"] == "Bearer token-ficticio"


def test_painel_processa_a_amostra_sintetica(cliente, monkeypatch):
    amostra = Path(__file__).parents[2] / ".storage" / "atestados" / "atestado_sem_cid_crm.pdf"
    monkeypatch.setenv("A1_AMOSTRA_TESTE", str(amostra))
    entrada = tarefa("a1.processar_documento", teste=True)
    resposta = cliente.post("/tarefas", json=entrada.model_dump(mode="json"), headers=CABECALHOS)
    resultado = Resultado.model_validate(resposta.json())
    assert resultado.estado_proposto == "RECEBIDO", resultado.erro
    assert resultado.payload["atestado_extraido"]["dias"] is not None
