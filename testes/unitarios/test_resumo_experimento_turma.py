"""Testes unitários para o consolidador do experimento da turma e exportador RAGAS."""

from __future__ import annotations

import json
import sqlite3
import sys
from datetime import UTC, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from scripts import resumo_experimento_turma as cons  # noqa: E402


def test_calcular_metricas_medias_p95_fallback_custos_e_csat():
    chamadas = [
        {
            "funcao": "classificar_assunto",
            "modelo": "openai/gpt-oss-20b",
            "latencia_ms": 100,
            "tokens_total": 300,
            "custo_usd": 0.0002,
            "custo_brl": 0.00116,
            "erro": None,
        },
        {
            "funcao": "classificar_assunto",
            "modelo": "openai/gpt-oss-20b",
            "latencia_ms": 200,
            "tokens_total": 0,
            "custo_usd": 0.0,
            "custo_brl": 0.0,
            "erro": "RuntimeError: 429",
        },
        {
            "funcao": "decidir_excecao",
            "modelo": "openai/gpt-oss-120b",
            "latencia_ms": 500,
            "tokens_total": 600,
            "custo_usd": 0.0005,
            "custo_brl": 0.0029,
            "erro": None,
        },
    ]
    tarefas = [
        {
            "id_mensagem": "t1",
            "acao": "a2.responder",
            "destino": "A2",
            "status": "RESPONDIDA",
            "duracao_ms": 400.0,
        },
        {
            "id_mensagem": "t2",
            "acao": "a2.responder",
            "destino": "A2",
            "status": "RESPONDIDA",
            "duracao_ms": 800.0,
        },
        {
            "id_mensagem": "t3",
            "acao": "a1.conversar",
            "destino": "A1",
            "status": "RESPONDIDA",
            "duracao_ms": 300.0,
        },
        {
            "id_mensagem": "t4",
            "acao": "a1.processar_documento",
            "destino": "A1",
            "status": "ERRO",
            "duracao_ms": 1000.0,
        },
    ]
    msgs = [
        {"id_conversa": 10, "autor": "A2", "qtd_fontes": 1, "tem_a2": True},
        {"id_conversa": 10, "autor": "A0", "qtd_fontes": 1, "tem_a2": True},
        {"id_conversa": 10, "autor": "A1", "qtd_fontes": 0, "tem_a2": False},
        {"id_conversa": 11, "autor": "A2", "qtd_fontes": 0, "tem_a2": True},
    ]
    interacoes_a2 = [
        {
            "pergunta": "Posso dividir férias?",
            "resposta": "Sim, em até três períodos.",
            "modo": "llm",
            "modelo": "groq/openai/gpt-oss-20b",
            "cobertura": "total",
            "base": "beneficios",
            "motivo": "resposta RAG; fallback modelo (openai/gpt-oss-120b:429)",
            "ids_trechos": ["BEN-Q001"],
            "resultado": {"saidas": [{"fontes": [{"base": "beneficios"}]}]},
        },
        {
            "pergunta": "Qual o prazo do vale?",
            "resposta": "Trecho direto.",
            "modo": "extrativo",
            "modelo": None,
            "cobertura": "parcial",
            "base": "beneficios",
            "motivo": "modo extrativo",
            "ids_trechos": [],
            "resultado": {"saidas": [{"fontes": []}]},
        },
    ]
    pesquisa = [
        {"csat": "5", "sus_facilidade": "4", "concluiu": "Sim", "falhas": "nenhuma"},
        {"csat": "4", "sus_facilidade": "5", "concluiu": "Sim", "falhas": "Demorou 4s no PDF"},
    ]

    r = cons.calcular_metricas(
        chamadas_llm=chamadas,
        tarefas=tarefas,
        mensagens_bot=msgs,
        interacoes_a2=interacoes_a2,
        respostas_pesquisa=pesquisa,
    )
    assert r["llm_a0"]["total_chamadas"] == 3
    assert r["llm_a0"]["custo_usd_total"] == 0.0007
    assert r["tarefas_agentes"]["por_agente"]["A2"]["taxa_sucesso"] == 1.0
    assert r["tarefas_agentes"]["por_agente"]["A2"]["latencia_media_ms"] == 600.0
    assert r["qualidade_e_jornada"]["taxa_conclusao_jornada_proxy"] == 0.5
    assert r["qualidade_e_jornada"]["taxa_citacao_valida_a0"] == round(2 / 3, 4)
    assert r["qualidade_e_jornada"]["taxa_modo_extrativo_a2"] == 0.5
    assert r["qualidade_e_jornada"]["eventos_fallback_modelo"] == 2
    assert r["pesquisa_turma"]["csat_medio"] == 4.5
    assert r["pesquisa_turma"]["facilidade_sus_media"] == 4.5
    assert r["pesquisa_turma"]["taxa_conclusao_declarada"] == 1.0
    assert r["pesquisa_turma"]["falhas_inesperadas"] == ["Demorou 4s no PDF"]


