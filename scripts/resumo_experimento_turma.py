"""Consolida métricas médias do experimento presencial da turma e exporta JSONL para RAGAS offline.

Fontes consultadas (todas somente leitura):
1. PostgreSQL do A0 (`orquestracao.chamada_llm`, `orquestracao.tarefa_agente`, `orquestracao.caso`,
   `orquestracao.mensagem`) filtrando na janela `[t_inicio, t_fim]`.
2. SQLite/BD opcional do A2 (`a2_interacao`) para taxas de modo extrativo, citações e pares RAGAS.
3. CSV opcional do formulário curto da Etapa 6 (`csat`, `sus_facilidade`, `concluiu`, `falhas`).

Nenhuma credencial, token ou dado pessoal é exportado; perguntas/respostas passam por mascaramento.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sqlite3
import sys
import unicodedata
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ / "pacotes") not in sys.path:
    sys.path.insert(0, str(RAIZ / "pacotes"))

from sinergia_comum.bd import url as url_bd  # noqa: E402
from sinergia_comum.protecao import remover_dados_sensiveis  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402

_REGEX_TRECHOS = re.compile(r'<trecho\s+id="([^"]+)"[^>]*>(.*?)</trecho>', re.DOTALL)


def _percentil_linear(valores: list[float], p: float) -> float:
    if not valores:
        return 0.0
    ord_vals = sorted(valores)
    k = (len(ord_vals) - 1) * (p / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return float(ord_vals[int(k)])
    return float(ord_vals[f] * (c - k) + ord_vals[c] * (k - f))


def extrair_contextos_prompt(telemetria: dict[str, Any] | None) -> list[str]:
    """Extrai o texto de cada `<trecho ...>...</trecho>` enviado ao LLM na telemetria do A2."""
    prompt_usuario = ((telemetria or {}).get("prompt") or {}).get("usuario") or ""
    contextos: list[str] = []
    for _tid, corpo in _REGEX_TRECHOS.findall(str(prompt_usuario)):
        limpo = remover_dados_sensiveis(corpo.strip())
        if limpo:
            contextos.append(limpo)
    return contextos


def construir_registros_ragas(interacoes_a2: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Converte registros da tabela `a2_interacao` no formato JSONL pronto para RAGAS offline."""
    registros: list[dict[str, Any]] = []
    for row in interacoes_a2:
        pergunta = remover_dados_sensiveis((row.get("pergunta") or "").strip())
        resposta = remover_dados_sensiveis((row.get("resposta") or "").strip())
        if not pergunta or not resposta:
            continue
        tel = row.get("telemetria")
        if isinstance(tel, str):
            try:
                tel = json.loads(tel)
            except ValueError:
                tel = {}
        contextos = extrair_contextos_prompt(tel if isinstance(tel, dict) else {})
        registros.append(
            {
                "question": pergunta,
                "contexts": contextos,
                "answer": resposta,
                "metadata": {
                    "modo": row.get("modo"),
                    "modelo": row.get("modelo"),
                    "cobertura": row.get("cobertura"),
                    "base": row.get("base"),
                },
            }
        )
    return registros


def exportar_ragas_jsonl(registros: list[dict[str, Any]], destino: Path) -> int:
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", encoding="utf-8") as fh:
        for reg in registros:
            fh.write(json.dumps(reg, ensure_ascii=False) + "\n")
    return len(registros)


