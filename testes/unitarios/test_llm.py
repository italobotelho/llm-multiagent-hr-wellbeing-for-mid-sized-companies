"""Cliente do LLM (seção 10.11): modo falso, saída estruturada, falha → indisponível, Testar conexão.
A Groq é simulada (sem rede): troca-se a classe ChatGroq e o transporte HTTP."""

import httpx
import pytest
from a0 import llm

CONFIG = {
    "url_base": "https://api.groq.com/openai/v1",
    "chave": "gsk_teste",
    "ativo": True,
    "modelo_rapido": "openai/gpt-oss-20b",
    "modelo_principal": "openai/gpt-oss-120b",
    "tempo_limite_s": 5,
}


@pytest.fixture
def com_chave(monkeypatch):
    llm.limpar_cooldowns()
    monkeypatch.delenv("SINERGIA_LLM_FALSO", raising=False)
    monkeypatch.setattr(llm, "config", lambda: dict(CONFIG))
    monkeypatch.setattr(llm.bd, "executar", lambda *a, **k: 1)
    monkeypatch.setattr(llm.bd, "linha", lambda *a, **k: None)
    monkeypatch.setattr(llm.bd, "linhas", lambda *a, **k: [])


class FalsoChatGroq:
    resposta = None
    erro = None
    recebido = {}

    def __init__(self, **kw):
        FalsoChatGroq.recebido = kw

    def with_structured_output(self, esquema, **kw):
        FalsoChatGroq.recebido["esquema"] = esquema
        FalsoChatGroq.recebido["metodo"] = kw.get("method")
        return self

    def invoke(self, mensagens):
        FalsoChatGroq.recebido["mensagens"] = mensagens
        if FalsoChatGroq.erro:
            raise FalsoChatGroq.erro

        class Bruto:
            usage_metadata = {"total_tokens": 123}

        return {"raw": Bruto(), "parsed": FalsoChatGroq.resposta, "parsing_error": None}


@pytest.fixture
def groq_falsa(monkeypatch, com_chave):
    import langchain_groq

    monkeypatch.setattr(langchain_groq, "ChatGroq", FalsoChatGroq)
    FalsoChatGroq.erro = None
    return FalsoChatGroq


def test_sem_chave_e_modo_falso(monkeypatch):
    monkeypatch.setattr(llm.bd, "executar", lambda *a, **k: 1)
    monkeypatch.setattr(llm, "config", lambda: dict(CONFIG, chave=""))
    assert llm.estado()["falso"] and "sem chave" in llm.estado()["motivo"]
    assert llm.classificar_assunto("oi", []) is None
    assert llm.CHAMADAS[0]["falso"] is True
    monkeypatch.setattr(llm, "config", lambda: dict(CONFIG))
    monkeypatch.setenv("SINERGIA_LLM_FALSO", "1")
    assert llm.estado()["falso"] and llm.decidir_excecao("x", {}) is None


def test_classificacao_estruturada_usa_modelo_rapido_e_protege_cpf(groq_falsa):
    groq_falsa.resposta = llm.ClassificacaoAssunto(id_assunto=3, confianca=0.8, motivo="benefício")
    obj, modelo = llm.classificar_assunto(
        "meu cpf 123.456.789-09, tem convênio com academia?",
        [{"id_assunto": 3, "nome": "Férias e benefícios", "descricao": "d", "exemplos": ["e"]}],
    )
    assert obj.id_assunto == 3 and modelo == "openai/gpt-oss-20b"
    assert (
        groq_falsa.recebido["metodo"] == "json_schema"
        and groq_falsa.recebido["esquema"] is llm.ClassificacaoAssunto
    )
    assert (
        "[CPF removido]" in groq_falsa.recebido["mensagens"][1][1]
        and "123.456" not in groq_falsa.recebido["mensagens"][1][1]
    )
    assert "Férias e benefícios" in groq_falsa.recebido["mensagens"][0][1]
    assert llm.CHAMADAS[0]["tokens"] == 123 and llm.CHAMADAS[0]["falso"] is False


def test_decisao_nas_excecoes_usa_modelo_principal(groq_falsa):
    groq_falsa.resposta = llm.DecisaoExcecao(
        justificativa="Divergência de ponto para carla@empresa.com (19) 99999-0000 CID F41.1."
    )
    d = llm.decidir_excecao("divergencia_ponto", {"caso": 1})
    assert d.modelo == "openai/gpt-oss-120b" and d.decisao == "ESCALAR"
    assert "[e-mail removido]" in d.justificativa
    assert "[telefone removido]" in d.justificativa
    assert "[CID removido]" in d.justificativa
    assert llm.CHAMADAS[0]["custo_usd"] > 0 and llm.CHAMADAS[0]["custo_brl"] > 0
    resumo = llm.resumo_metricas()
    assert resumo["total_chamadas"] >= 1 and resumo["custo_usd_total"] > 0


