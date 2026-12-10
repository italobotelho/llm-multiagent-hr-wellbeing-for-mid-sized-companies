# Benchmark Real — Agente A2 (MiniLM-L12-v2 + Groq API)

- **Data de execução:** 2026-12-09 14:42:02 -0300
- **Modelo LLM:** `openai/gpt-oss-120b` | **Embeddings:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384d CPU)

## 1. Recuperação Hold-Out Inédita (`tests/holdout_rag_28.json`, 0 vazamentos)

| Configuração | Escopo / Fora | Precision@3 | Recall@1 | Recall@3 | MRR | nDCG@3 | Acerto Base | Vazamentos |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `HashingEmbedder` + BM25 (offline) | 24 / 4/4 | 34.7% | 62.5% | 66.7% | 0.646 | 0.533 | 87.5% | 0 |
| **`MiniLM-L12-v2` + BM25 (real)** | 24 / 4/4 | **41.7%** | **66.7%** | **83.3%** | **0.743** | **0.624** | **87.5%** | 0 |

## 2. Geração Ponta a Ponta com Groq Real (`holdout_rag_28.json`, 28 consultas)

- **Distribuição de modos (`telemetria.modo`):** `{'llm': 15, 'extrativo': 9, 'fora_escopo': 4}`
- **Fora de escopo tratados adequadamente:** `4/4`
- **Fundamentação lexical (respostas LLM):** média `71.2%` | `>= 60%`: `9/13` (amostras em escopo avaliadas: `24`)
- **Equidade contrafactual PT-BR (gênero e regionalismo com Groq real):** `4/4` pares com base consistente
- **Guardrails determinísticos sem LLM (crise / injection):** crise_ok=`True`, injection_ok=`True`
- **Latência E2E (36 execuções combinadas):** p50 `12337 ms` | p95 `20125 ms`

## 3. Ocorrências no Hold-Out E2E
- `H05` (Trabalhar no turno da madrugada dá direito a acréscimo salarial?): status `PRECISA_HUMANO`
- `H22` (As queixas médicas informadas ao ambulatório podem ser divulgadas para a liderança do setor?): status `PRECISA_HUMANO`