def test_exportar_ragas_jsonl_mascara_pii_e_extrai_trechos(tmp_path: Path):
    interacoes = [
        {
            "pergunta": "Meu CPF 123.456.789-01: quantos dias tenho de férias?",
            "resposta": "Você tem direito a 30 dias.",
            "modo": "llm",
            "modelo": "groq/openai/gpt-oss-120b",
            "cobertura": "total",
            "base": "beneficios",
            "telemetria": {
                "prompt": {
                    "usuario": '<trecho id="BEN-Q001" base="beneficios">Férias de 30 dias conforme CLT.</trecho>'
                }
            },
        }
    ]
    regs = cons.construir_registros_ragas(interacoes)
    assert len(regs) == 1
    assert "123.456" not in regs[0]["question"]
    assert regs[0]["contexts"] == ["Férias de 30 dias conforme CLT."]
    arq = tmp_path / "ragas.jsonl"
    qtd = cons.exportar_ragas_jsonl(regs, arq)
    assert qtd == 1
    linha = json.loads(arq.read_text(encoding="utf-8").strip())
    assert linha["answer"] == "Você tem direito a 30 dias."


def test_carregar_sqlite_a2_aceita_timestamp_naive_com_espaco(tmp_path: Path):
    db_path = tmp_path / "interacoes.db"
    con = sqlite3.connect(db_path)
    con.execute(
        """
        CREATE TABLE a2_interacao (
            id INTEGER PRIMARY KEY, criado_em TEXT, acao TEXT, pergunta TEXT, resposta TEXT,
            status TEXT, modo TEXT, base TEXT, ids_trechos TEXT, cobertura TEXT,
            usou_llm INTEGER, modelo TEXT, motivo TEXT, erro TEXT, telemetria TEXT, resultado TEXT
        )
        """
    )
    con.execute(
        "INSERT INTO a2_interacao VALUES (1, '2026-12-11 12:43:08.123456', 'a2.responder', 'ferias?', '30 dias', 'OK', 'extrativo', 'direitos_beneficios', '[\"BEN-Q001\"]', 'total', 0, NULL, 'extrativo', NULL, '{}', '{}')"
    )
    con.commit()
    con.close()

    rows = cons.carregar_sqlite_a2(
        db_path,
        datetime(2026, 12, 11, 12, 43, 0, tzinfo=UTC),
        datetime(2026, 12, 11, 12, 44, 0, tzinfo=UTC),
    )
    assert len(rows) == 1
    assert rows[0]["base"] == "direitos_beneficios"


def test_formatar_resumo_markdown_inclui_secoes_e_tabela():
    resumo = cons.calcular_metricas(
        chamadas_llm=[
            {
                "funcao": "classificar_assunto",
                "modelo": "openai/gpt-oss-20b",
                "latencia_ms": 120,
                "tokens_total": 200,
                "custo_usd": 0.0001,
                "custo_brl": 0.00058,
                "erro": None,
            }
        ],
        tarefas=[
            {
                "id_mensagem": "t1",
                "acao": "a2.responder",
                "destino": "A2",
                "status": "RESPONDIDA",
                "duracao_ms": 250.0,
            }
        ],
        mensagens_bot=[{"id_conversa": 1, "autor": "A2", "qtd_fontes": 1, "tem_a2": True}],
        respostas_pesquisa=[{"csat": "5", "sus_facilidade": "4", "concluiu": "Sim", "falhas": "nenhuma"}],
    )
    resumo["janela"] = {"inicio": "2026-12-11T16:30:00-03:00", "fim": "2026-12-11T19:00:00-03:00"}
    md = cons.formatar_resumo_markdown(resumo)
    assert "# Resumo Consolidado do Experimento" in md
    assert "| A2 | 1 | 1 | 0 | 100.0% | 250.0 | 250.0 |" in md
    assert "CSAT médio (1–5):** 5.0" in md