def calcular_metricas(
    *,
    chamadas_llm: list[dict[str, Any]],
    tarefas: list[dict[str, Any]],
    mensagens_bot: list[dict[str, Any]],
    interacoes_a2: list[dict[str, Any]] | None = None,
    respostas_pesquisa: list[dict[str, Any]] | None = None,
    cotacao_brl: float = 5.80,
) -> dict[str, Any]:
    """Calcula todas as métricas consolidadas (médias, p95, fallback, citações, custo, CSAT/SUS)."""
    interacoes_a2 = interacoes_a2 or []
    respostas_pesquisa = respostas_pesquisa or []

    # 1. Chamadas LLM no A0
    n_llm = len(chamadas_llm)
    lat_llm = [float(c["latencia_ms"]) for c in chamadas_llm if c.get("latencia_ms") is not None]
    erros_llm = [c for c in chamadas_llm if c.get("erro")]
    custo_usd_total = round(sum(float(c.get("custo_usd") or 0.0) for c in chamadas_llm), 6)
    custo_brl_total = round(
        sum(
            float(c.get("custo_brl") or (float(c.get("custo_usd") or 0.0) * cotacao_brl))
            for c in chamadas_llm
        ),
        6,
    )
    tokens_total = sum(int(c.get("tokens_total") or 0) for c in chamadas_llm)
    por_modelo: dict[str, int] = {}
    for c in chamadas_llm:
        m = str(c.get("modelo") or "falso")
        por_modelo[m] = por_modelo.get(m, 0) + 1

    # 2. Tarefas de agentes (A0 -> A1/A2/A3)
    n_tarefas = len(tarefas)
    por_agente: dict[str, dict[str, Any]] = {}
    lat_tarefas_geral: list[float] = []
    sucessos_tarefa = 0
    for t in tarefas:
        dest = str(t.get("destino") or "DESCONHECIDO")
        bucket = por_agente.setdefault(
            dest, {"total": 0, "ok": 0, "erro": 0, "aguardando": 0, "latencias_ms": []}
        )
        bucket["total"] += 1
        st = str(t.get("status") or "").upper()
        if st == "RESPONDIDA":
            bucket["ok"] += 1
            sucessos_tarefa += 1
        elif st == "AGUARDANDO":
            bucket["aguardando"] += 1
        else:
            bucket["erro"] += 1
        dur = t.get("duracao_ms")
        if dur is not None:
            dur_f = float(dur)
            bucket["latencias_ms"].append(dur_f)
            lat_tarefas_geral.append(dur_f)

    agentes_resumo: dict[str, dict[str, Any]] = {}
    for dest, b in por_agente.items():
        lats = b.pop("latencias_ms")
        b["taxa_sucesso"] = round(b["ok"] / b["total"], 4) if b["total"] else 0.0
        b["latencia_media_ms"] = round(sum(lats) / len(lats), 1) if lats else 0.0
        b["latencia_p95_ms"] = round(_percentil_linear(lats, 95), 1) if lats else 0.0
        agentes_resumo[dest] = b

    # 3. Citações e jornada nas mensagens do A0
    n_msgs = len(mensagens_bot)
    msgs_a2_ou_citaveis = [m for m in mensagens_bot if m.get("tem_a2") or m.get("autor") == "A2"]
    com_citacao = [m for m in msgs_a2_ou_citaveis if int(m.get("qtd_fontes") or 0) > 0]
    conversas_total = {m.get("id_conversa") for m in mensagens_bot if m.get("id_conversa") is not None}
    msgs_por_conv: dict[Any, int] = {}
    for m in mensagens_bot:
        cid = m.get("id_conversa")
        if cid is not None:
            msgs_por_conv[cid] = msgs_por_conv.get(cid, 0) + 1
    convs_concluidas = sum(1 for qtd in msgs_por_conv.values() if qtd >= 3)

    # 4. Telemetria do A2 (extrativo / fallback modelo)
    n_a2 = len(interacoes_a2)
    n_extrativo = sum(1 for r in interacoes_a2 if r.get("modo") == "extrativo")
    n_fb_modelo_a2 = sum(1 for r in interacoes_a2 if "fallback modelo" in str(r.get("motivo") or ""))
    a2_com_fonte = sum(1 for r in interacoes_a2 if _tem_fontes_a2(r))

    # 5. Micro-avaliação da turma (Google Forms oficial ou CSV simples legado)
    pesquisa_resumo = _agregar_pesquisa_turma(respostas_pesquisa)

    interacoes_totais = max(n_tarefas, n_msgs, 1)
    n_fallbacks_llm = len(erros_llm) + n_fb_modelo_a2

    return {
        "llm_a0": {
            "total_chamadas": n_llm,
            "chamadas_com_erro_ou_salto": len(erros_llm),
            "latencia_media_ms": round(sum(lat_llm) / len(lat_llm), 1) if lat_llm else 0.0,
            "latencia_p95_ms": round(_percentil_linear(lat_llm, 95), 1) if lat_llm else 0.0,
            "tokens_total": tokens_total,
            "custo_usd_total": custo_usd_total,
            "custo_brl_total": custo_brl_total,
            "custo_medio_por_interacao_usd": round(custo_usd_total / interacoes_totais, 6),
            "custo_medio_por_interacao_brl": round(custo_brl_total / interacoes_totais, 6),
            "distribuicao_modelos": por_modelo,
        },
        "tarefas_agentes": {
            "total": n_tarefas,
            "taxa_sucesso_geral": round(sucessos_tarefa / n_tarefas, 4) if n_tarefas else 0.0,
            "latencia_media_geral_ms": (
                round(sum(lat_tarefas_geral) / len(lat_tarefas_geral), 1) if lat_tarefas_geral else 0.0
            ),
            "latencia_p95_geral_ms": round(_percentil_linear(lat_tarefas_geral, 95), 1)
            if lat_tarefas_geral
            else 0.0,
            "por_agente": agentes_resumo,
        },
        "qualidade_e_jornada": {
            "conversas_ativas": len(conversas_total),
            "taxa_conclusao_jornada_proxy": (
                round(convs_concluidas / len(conversas_total), 4) if conversas_total else 0.0
            ),
            "taxa_citacao_valida_a0": (
                round(len(com_citacao) / len(msgs_a2_ou_citaveis), 4) if msgs_a2_ou_citaveis else 0.0
            ),
            "total_interacoes_a2": n_a2,
            "taxa_modo_extrativo_a2": round(n_extrativo / n_a2, 4) if n_a2 else 0.0,
            "taxa_citacao_valida_a2": round(a2_com_fonte / n_a2, 4) if n_a2 else 0.0,
            "eventos_fallback_modelo": n_fallbacks_llm,
            "taxa_fallback_modelo": round(n_fallbacks_llm / max(n_llm + n_a2, 1), 4),
        },
        "pesquisa_turma": pesquisa_resumo,
    }


