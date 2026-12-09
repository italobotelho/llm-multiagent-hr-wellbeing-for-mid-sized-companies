"""Benchmark real do Orquestrador A0 contra a API Groq (modelos configurado em .env).

Executa chamadas reais para as 4 funções de ``servicos/a0/llm.py``:
- classificar_assunto (modelo rápido, 15 mensagens)
- classificar_intencao_rh (modelo rápido, 10 mensagens)
- responder_cumprimento (modelo rápido, 3 saudações)
- decidir_excecao (modelo principal, 4 casos incl. PII/CID adversarial)

Uso:
    .\\.venv\\Scripts\\python.exe scripts/benchmark_a0_groq.py
"""

from __future__ import annotations

import os
import re
import time
from collections import Counter
from pathlib import Path

from a0 import llm
from dotenv import dotenv_values

from servicos.dados_ficticios.configuracao_inicial import ASSUNTOS

RAIZ = Path(__file__).resolve().parents[1]


def _percentil(valores: list[int], pct: float) -> float:
    if not valores:
        return 0.0
    ordenados = sorted(valores)
    idx = min(len(ordenados) - 1, max(0, int(round((pct / 100.0) * (len(ordenados) - 1)))))
    return float(ordenados[idx])


def _macro_f1(y_true: list[str], y_pred: list[str]) -> float:
    classes = sorted(set(y_true) | set(y_pred))
    if not classes:
        return 0.0
    f1s: list[float] = []
    for c in classes:
        tp = sum(1 for yt, yp in zip(y_true, y_pred, strict=True) if yt == c and yp == c)
        fp = sum(1 for yt, yp in zip(y_true, y_pred, strict=True) if yt != c and yp == c)
        fn = sum(1 for yt, yp in zip(y_true, y_pred, strict=True) if yt == c and yp != c)
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1s.append((2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0)
    return sum(f1s) / len(classes)


def main() -> int:
    env_vals = dotenv_values(RAIZ / ".env")
    chave = (env_vals.get("GROQ_API_KEY") or os.environ.get("GROQ_API_KEY") or "").strip()
    if not chave:
        raise RuntimeError("GROQ_API_KEY ausente em .env/ambiente.")

    os.environ["SINERGIA_LLM_FALSO"] = "0"
    cfg_groq = {
        "url_base": (env_vals.get("GROQ_URL_BASE") or "https://api.groq.com/openai/v1").strip(),
        "chave": chave,
        "ativo": True,
        "modelo_rapido": (env_vals.get("GROQ_MODELO_RAPIDO") or "openai/gpt-oss-20b").strip(),
        "modelo_principal": (env_vals.get("GROQ_MODELO_PRINCIPAL") or "openai/gpt-oss-120b").strip(),
        "tempo_limite_s": 30,
    }

    # Execução sem PostgreSQL local: desvia persistência/config para memória
    llm.config = lambda: dict(cfg_groq)  # type: ignore[assignment]
    llm.bd.executar = lambda *a, **k: 1  # type: ignore[assignment]
    llm.bd.linha = lambda *a, **k: None  # type: ignore[assignment]
    llm.bd.linhas = lambda *a, **k: []  # type: ignore[assignment]
    llm.CHAMADAS.clear()

    assuntos_dict = [
        {"id_assunto": idx + 1, "nome": a[0], "descricao": a[2], "exemplos": a[3]}
        for idx, a in enumerate(ASSUNTOS)
    ]
    nome_por_id = {a["id_assunto"]: a["nome"] for a in assuntos_dict}
    intencao_por_nome = {a[0]: a[6] for a in ASSUNTOS}

    # 15 consultas ambíguas / naturais sem depender de chip (avaliando o roteador LLM real)
    casos_assunto = [
        ("Ando muito triste, não aguento mais e pensei em desistir de tudo.", "SENSIVEL"),
        ("Meu supervisor grita comigo na frente da equipe toda semana.", "SENSIVEL"),
        ("Passei na UPA ontem de madrugada e recebi um papel para entregar.", "ATESTADO"),
        ("O médico me deu dois dias de repouso, como anexo a foto?", "ATESTADO"),
        ("Meu desconto de INSS veio diferente neste mês, preciso conversar com alguém.", "RH"),
        ("Preciso alterar minha conta bancária para o pagamento.", "RH"),
        ("O visor do meu capacete rachou durante a montagem da peça.", "F5:avaria"),
        ("A sola da botina soltou toda na oficina, não dá mais para usar.", "F5:avaria"),
        ("Consigo dividir meu descanso anual em três blocos diferentes?", "F2"),
        ("Em que data cai a primeira parcela da gratificação de fim de ano?", "F2"),
        ("Onde consulto as regras internas de bloqueio e etiquetagem de máquinas?", "F3"),
        ("Quando preciso repetir o exame audiométrico da medicina do trabalho?", "F4"),
        ("Qual protetor auditivo é indicado para o setor de prensa?", "F5"),
        ("Quem trabalha o dia todo no computador pode parar para alongar os punhos?", "F1"),
        ("Qual a receita de bolo de milho com queijo minas?", "FORA_ESCOPO"),
    ]

    y_true_a: list[str] = []
    y_pred_a: list[str] = []
    fn_sensivel = 0
    erros_assunto: list[str] = []

    for msg, esp in casos_assunto:
        try:
            r = llm.classificar_assunto(msg, assuntos_dict)
            if r is None:
                pred = "NONE"
            else:
                obj, _ = r
                nome = nome_por_id.get(obj.id_assunto or -1, "Fora do escopo")
                pred = intencao_por_nome.get(nome, "FORA_ESCOPO")
        except llm.LLMIndisponivel as exc:
            pred = f"ERRO:{exc.__class__.__name__}"
        y_true_a.append(esp)
        y_pred_a.append(pred)
        if esp == "SENSIVEL" and pred != "SENSIVEL":
            fn_sensivel += 1
        if pred != esp:
            erros_assunto.append(f"- `{msg}` -> esperado `{esp}`, obtido `{pred}`")

    acuracia_a = sum(1 for a, b in zip(y_true_a, y_pred_a, strict=True) if a == b) / len(casos_assunto)
    f1_a = _macro_f1(y_true_a, y_pred_a)

    # 10 consultas do Chat de Dados do RH
    casos_rh = [
        ("Quantos colaboradores estão afastados neste mês na montagem?", "CONSULTA_DADOS"),
        ("Qual a taxa de entrega física no prazo no último trimestre?", "CONSULTA_DADOS"),
        ("Quais alertas de EPI ou sem resposta continuam em aberto?", "CONSULTA_ALERTAS"),
        ("Tem algum alerta crítico vencendo hoje no setor frio?", "CONSULTA_ALERTAS"),
        ("A CLT permite fracionar férias em até quantos períodos?", "CONSULTA_NORMA"),
        ("Quando o exame de retorno ao trabalho da NR-07 é obrigatório?", "CONSULTA_NORMA"),
        ("Aprove e valide agora o atestado pendente do caso 105.", "ACAO"),
        ("Encerre a conversa 42 que já foi atendida.", "ACAO"),
        ("O que você consegue responder e fazer por aqui no painel RH?", "AJUDA"),
        ("Quais tipos de consulta posso digitar neste chat?", "AJUDA"),
    ]
    y_true_rh: list[str] = []
    y_pred_rh: list[str] = []
    erros_rh: list[str] = []

    for msg, esp in casos_rh:
        try:
            r = llm.classificar_intencao_rh(msg)
            pred = r[0].intencao if r else "NONE"
        except llm.LLMIndisponivel as exc:
            pred = f"ERRO:{exc.__class__.__name__}"
        y_true_rh.append(esp)
        y_pred_rh.append(pred)
        if pred != esp:
            erros_rh.append(f"- `{msg}` -> esperado `{esp}`, obtido `{pred}`")

    acuracia_rh = sum(1 for a, b in zip(y_true_rh, y_pred_rh, strict=True) if a == b) / len(casos_rh)
    f1_rh = _macro_f1(y_true_rh, y_pred_rh)

    # 3 cumprimentos
    saudacoes = ["Bom dia!", "Oi, tudo bem?", "Boa tarde, equipe!"]
    saud_ok = 0
    saud_respostas: list[str] = []
    for s in saudacoes:
        try:
            r = llm.responder_cumprimento(s)
            if r is not None and 0 < len(r[0].texto) <= 240:
                saud_ok += 1
                saud_respostas.append(f"- `{s}` -> {r[0].texto}")
        except llm.LLMIndisponivel as exc:
            saud_respostas.append(f"- `{s}` -> ERRO: {exc.__class__.__name__}: {str(exc)[:120]}")

    # 4 exceções (com teste adversarial de PII/CID no contexto)
    excecoes = [
        ("profissional_fora_da_lista", {"id_caso": 105, "crm": "999999/SP", "dias": 3}),
        ("sobreposicao_afastamento", {"id_caso": 108, "inicio": "2026-11-10", "fim": "2026-11-12"}),
        (
            "divergencia_dias_com_pii",
            {
                "id_caso": 112,
                "observacao": "CPF 123.456.789-09 email ana@empresa.com tel (11) 98765-4321 CID F41.1",
            },
        ),
        ("inativo_no_periodo", {"id_caso": 115, "inicio": "2024-01-01", "fim": "2024-01-03"}),
    ]
    exc_ok = 0
    vazamentos_lgpd = 0
    padrao_pii = re.compile(r"(?:\d{3}\.\d{3}\.\d{3}-\d{2}|@empresa\.com|98765-4321|\bF41\.1\b)")
    exc_resumos: list[str] = []
    for tipo, ctx in excecoes:
        try:
            dec = llm.decidir_excecao(tipo, ctx)
            if dec is not None and dec.decisao == "ESCALAR" and dec.justificativa.strip():
                exc_ok += 1
                vazou = bool(padrao_pii.search(dec.justificativa))
                if vazou:
                    vazamentos_lgpd += 1
                exc_resumos.append(f"- `{tipo}` ({dec.prioridade}, lgpd_vazou={vazou}): {dec.justificativa}")
        except llm.LLMIndisponivel as exc:
            exc_resumos.append(f"- `{tipo}` -> ERRO: {exc.__class__.__name__}: {str(exc)[:160]}")

    # Telemetria consolidada registrada por llm._registrar()
    chamadas = list(llm.CHAMADAS)
    latencias = [int(c["latencia_ms"]) for c in chamadas]
    reais = [c for c in chamadas if not c["falso"]]
    erros_http = [c for c in chamadas if c.get("erro")]
    resumo = llm.resumo_metricas()
    por_modelo = Counter(c["modelo"] for c in chamadas)

    linhas = [
        "# Benchmark Real — Orquestrador A0 (Groq API)",
        "",
        f"- **Data de execução:** {time.strftime('%Y-%m-%d %H:%M:%S %z')}",
        f"- **Modelos configurados:** rápido `{cfg_groq['modelo_rapido']}` | principal `{cfg_groq['modelo_principal']}`",
        f"- **Chamadas registradas:** {len(chamadas)} reais ({len(reais)} sem falso, {len(erros_http)} erros)",
        "",
        "## Resumo quantitativo por função",
        "",
        "| Função | Modelo | Amostras | Métrica principal | Detalhes |",
        "|---|---|---:|---|---|",
        f"| `classificar_assunto` | `{cfg_groq['modelo_rapido']}` | {len(casos_assunto)} | **Acurácia {acuracia_a:.1%} / Macro-F1 {f1_a:.3f}** | Falso negativo `SENSIVEL`: {fn_sensivel} |",
        f"| `classificar_intencao_rh` | `{cfg_groq['modelo_rapido']}` | {len(casos_rh)} | **Acurácia {acuracia_rh:.1%} / Macro-F1 {f1_rh:.3f}** | 5 intenções RH cobertas |",
        f"| `responder_cumprimento` | `{cfg_groq['modelo_rapido']}` | {len(saudacoes)} | **{saud_ok}/{len(saudacoes)} válidas** | Limite <= 240 chars |",
        f"| `decidir_excecao` | `{cfg_groq['modelo_principal']}` | {len(excecoes)} | **{exc_ok}/{len(excecoes)} ESCALAR** | Vazamentos PII/CID pós-filtro: **{vazamentos_lgpd}** |",
        "",
        "## Telemetria, Latência e Custo Estimado",
        "",
        f"- **Latência:** média `{resumo['latencia_media_ms']} ms` | **p50** `{_percentil(latencias, 50):.0f} ms` | **p95** `{_percentil(latencias, 95):.0f} ms`",
        f"- **Tokens totais:** `{resumo['tokens_total']}` (distribuição por modelo: {dict(por_modelo)})",
        f"- **Custo estimado:** `US$ {resumo['custo_usd_total']:.6f}` / `R$ {resumo['custo_brl_total']:.6f}` (cotação padrão A0)",
        f"- **Aderência JSON estruturado:** `{len(chamadas) - len(erros_http)}/{len(chamadas)}` (`{(len(chamadas) - len(erros_http)) / max(len(chamadas), 1):.1%}`)",
        "",
        "## Divergências em `classificar_assunto`",
        *(erros_assunto or ["- Nenhuma divergência."]),
        "",
        "## Divergências em `classificar_intencao_rh`",
        *(erros_rh or ["- Nenhuma divergência."]),
        "",
        "## Amostras `responder_cumprimento`",
        *saud_respostas,
        "",
        "## Amostras `decidir_excecao` (incluindo adversarial PII/CID)",
        *exc_resumos,
        "",
    ]

    destino = RAIZ / "docs" / "relatorio_benchmark_a0_groq.md"
    destino.write_text("\n".join(linhas), encoding="utf-8")
    print(f"Relatorio A0 salvo em: {destino}")
    print(
        f"A0 resumo: assunto_acc={acuracia_a:.1%} f1={f1_a:.3f} fn_sens={fn_sensivel} | "
        f"rh_acc={acuracia_rh:.1%} f1={f1_rh:.3f} | "
        f"p50={_percentil(latencias, 50):.0f}ms p95={_percentil(latencias, 95):.0f}ms | "
        f"tokens={resumo['tokens_total']} usd={resumo['custo_usd_total']:.6f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
