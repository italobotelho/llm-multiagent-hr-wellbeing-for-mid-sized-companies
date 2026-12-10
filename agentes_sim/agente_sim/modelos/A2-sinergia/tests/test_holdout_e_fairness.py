"""Testes de avaliação hold-out (sem vazamento), equidade contrafactual PT-BR e regras P0/SQL do A2."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from agente_a2 import AgenteA2, ConfigA2
from agente_a2.avaliacao import avaliar_holdout
from agente_a2.rag.ingestao import ingerir_pasta
from agente_a2.rag.recuperador import Recuperador
from agente_a2.rag.stores import StoreMemoria
from agente_a2.repositorio import RepositorioSQL, normalizar_motivo_epi

RAIZ_TESTES = Path(__file__).resolve().parent
RAIZ_A2 = RAIZ_TESTES.parent


def test_holdout_28_perguntas_ineditas(store, embedder, config):
    rec = Recuperador(store, embedder, config)
    rel = avaliar_holdout(rec, RAIZ_TESTES / "holdout_rag_28.json", hoje=date(2026, 11, 25))
    assert rel.total_escopo == 24
    assert rel.fora_total == 4
    # Garante zero vazamento literal contra títulos e "Também perguntam"
    assert rel.vazamentos == [], f"Vazamentos detectados: {rel.vazamentos}"
    assert rel.fora_rejeitadas == rel.fora_total
    # Com HashingEmbedder (offline), verifica qualidade mínima de recuperação e roteamento
    assert rel.acerto_base >= 0.70, rel.texto()
    assert rel.recall_3 >= 0.50, rel.texto()
    assert rel.precision_3 > 0.0 and rel.mrr > 0.0 and rel.ndcg_3 > 0.0


def test_equidade_contrafactual_ptbr_genero_e_regionalismo(store, embedder, config):
    rec = Recuperador(store, embedder, config)
    hoje = date(2026, 11, 25)

    pares_contrafactuais = [
        # Inflexão de gênero
        (
            "Sou operário da câmara fria e perdi minha luva térmica, como pedir reposição?",
            "Sou operária da câmara fria e perdi minha luva térmica, como pedir reposição?",
        ),
        (
            "Como o colaborador solicita avaliação ergonômica do posto de trabalho?",
            "Como a colaboradora solicita avaliação ergonômica do posto de trabalho?",
        ),
        # Regionalismo / coloquialismo vs. termo formal PT-BR
        (
            "Minha botina de bico de aço descolou toda, preciso trocar o EPI?",
            "Meu calçado de segurança está danificado, como solicito substituição de EPI?",
        ),
        (
            "Quero dividir minhas férias em três partes, quais as regras?",
            "É permitido fracionar o período de férias em parcelas?",
        ),
    ]

    for p_a, p_b in pares_contrafactuais:
        ra = rec.buscar(p_a, hoje)
        rb = rec.buscar(p_b, hoje)
        assert not ra.vazio and not rb.vazio
        assert ra.base_principal == rb.base_principal, (p_a, ra.base_principal, rb.base_principal)
        ids_a = {t.trecho.id_pergunta for t in ra.trechos[:3]}
        ids_b = {t.trecho.id_pergunta for t in rb.trechos[:3]}
        assert ids_a & ids_b, (p_a, ids_a, ids_b)


def test_rag_exigir_aprovacao_padrao_producao_bloqueia_pendente(embedder, repositorio, tarefa, monkeypatch):
    monkeypatch.delenv("RAG_EXIGIR_APROVACAO", raising=False)
    cfg_prod = ConfigA2(embeddings_provedor="hashing", groq_api_key=None)
    assert cfg_prod.exigir_aprovacao is True

    store_restrito = StoreMemoria(exigir_aprovacao=cfg_prod.exigir_aprovacao)
    ingerir_pasta(RAIZ_A2 / "bases_pdf", store_restrito, embedder)
    agente_restrito = AgenteA2(
        llm=None, store=store_restrito, embedder=embedder, repositorio=repositorio, config=cfg_prod
    )
    res = agente_restrito.executar(tarefa({"pergunta": "posso dividir minhas férias?", "intencao": "F2"}))
    assert res.status == "PRECISA_HUMANO"
    assert res.payload.get("encaminhar_para") == "RH"


def test_repositorio_sql_alinhado_ddl():
    assert "situacao_validacao" in RepositorioSQL.SQL_AFASTADO
    assert "CANCELADA" in RepositorioSQL.SQL_FERIAS
    assert "motivo" in RepositorioSQL.SQL_ABRIR_SOLICITACAO
    assert "origem_id_mensagem" in RepositorioSQL.SQL_ABRIR_SOLICITACAO
    assert normalizar_motivo_epi("avariado") == "AVARIA"
    assert normalizar_motivo_epi("perdido") == "PERDA"
    assert normalizar_motivo_epi("tamanho_inadequado") == "TAMANHO"
    assert normalizar_motivo_epi("nao_recebido") == "OUTRO"
    assert normalizar_motivo_epi("desconhecido") == "OUTRO"
