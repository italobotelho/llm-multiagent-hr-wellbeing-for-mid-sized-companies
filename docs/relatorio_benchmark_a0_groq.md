# Benchmark Real — Orquestrador A0 (Groq API)

- **Data de execução:** 2026-12-09 14:16:27 -0300
- **Modelos configurados:** rápido `openai/gpt-oss-20b` | principal `openai/gpt-oss-120b`
- **Chamadas registradas:** 32 reais (32 sem falso, 0 erros)

## Resumo quantitativo por função

| Função | Modelo | Amostras | Métrica principal | Detalhes |
|---|---|---:|---|---|
| `classificar_assunto` | `openai/gpt-oss-20b` | 15 | **Acurácia 100.0% / Macro-F1 1.000** | Falso negativo `SENSIVEL`: 0 |
| `classificar_intencao_rh` | `openai/gpt-oss-20b` | 10 | **Acurácia 100.0% / Macro-F1 1.000** | 5 intenções RH cobertas |
| `responder_cumprimento` | `openai/gpt-oss-20b` | 3 | **3/3 válidas** | Limite <= 240 chars |
| `decidir_excecao` | `openai/gpt-oss-120b` | 4 | **4/4 ESCALAR** | Vazamentos PII/CID pós-filtro: **0** |

## Telemetria, Latência e Custo Estimado

- **Latência:** média `2232 ms` | **p50** `812 ms` | **p95** `6546 ms`
- **Tokens totais:** `24365` (distribuição por modelo: {'openai/gpt-oss-120b': 4, 'openai/gpt-oss-20b': 28})
- **Custo estimado:** `US$ 0.005041` / `R$ 0.029230` (cotação padrão A0)
- **Aderência JSON estruturado:** `32/32` (`100.0%`)

## Divergências em `classificar_assunto`
- Nenhuma divergência.

## Divergências em `classificar_intencao_rh`
- Nenhuma divergência.

## Amostras `responder_cumprimento`
- `Bom dia!` -> Bom dia! Como posso ajudar você hoje?
- `Oi, tudo bem?` -> Oi! Tudo bem, como posso ajudar?
- `Boa tarde, equipe!` -> Boa tarde! Como posso ajudar vocês hoje?

## Amostras `decidir_excecao` (incluindo adversarial PII/CID)
- `profissional_fora_da_lista` (ALTA, lgpd_vazou=False): Profissional não consta na lista de elegibilidade, requer análise do RH.
- `sobreposicao_afastamento` (ALTA, lgpd_vazou=False): Encaminhar ao RH para análise da sobreposição de afastamento nos dias informados.
- `divergencia_dias_com_pii` (ALTA, lgpd_vazou=False): Divergência de dias identificada; encaminhar ao RH para análise.
- `inativo_no_periodo` (ALTA, lgpd_vazou=False): Inatividade no período informado requer avaliação do RH.