def _norm(texto: str) -> str:
    s = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower().strip()


def _valor_coluna(row: dict[str, Any], *termos: str, excluir: tuple[str, ...] = ()) -> str | None:
    for k, v in row.items():
        kn = _norm(str(k))
        if any(ex in kn for ex in excluir):
            continue
        if any(t in kn for t in termos):
            s = str(v or "").strip()
            return s or None
    return None


def _nota_facilidade(resposta: str | None) -> int | None:
    if not resposta:
        return None
    n = _para_float(resposta)
    if n is not None and 1.0 <= n <= 5.0:
        return int(round(n))
    rn = _norm(resposta)
    if "nao consegui" in rn:
        return 1
    if "muito facil" in rn:
        return 5
    if "facil" in rn:
        return 4
    if any(t in rn for t in ("neutro", "medio", "mediano", "moderad", "razoavel", "mais ou menos")):
        return 3
    if "muito dificil" in rn:
        return 2
    if "dificil" in rn:
        return 2
    return None


def _distribuicao(valores: list[str]) -> dict[str, dict[str, Any]]:
    total = len(valores)
    cont = Counter(valores)
    return {k: {"contagem": c, "pct": round(c / total, 4) if total else 0.0} for k, c in cont.most_common()}


def _agregar_pesquisa_turma(respostas: list[dict[str, Any]]) -> dict[str, Any]:
    if not respostas:
        return {
            "formato": "vazio",
            "respostas": 0,
            "csat_medio": None,
            "facilidade_sus_media": None,
            "top2_box_facilidade": None,
            "taxa_nao_consegui": None,
            "taxa_conclusao_declarada": None,
            "falhas_inesperadas": [],
        }

    # Detecta formato oficial do Google Forms ("Teste de Usabilidade – SinergIA") vs legado simples
    eh_forms = any(
        any(
            t in _norm(str(k))
            for t in (
                "quao facil",
                "agente testado",
                "deixou claro",
                "resolveu a tarefa",
                "tom da comunicacao",
            )
        )
        for r in respostas
        for k in r
    )
    if not eh_forms:
        csats_val = [x for r in respostas if (x := _para_float(r.get("csat"))) is not None]
        suss_val = [x for r in respostas if (x := _para_float(r.get("sus_facilidade"))) is not None]
        concluiu_ok = sum(
            1
            for r in respostas
            if str(r.get("concluiu") or "").strip().lower() in ("sim", "true", "1", "yes")
        )
        falhas_unicas: list[str] = []
        for r in respostas:
            txt = remover_dados_sensiveis(str(r.get("falhas") or "").strip())
            if txt and txt.lower() not in ("nenhuma", "nao", "não", "-", "n/a") and txt not in falhas_unicas:
                falhas_unicas.append(txt)
        return {
            "formato": "legado_simples",
            "respostas": len(respostas),
            "csat_medio": round(sum(csats_val) / len(csats_val), 2) if csats_val else None,
            "facilidade_sus_media": round(sum(suss_val) / len(suss_val), 2) if suss_val else None,
            "taxa_conclusao_declarada": round(concluiu_ok / len(respostas), 4),
            "falhas_inesperadas": falhas_unicas,
        }

    notas_q1: list[int] = []
    q1_opcoes: list[str] = []
    q2_clareza: list[str] = []
    q3_resolucao: list[str] = []
    q4_tom_lgpd: list[str] = []
    q5_adocao: list[str] = []
    agentes: list[str] = []
    matriculas: list[str] = []
    falhas_unicas_forms: list[str] = []

    for r in respostas:
        ag = _valor_coluna(r, "agente testado")
        if ag:
            agentes.append(ag)
        part = _valor_coluna(r, "participante")
        mat_match = re.search(r"\b10\d{3}\b", part or "")
        mat = mat_match.group(0) if mat_match else None
        if mat:
            matriculas.append(mat)

        v_q1 = _valor_coluna(r, "quao facil", "autonoma")
        if v_q1:
            q1_opcoes.append(v_q1)
            nota = _nota_facilidade(v_q1)
            if nota is not None:
                notas_q1.append(nota)

        v_q2 = _valor_coluna(r, "deixou claro", "estava acontecendo")
        if v_q2:
            q2_clareza.append(v_q2)

        v_q3 = _valor_coluna(r, "resolveu a tarefa", "uteis e confiaveis")
        if v_q3:
            q3_resolucao.append(v_q3)

        v_q4 = _valor_coluna(r, "tom da comunicacao", "tratamento dos dados")
        if v_q4:
            q4_tom_lgpd.append(v_q4)

        v_q5 = _valor_coluna(r, "usaria o sinergia", "dia a dia")
        if v_q5:
            q5_adocao.append(v_q5)

        v_q6 = _valor_coluna(r, "duvida, travamento", "atrito", "sugestao", "observacao")
        if v_q6:
            limpo = remover_dados_sensiveis(v_q6)
            if limpo.lower() not in ("nenhuma", "nao", "não", "-", "n/a", "sem observacoes"):
                rotulo = f"[{mat}] {limpo}" if mat else limpo
                if rotulo not in falhas_unicas_forms:
                    falhas_unicas_forms.append(rotulo)

    n_q1 = len(notas_q1)
    top2 = sum(1 for x in notas_q1 if x >= 4)
    nao_conseguiu = sum(1 for x in notas_q1 if x == 1)
    concluiu = sum(1 for x in notas_q1 if x >= 2)
    return {
        "formato": "google_forms_sinergia",
        "respostas": len(respostas),
        "participantes_identificados": len(set(matriculas)),
        "csat_medio": None,
        "facilidade_sus_media": round(sum(notas_q1) / n_q1, 2) if n_q1 else None,
        "top2_box_facilidade": round(top2 / n_q1, 4) if n_q1 else None,
        "taxa_nao_consegui": round(nao_conseguiu / n_q1, 4) if n_q1 else None,
        "taxa_conclusao_declarada": round(concluiu / n_q1, 4) if n_q1 else None,
        "agentes_testados": _distribuicao(agentes),
        "q1_facilidade": _distribuicao(q1_opcoes),
        "q2_clareza_status": _distribuicao(q2_clareza),
        "q3_resolucao": _distribuicao(q3_resolucao),
        "q4_tom_lgpd": _distribuicao(q4_tom_lgpd),
        "q5_adocao": _distribuicao(q5_adocao),
        "falhas_inesperadas": falhas_unicas_forms,
    }


