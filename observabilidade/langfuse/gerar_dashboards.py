"""Gera arquivos nativos para importar no Langfuse 4.94, sem alterar o projeto ativo."""

import json
from pathlib import Path

SAIDA = Path(__file__).parent / "dashboards"


def filtro(coluna, valor, *, chave=None):
    tipo = "stringObject" if chave else "string"
    regra = {"column": coluna, "type": tipo, "operator": "=", "value": valor}
    if chave:
        regra["key"] = chave
    return regra


GERACAO = filtro("type", "GENERATION")
ERRO = filtro("level", "ERROR")
RAIZ = {"column": "isRootObservation", "type": "boolean", "operator": "=", "value": True}
RAG = filtro("name", "A2 · RAG busca híbrida")


def widget(
    nome,
    medida="count",
    agg="count",
    *,
    view="observations",
    filtros=(),
    dim=None,
    grafico="NUMBER",
    descricao="",
):
    return {
        "$langfuseWidget": True,
        "version": 1,
        "minVersion": 2,
        "name": nome,
        "description": descricao,
        "view": view,
        "dimensions": [{"field": dim}] if dim else [],
        "metrics": [{"measure": medida, "agg": agg}],
        "filters": list(filtros),
        "chartType": grafico,
        "chartConfig": {"type": grafico},
    }