def test_falha_da_groq_vira_indisponivel(groq_falsa):
    groq_falsa.erro = RuntimeError("Error code: 429 - rate limit")
    with pytest.raises(llm.LLMIndisponivel):
        llm.classificar_intencao_rh("quantos afastados?")
    assert "429" in llm.CHAMADAS[0]["erro"]


def test_resposta_fora_do_formato_vira_indisponivel(groq_falsa):
    groq_falsa.resposta = None
    with pytest.raises(llm.LLMIndisponivel):
        llm.classificar_assunto("x", [])


def test_divergencia_sem_llm_usa_regra_de_reserva(monkeypatch):
    from a0.casos import processador

    monkeypatch.setattr(llm, "decidir_excecao", lambda *a, **k: None)
    texto, usou, modelo = processador.decidir_divergencia(
        {"id_caso": 1, "dados_atestado": {}}, {"payload": {}}
    )
    assert "Regra de reserva" in texto and not usou and modelo is None


def test_testar_conexao(com_chave, monkeypatch):
    def groq(req: httpx.Request):
        assert req.headers["authorization"] == "Bearer gsk_teste" and req.url.path.endswith("/models")
        return httpx.Response(
            200, json={"data": [{"id": "openai/gpt-oss-20b"}, {"id": "openai/gpt-oss-120b"}]}
        )

    monkeypatch.setattr(llm, "transporte", httpx.MockTransport(groq))
    assert llm.testar_conexao()["ok"]
    monkeypatch.setattr(llm, "config", lambda: dict(CONFIG, modelo_principal="llama-3.3-70b-versatile"))
    r = llm.testar_conexao()
    assert not r["ok"] and "llama-3.3-70b-versatile" in r["mensagem"]
    monkeypatch.setattr(
        llm, "transporte", httpx.MockTransport(lambda req: httpx.Response(401, json={"error": "invalid"}))
    )
    assert "401" in llm.testar_conexao()["mensagem"]


def test_fallback_cascata_429_calcula_custo_backup_e_aplica_cooldown(com_chave, monkeypatch):
    import langchain_groq

    llm.CHAMADAS.clear()
    tentativas: list[tuple[str, int]] = []

    class CascataChatGroq:
        def __init__(self, **kw):
            self.modelo = kw["model_name"]
            tentativas.append((self.modelo, kw["max_retries"]))

        def with_structured_output(self, esquema, **kw):
            return self

        def invoke(self, mensagens):
            if self.modelo == "openai/gpt-oss-20b":
                raise RuntimeError("Error code: 429 - rate limit TPM")

            class Bruto:
                usage_metadata = {"input_tokens": 1000, "output_tokens": 500, "total_tokens": 1500}

            return {
                "raw": Bruto(),
                "parsed": llm.ClassificacaoAssunto(id_assunto=2, confianca=0.9, motivo="backup"),
                "parsing_error": None,
            }

    monkeypatch.setattr(langchain_groq, "ChatGroq", CascataChatGroq)
    obj, modelo = llm.classificar_assunto("quero saber das ferias", [])
    assert obj.id_assunto == 2
    assert modelo == "openai/gpt-oss-120b"
    assert tentativas == [("openai/gpt-oss-20b", 0), ("openai/gpt-oss-120b", 0)]
    # O custo registrado na chamada vencedora usa a tarifa de openai/gpt-oss-120b (0.15/1M in, 0.75/1M out).
    assert llm.CHAMADAS[0]["modelo"] == "openai/gpt-oss-120b"
    assert llm.CHAMADAS[0]["fallback_de"] == "openai/gpt-oss-20b"
    esperado_usd, _ = llm.calcular_custo("openai/gpt-oss-120b", 1000, 500)
    assert llm.CHAMADAS[0]["custo_usd"] == esperado_usd

    # Na chamada seguinte dentro do cooldown de 45s, o primario em 429 e pulado diretamente.
    tentativas.clear()
    obj2, modelo2 = llm.classificar_assunto("duvida de beneficio", [])
    assert obj2.id_assunto == 2 and modelo2 == "openai/gpt-oss-120b"
    assert tentativas == [("openai/gpt-oss-120b", 0)]


def test_cascata_esgotada_falha_dentro_do_orcamento(com_chave, monkeypatch):
    import langchain_groq

    class SempreFalhaGroq:
        chamadas: list[str] = []

        def __init__(self, **kw):
            self.modelo = kw["model_name"]
            SempreFalhaGroq.chamadas.append(self.modelo)

        def with_structured_output(self, esquema, **kw):
            return self

        def invoke(self, mensagens):
            raise TimeoutError("timeout na etapa")

    monkeypatch.setattr(langchain_groq, "ChatGroq", SempreFalhaGroq)
    with pytest.raises(llm.LLMIndisponivel):
        llm.classificar_intencao_rh("quantos afastados?")
    assert SempreFalhaGroq.chamadas == ["openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b"]