def _para_float(valor: Any) -> float | None:
    if valor in (None, ""):
        return None
    try:
        return float(str(valor).replace(",", "."))
    except ValueError:
        return None


def _tem_fontes_a2(row: dict[str, Any]) -> bool:
    res = row.get("resultado")
    if isinstance(res, str):
        try:
            res = json.loads(res)
        except ValueError:
            res = {}
    if isinstance(res, dict):
        for s in res.get("saidas") or []:
            if s.get("fontes"):
                return True
    ids = row.get("ids_trechos")
    if isinstance(ids, str):
        try:
            ids = json.loads(ids)
        except ValueError:
            ids = []
    return bool(ids)


def carregar_postgres_somente_leitura(
    t_inicio: datetime,
    t_fim: datetime,
    *,
    database_url: str | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    url = database_url or os.environ.get("DATABASE_URL") or url_bd("a0_orquestrador")
    engine = create_engine(url, pool_pre_ping=True, future=True)
    params = {"ini": t_inicio, "fim": t_fim}

    with engine.connect() as con:
        con.execute(text("SET TRANSACTION READ ONLY"))
        chamadas = [
            dict(r)
            for r in con.execute(
                text(
                    """
                    SELECT funcao, modelo, falso, latencia_ms, tokens_total, custo_usd, custo_brl, erro
                    FROM orquestracao.chamada_llm
                    WHERE quando BETWEEN :ini AND :fim
                    ORDER BY id_chamada
                    """
                ),
                params,
            ).mappings()
        ]
        tarefas = [
            dict(r)
            for r in con.execute(
                text(
                    """
                    SELECT id_mensagem, acao, destino, status,
                           CASE WHEN respondida_em IS NOT NULL AND enviada_em IS NOT NULL
                                THEN EXTRACT(EPOCH FROM (respondida_em - enviada_em)) * 1000.0
                                ELSE NULL END AS duracao_ms
                    FROM orquestracao.tarefa_agente
                    WHERE enviada_em BETWEEN :ini AND :fim
                    ORDER BY enviada_em
                    """
                ),
                params,
            ).mappings()
        ]
        msgs_bot = [
            dict(r)
            for r in con.execute(
                text(
                    """
                    SELECT id_conversa,
                           autor,
                           COALESCE(jsonb_array_length(dados->'fontes'), 0) AS qtd_fontes,
                           (rastro::text LIKE '%"A2"%') AS tem_a2
                    FROM orquestracao.mensagem
                    WHERE autor <> 'PESSOA'
                      AND criada_em BETWEEN :ini AND :fim
                    ORDER BY id_mensagem
                    """
                ),
                params,
            ).mappings()
        ]
        con.rollback()
    return chamadas, tarefas, msgs_bot


def _normalizar_dt_utc(valor: Any) -> datetime | None:
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.astimezone(UTC) if valor.tzinfo else valor.replace(tzinfo=UTC)
    s = str(valor).strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    return dt.astimezone(UTC) if dt.tzinfo else dt.replace(tzinfo=UTC)


def carregar_sqlite_a2(caminho: Path, t_inicio: datetime, t_fim: datetime) -> list[dict[str, Any]]:
    if not caminho.exists():
        return []
    ini_utc = _normalizar_dt_utc(t_inicio)
    fim_utc = _normalizar_dt_utc(t_fim)
    con = sqlite3.connect(f"file:{caminho}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute(
            """
            SELECT criado_em, acao, pergunta, resposta, status, modo, base, ids_trechos, cobertura,
                   usou_llm, modelo, motivo, erro, telemetria, resultado
            FROM a2_interacao
            ORDER BY id
            """
        ).fetchall()
        filtradas: list[dict[str, Any]] = []
        for r in rows:
            dt = _normalizar_dt_utc(r["criado_em"])
            if dt is not None and ini_utc is not None and fim_utc is not None and ini_utc <= dt <= fim_utc:
                filtradas.append(dict(r))
        return filtradas
    finally:
        con.close()


def carregar_csv_pesquisa(caminho: Path) -> list[dict[str, Any]]:
    if not caminho.exists():
        return []
    with caminho.open("r", encoding="utf-8-sig", newline="") as fh:
        return [dict(r) for r in csv.DictReader(fh)]


def formatar_resumo_markdown(resumo: dict[str, Any]) -> str:
    """Formata o consolidado numérico e qualitativo do experimento em Markdown enxuto."""
    jan = resumo.get("janela") or {}
    llm_a0 = resumo.get("llm_a0") or {}
    tarefas = resumo.get("tarefas_agentes") or {}
    qual = resumo.get("qualidade_e_jornada") or {}
    pesq = resumo.get("pesquisa_turma") or {}
    ragas = resumo.get("ragas_exportado")

    linhas = [
        "# Resumo Consolidado do Experimento com a Turma — SinergIA 2",
        "",
        f"- **Janela analisada:** `{jan.get('inicio', '-')}` até `{jan.get('fim', '-')}`",
        f"- **Conversas ativas:** {qual.get('conversas_ativas', 0)} "
        f"(taxa conclusão proxy: {qual.get('taxa_conclusao_jornada_proxy', 0.0):.1%})",
        "",
        "## Desempenho por Agente e Orquestração",
        "",
        f"- **Tarefas totais:** {tarefas.get('total', 0)} | "
        f"**Sucesso geral:** {tarefas.get('taxa_sucesso_geral', 0.0):.1%} | "
        f"**Latência média / P95:** {tarefas.get('latencia_media_geral_ms', 0.0)} ms / {tarefas.get('latencia_p95_geral_ms', 0.0)} ms",
        "",
        "| Agente | Tarefas | OK | Erro | Sucesso | Média (ms) | P95 (ms) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for ag, d in sorted((tarefas.get("por_agente") or {}).items()):
        linhas.append(
            f"| {ag} | {d.get('total', 0)} | {d.get('ok', 0)} | {d.get('erro', 0)} | "
            f"{d.get('taxa_sucesso', 0.0):.1%} | {d.get('latencia_media_ms', 0.0)} | {d.get('latencia_p95_ms', 0.0)} |"
        )
    taxa_decl = pesq.get("taxa_conclusao_declarada")
    taxa_decl_str = f"{taxa_decl:.1%}" if taxa_decl is not None else "n/d"
    top2 = pesq.get("top2_box_facilidade")
    top2_str = f"{top2:.1%}" if top2 is not None else "n/d"
    nao_cons = pesq.get("taxa_nao_consegui")
    nao_cons_str = f"{nao_cons:.1%}" if nao_cons is not None else "n/d"
    linhas.extend(
        [
            "",
            "## LLM, Custos, Fallbacks e Citações",
            "",
            f"- **Chamadas LLM (A0):** {llm_a0.get('total_chamadas', 0)} "
            f"(saltos/erros: {llm_a0.get('chamadas_com_erro_ou_salto', 0)}) | "
            f"Tokens totais: {llm_a0.get('tokens_total', 0)}",
            f"- **Latência LLM (A0) média / P95:** {llm_a0.get('latencia_media_ms', 0.0)} ms / "
            f"{llm_a0.get('latencia_p95_ms', 0.0)} ms",
            f"- **Custo total:** US$ {llm_a0.get('custo_usd_total', 0.0):.6f} / "
            f"R$ {llm_a0.get('custo_brl_total', 0.0):.6f} "
            f"(médio/interação: US$ {llm_a0.get('custo_medio_por_interacao_usd', 0.0):.6f})",
            f"- **Distribuição de modelos (A0):** `{json.dumps(llm_a0.get('distribuicao_modelos') or {}, ensure_ascii=False)}`",
            f"- **Citações válidas (A0 / A2):** {qual.get('taxa_citacao_valida_a0', 0.0):.1%} / "
            f"{qual.get('taxa_citacao_valida_a2', 0.0):.1%} ({qual.get('total_interacoes_a2', 0)} interações A2)",
            f"- **Taxa extrativa (A2):** {qual.get('taxa_modo_extrativo_a2', 0.0):.1%} | "
            f"**Taxa fallback de modelo:** {qual.get('taxa_fallback_modelo', 0.0):.1%} "
            f"({qual.get('eventos_fallback_modelo', 0)} eventos)",
            "",
            "## Avaliação da Turma (Etapa 6)",
            "",
            f"- **Respostas coletadas ({pesq.get('formato', 'n/d')}):** {pesq.get('respostas', 0)}",
            f"- **CSAT médio (1–5):** {pesq.get('csat_medio') if pesq.get('csat_medio') is not None else 'n/d'}",
            f"- **Facilidade / autonomia média (1–5):** {pesq.get('facilidade_sus_media') if pesq.get('facilidade_sus_media') is not None else 'n/d'}",
            f"- **Top-2 Box Facilidade (Muito fácil + Fácil):** {top2_str}",
            f"- **Taxa Não consegui concluir:** {nao_cons_str}",
            f"- **Conclusão declarada:** {taxa_decl_str}",
        ]
    )
    for titulo_q, chave_q in (
        ("Q2 — Clareza de status/explicabilidade", "q2_clareza_status"),
        ("Q3 — Resolução e confiabilidade", "q3_resolucao"),
        ("Q4 — Tom e segurança LGPD", "q4_tom_lgpd"),
        ("Q5 — Intenção de uso no dia a dia", "q5_adocao"),
    ):
        dist = pesq.get(chave_q) or {}
        if dist:
            resumo_q = "; ".join(f"{op}: {d['contagem']} ({d['pct']:.1%})" for op, d in dist.items())
            linhas.append(f"- **{titulo_q}:** {resumo_q}")
    falhas = pesq.get("falhas_inesperadas") or []
    linhas.append("- **Falhas inesperadas relatadas:** " + ("; ".join(falhas) if falhas else "nenhuma"))
    if ragas:
        linhas.extend(
            [
                "",
                "## Exportação RAGAS Offline",
                "",
                f"- **Arquivo:** `{ragas.get('arquivo')}` ({ragas.get('registros', 0)} registros)",
            ]
        )
    return "\n".join(linhas) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Consolida médias do experimento da turma e exporta RAGAS JSONL."
    )
    parser.add_argument("--inicio", required=True, help="Início ISO-8601 (ex: 2026-12-11T16:30:00-03:00)")
    parser.add_argument("--fim", required=True, help="Fim ISO-8601 (ex: 2026-12-11T19:00:00-03:00)")
    parser.add_argument("--database-url", default=None, help="URL Postgres opcional (somente leitura).")
    parser.add_argument("--a2-sqlite", default=None, help="Caminho opcional para api_a0/interacoes SQLite.")
    parser.add_argument("--csv-pesquisa", default=None, help="CSV opcional com respostas da Etapa 6.")
    parser.add_argument("--ragas-saida", default=None, help="Arquivo .jsonl de saída para RAGAS offline.")
    parser.add_argument("--resumo-json", default=None, help="Arquivo .json de saída do resumo consolidado.")
    parser.add_argument("--resumo-md", default=None, help="Arquivo .md de saída com o resumo legível.")
    args = parser.parse_args(argv)

    t_ini = datetime.fromisoformat(args.inicio)
    t_fim = datetime.fromisoformat(args.fim)

    chamadas, tarefas, msgs = carregar_postgres_somente_leitura(t_ini, t_fim, database_url=args.database_url)
    interacoes_a2 = carregar_sqlite_a2(Path(args.a2_sqlite), t_ini, t_fim) if args.a2_sqlite else []
    pesquisa = carregar_csv_pesquisa(Path(args.csv_pesquisa)) if args.csv_pesquisa else []

    resumo = calcular_metricas(
        chamadas_llm=chamadas,
        tarefas=tarefas,
        mensagens_bot=msgs,
        interacoes_a2=interacoes_a2,
        respostas_pesquisa=pesquisa,
    )
    resumo["janela"] = {"inicio": t_ini.isoformat(), "fim": t_fim.isoformat()}

    if args.ragas_saida:
        registros = construir_registros_ragas(interacoes_a2)
        qtd = exportar_ragas_jsonl(registros, Path(args.ragas_saida))
        resumo["ragas_exportado"] = {"arquivo": str(args.ragas_saida), "registros": qtd}

    texto_json = json.dumps(resumo, ensure_ascii=False, indent=2)
    if args.resumo_json:
        Path(args.resumo_json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.resumo_json).write_text(texto_json, encoding="utf-8")
    if args.resumo_md:
        Path(args.resumo_md).parent.mkdir(parents=True, exist_ok=True)
        Path(args.resumo_md).write_text(formatar_resumo_markdown(resumo), encoding="utf-8")
    print(texto_json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