def dashboard(nome, descricao, widgets):
    return {
        "$langfuseDashboard": True,
        "version": 1,
        "name": f"SINERGIA: {nome}",
        "description": descricao,
        "widgets": [
            {"type": "widget", "widget": w, "x": (i % 2) * 6, "y": (i // 2) * 6, "x_size": 6, "y_size": 6}
            for i, w in enumerate(widgets)
        ],
    }


def principal():
    return dashboard(
        "VISÃO GERAL",
        "Execuções e consumo no projeto e período selecionados.",
        [
            widget(
                "Observações raiz",
                filtros=[RAIZ],
                descricao="Aproxima o total de traces pela contagem de suas observações raiz.",
            ),
            widget("Observações raiz ao longo do tempo", filtros=[RAIZ], grafico="LINE_TIME_SERIES"),
            widget("Chamadas ao LLM", filtros=[GERACAO]),
            widget(
                "Erros de observação",
                filtros=[ERRO],
                descricao="Uma trace pode conter mais de uma observação com erro.",
            ),
            widget("Tokens de entrada", "inputTokens", "sum", filtros=[GERACAO]),
            widget("Tokens de saída", "outputTokens", "sum", filtros=[GERACAO]),
            widget("Tokens totais", "totalTokens", "sum", filtros=[GERACAO]),
            widget("Custo estimado (USD)", "totalCost", "sum", filtros=[GERACAO]),
            widget("Latência média da observação raiz", "latency", "avg", filtros=[RAIZ]),
        ],
    )


def agentes():
    widgets = []
    for agente, operacao in [
        ("A0", "A0 · conversa"),
        ("A1", "A1 · executar TAREFA"),
        ("A2", "A2 · executar TAREFA"),
        ("A3", "A3 · POST /tarefas"),
    ]:
        agente_tag = filtro("metadata", agente, chave="agente")
        entrada = filtro("name", operacao)
        for nome, medida, agg, restricoes in [
            ("execuções da operação principal", "count", "count", [entrada]),
            ("latência média da operação principal", "latency", "avg", [entrada]),
            ("erros da operação principal", "count", "count", [entrada, ERRO]),
            ("gerações", "count", "count", [agente_tag, GERACAO]),
            ("tokens de entrada", "inputTokens", "sum", [agente_tag, GERACAO]),
            ("tokens de saída", "outputTokens", "sum", [agente_tag, GERACAO]),
            ("tokens totais", "totalTokens", "sum", [agente_tag, GERACAO]),
            ("custo estimado (USD)", "totalCost", "sum", [agente_tag, GERACAO]),
        ]:
            if agente == "A3" and GERACAO in restricoes:
                continue
            widgets.append(widget(f"{agente} · {nome}", medida, agg, filtros=restricoes))
    return dashboard(
        "MONITORAMENTO POR AGENTE",
        "A3 é simulado. Métricas de geração por agente usam os metadados da revisão nova.",
        widgets,
    )


def custos():
    return dashboard(
        "TOKENS E CUSTOS",
        "Somente gerações contam para tokens e custo do modelo.",
        [
            widget("Tokens no tempo", "totalTokens", "sum", filtros=[GERACAO], grafico="LINE_TIME_SERIES"),
            widget("Custo no tempo (USD)", "totalCost", "sum", filtros=[GERACAO], grafico="LINE_TIME_SERIES"),
            widget(
                "Tokens por modelo",
                "totalTokens",
                "sum",
                filtros=[GERACAO],
                dim="providedModelName",
                grafico="VERTICAL_BAR",
            ),
            widget(
                "Custo por modelo (USD)",
                "totalCost",
                "sum",
                filtros=[GERACAO],
                dim="providedModelName",
                grafico="VERTICAL_BAR",
            ),
            widget("Tokens médios por geração", "totalTokens", "avg", filtros=[GERACAO]),
            widget("Custo médio por geração (USD)", "totalCost", "avg", filtros=[GERACAO]),
            widget(
                "Tokens por operação",
                "totalTokens",
                "sum",
                filtros=[GERACAO],
                dim="name",
                grafico="HORIZONTAL_BAR",
            ),
        ],
    )


def desempenho():
    return dashboard(
        "DESEMPENHO E ERROS",
        "Latência e falhas por operação. Use Observations para abrir a trace.",
        [
            widget(f"Latência {rotulo} por operação", "latency", agg, dim="name", grafico="HORIZONTAL_BAR")
            for rotulo, agg in [
                ("média", "avg"),
                ("mínima", "min"),
                ("máxima", "max"),
                ("P50", "p50"),
                ("P95", "p95"),
                ("P99", "p99"),
            ]
        ]
        + [
            widget(
                "Latência média por modelo",
                "latency",
                "avg",
                filtros=[GERACAO],
                dim="providedModelName",
                grafico="HORIZONTAL_BAR",
            ),
            widget("Erros por operação", filtros=[ERRO], dim="name", grafico="HORIZONTAL_BAR"),
            widget(
                "Erros de geração por modelo",
                filtros=[ERRO, GERACAO],
                dim="providedModelName",
                grafico="HORIZONTAL_BAR",
            ),
            widget("Erros ao longo do tempo", filtros=[ERRO], grafico="LINE_TIME_SERIES"),
        ],
    )


def rag():
    return dashboard(
        "RAG DO A2",
        "A saída da observação contém contagens e scores da busca sem texto recuperado.",
        [
            widget("Buscas RAG", filtros=[RAG]),
            widget("Buscas ao longo do tempo", filtros=[RAG], grafico="LINE_TIME_SERIES"),
            widget("Latência média da busca", "latency", "avg", filtros=[RAG]),
            widget("Latência P95 da busca", "latency", "p95", filtros=[RAG]),
            widget(
                "Consultas sem resultados", filtros=[RAG, filtro("metadata", "true", chave="sem_resultados")]
            ),
            widget("Erros da busca", filtros=[RAG, ERRO]),
            widget(
                "Latência média da montagem de contexto",
                "latency",
                "avg",
                filtros=[filtro("name", "A2 · montar contexto RAG")],
            ),
        ],
    )


if __name__ == "__main__":
    SAIDA.mkdir(exist_ok=True)
    for slug, conf in [
        ("visao-geral", principal()),
        ("agentes", agentes()),
        ("tokens-custos", custos()),
        ("desempenho-erros", desempenho()),
        ("rag-a2", rag()),
    ]:
        (SAIDA / f"{slug}.json").write_text(
            json.dumps(conf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
