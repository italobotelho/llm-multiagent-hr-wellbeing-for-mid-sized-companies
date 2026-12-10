# Relatório de Análise Comparativa de Branches — SinergIA 2

**Repositório:** `llm-multiagent-hr-wellbeing-for-mid-sized-companies` (branch integrada `integracao/v4.2`)  
**Linhas comparadas:** `main` (`42a048c`, merge de `upstream/main` @ `adb4bb9`) × `origin/feat/auditoria-p0-p1-groq-v41` (`69c3bb4`)  
**Merge-base:** `9d64fc0` (`Import Sinergia HR multi-agent system`, 27/11/2026)  
**Data da auditoria:** 10/12/2026

---

## 1. Resumo Executivo

**Recomendação: realizar merge da `origin/feat/auditoria-p0-p1-groq-v41` sobre `main` (via PR/branch de integração, preservando o histórico dos dois ramos), seguido de `ruff format` nos 13 arquivos herdados da `main` e correção pontual de 3 inconsistências detectadas em laboratório.** A hipótese inicial foi confirmada com evidências de execução em Docker: a `feat` está claramente à frente em **segurança e LGPD** (Bearer em `POST /executar` e remoção de `X-Sinergia-Cid-*`, contenção `ContextVar` no OCR, regex PII/CID no A0/A1, pós-filtro em `decidir_excecao`), **corretude funcional e de banco** (alinhamento SQL do A2, `DATABASE_URL` ativo, `RAG_EXIGIR_APROVACAO=1`, migração `0010` idempotente, `orquestracao.chamada_llm`, turno noturno sexta→sábado e `"13º"`), **testes** (*hold-out* de 28 perguntas + contrafactuais PT-BR), **CI** (GitHub Actions + `ruff format`) e **documentação v4.1**. Por sua vez, `main` traz exclusivamente a camada transversal e opcional de **observabilidade AgentOps** (`pacotes/sinergia_observabilidade`, Langfuse 4.94, Prometheus 3.16, Grafana 13.0, cAdvisor 0.61) e correções documentais da **v3.5** (`docs/BANCO.md`, `ROTEIRO_DE_TESTE.md`, `AGENTES_SIMULADOS.md`). No laboratório `sinergia_lab_merge`, ambas as linhas coexistiram com **100% de compatibilidade** (`91 passed` em unitários, `77` no A1, `116` no A2, traces distribuídas no Langfuse sem PII, métricas no Prometheus e `orquestracao.chamada_llm` no PostgreSQL).

---

## 2. Inventário e Diff Estrutural

### 2.1 Topologia Git confirmada

| Referência | Hash | Descrição |
|---|---|---|
| `main` / `origin/main` | `42a048c` | `Merge remote-tracking branch 'upstream/main'` (10/12/2026) |
| `upstream/main` | `adb4bb9` | `Integra observabilidade do Sinergia com Grafana e Langfuse` (09/12/2026) |
| `origin/feat/auditoria-p0-p1-groq-v41` | `69c3bb4` | `style: padronizar formatacao do repositorio com ruff format` (09/12/2026) |
| `merge-base` | `9d64fc0` | `Import Sinergia HR multi-agent system` (27/11/2026) |
| Contagem exclusiva (`git rev-list --left-right --count`) | **3** (`main`) / **12** (`feat`) | Commits exclusivos: `042f538`, `adb4bb9`, `42a048c` (`main`); `c082b60`..`69c3bb4` (`feat`) |

### 2.2 Diff simétrico agrupado por área (`git diff --numstat`)

| Área | `main...feat` (mudanças da feature) | `feat...main` (mudanças da `main`) |
|---|---|---|
| `servicos/a0` | 36 arquivos (+3.789 / -1.005) | 9 arquivos (+113 / -8) |
| `servicos/dados_ficticios` | 6 arquivos (+2.085 / -512) | — |
| `servicos/db_init` | 3 arquivos (+40 / -9) | — |
| `agentes_sim/core` | 6 arquivos (+278 / -89) | 2 arquivos (+35 / -8) |
| `agentes_sim/A1-sinergia` | 35 arquivos (+1.889 / -1.459) | 2 arquivos (+11 / -1) |
| `agentes_sim/A2-sinergia` | 45 arquivos (+2.670 / -901) | 2 arquivos (+40 / -0) |
| `pacotes/sinergia_comum` | 4 arquivos (+28 / -6) | — |
| `pacotes/sinergia_contratos` | 4 arquivos (+177 / -46) | — |
| `pacotes/sinergia_observabilidade` | — | 6 arquivos (+1.024 / -0) |
| `db/` | 2 arquivos (+28 / -2) | — |
| `docker_compose_make` | — | 7 arquivos (+365 / -5) |
| `observabilidade/` | — | 32 arquivos (+8.423 / -0) |
| `testes/` | 14 arquivos (+938 / -282) | 3 arquivos (+407 / -0) |
| `scripts/` | 6 arquivos (+666 / -47) | — |
| `.github/` | 1 arquivo (+49 / -0) | — |
| `docs_e_manuais` | 6 arquivos (+86 / -12) | 34 arquivos (+3.306 / -29) |
| `raiz_deps_env` | 3 arquivos (+3 / -66) | 2 arquivos (+202 / -3) |
| **TOTAL** | **171 arquivos (+12.726 / -4.436)** | **99 arquivos (+13.926 / -54)** |

*(Nota: grande parte do volume de linhas alteradas na feature em `A1-sinergia`, `A2-sinergia` e `servicos/*` decorre também do commit `69c3bb4`, que aplicou `ruff format` em todo o repositório.)*

### 2.3 Migrações, variáveis de ambiente, Compose e portas

- **Migrações (`db/migracoes/`):**
  - `main` possui `0001_schemas.sql` a `0009_a1_vinculos_historicos.sql` (nenhuma migração nova após `9d64fc0`).
  - `feat` adiciona [`db/migracoes/0010_metricas_llm_e_a2.sql`](../../db/migracoes/0010_metricas_llm_e_a2.sql#L1-L25), totalmente idempotente (`CREATE TABLE IF NOT EXISTS orquestracao.chamada_llm`, `CREATE INDEX IF NOT EXISTS`, `DROP TRIGGER IF EXISTS ... CREATE TRIGGER chamada_llm_so_insercao`, `ALTER TABLE apoio.solicitacao_epi ADD COLUMN IF NOT EXISTS origem_id_mensagem text UNIQUE`), e atualiza [`db/permissoes.sql`](../../db/permissoes.sql#L30-L54) (`REVOKE UPDATE, DELETE ON ... orquestracao.chamada_llm` para `a0_orquestrador`; `GRANT USAGE ON SCHEMA ... afastamento` e `GRANT SELECT (id_atestado, id_colaborador, inicio, fim, situacao_validacao) ON afastamento.atestado TO a2_bem_estar`). **Sem conflito de numeração.**
- **Variáveis de ambiente:**
  - `.env.example` na `feat`: adiciona `SINERGIA_USD_BRL=5.80` ([`.env.example`](../../.env.example#L33-L34)).
  - `agentes_sim/.env.example` na `feat`: adiciona `RAG_EXIGIR_APROVACAO=1`, `# DATABASE_URL=...` e `# A1_API_TOKEN=` ([`agentes_sim/.env.example`](../../agentes_sim/.env.example#L14-L18)).
  - `observabilidade/.env.example` e `observabilidade/instrumentacao.env.example` na `main`: variáveis opcionais para Langfuse/Prometheus/Grafana (`OBS_METRICAS`, `OBS_PORTA_METRICAS=9464`, `OBS_LANGFUSE`, `LANGFUSE_*`, `GRAFANA_ADMIN_SENHA`, `PROMETHEUS_PORTA`, `OBS_SAL_PSEUDONIMO`).
- **Docker Compose e portas:**
  - Núcleo [`docker-compose.yml`](../../docker-compose.yml#L8-L10): `main` acrescenta apenas `env_file` opcional (`observabilidade/.env.instrumentacao`, `required: false`). Sem troca de portas no núcleo (`5432`, `8000`, `8025`, `1025`, `8080`).
  - Agentes [`agentes_sim/docker-compose.yml`](../../agentes_sim/docker-compose.yml#L17-L115): `main` passa o build do `a2-sinergia` para `context: ..` + `Dockerfile.integracao` (injetando `sinergia_observabilidade` com `pip freeze` + `servir`), adiciona `env_file` opcional e `OBS_SERVICO`; `feat` adiciona `DATABASE_URL` (`a2_bem_estar`) e `RAG_EXIGIR_APROVACAO=${RAG_EXIGIR_APROVACAO:-1}` em `a2-sinergia`.
  - Observabilidade [`observabilidade/docker-compose.yml`](../../observabilidade/docker-compose.yml#L1-L249): projeto separado `sinergia2-obs` publicando somente em `127.0.0.1` (`3000` Langfuse, `3001` Grafana, `9090` Prometheus), coletando métricas na porta interna `9464` via rede externa `sinergia2-rede`.

---

## 3. Análise de Conflitos (Sintáticos e Semânticos)

### 3.1 Os 7 conflitos sintáticos (`git merge-tree --write-tree`)

| # | Arquivo | Natureza do conflito (`main` vs `feat`) | Resolução recomendada |
|---|---|---|---|
| 1 | `agentes_sim/agente_sim/servidor.py` | `main` adicionou `obs.continuar_trace` / `obs.operacao` / `cabecalhos_rastreamento()` em [`enviar_resultado()`](../../agentes_sim/agente_sim/servidor.py#L230-L240); `feat` apenas reformatou com `ruff format`. | Manter o bloco `obs` da `main` formatado segundo `ruff format`. |
| 2 | `servicos/a0/agentes/cliente.py` | `main` envolveu `despachar` com `_despachar`, `_classificar`, spans `obs.operacao`, `obs.tarefa_em_andamento` e `traceparent` ([`cliente.py`](../../servicos/a0/agentes/cliente.py#L62-L127)); `feat` apenas reformatou `despachar` e `cli.post`. | Manter a instrumentação da `main` formatada segundo `ruff format`. |
| 3 | `servicos/a0/grafo/conversa.py` | `main` envolveu `_grafo.invoke` em `conversar()` com `_rastrear()` e `_status_final()` ([`conversa.py`](../../servicos/a0/grafo/conversa.py#L421-L427)); `feat` apenas reformatou. | Manter `_rastrear` + `_status_final` da `main` com `ruff format`. |
| 4 | `servicos/a0/web/visual.py` | `main` adicionou `("Monitoramento", "/admin/monitoramento", "grafico")` ao `MENU["ADMIN"]` ([`visual.py`](../../servicos/a0/web/visual.py#L39)); `feat` reformatou `MENU`, `PERFIL_NOME`, `INICIO`. | Manter o item `"Monitoramento"` na `MENU["ADMIN"]` com a formatação da `feat`. |
| 5 | `README.md` | `main` (v3.5) descreve composição integrada + perfis `retorno-a1`/`retorno-a2`; `feat` (v4.1) adiciona seção Segurança/Telemetria/CI e nota `RAG_EXIGIR_APROVACAO=0`. | Consolidar ambos + links de `tools-agent-ops.md` e `manual-de-uso/` (ver `PROPOSTA_ATUALIZACAO_DOCS.diff` *(já aplicado e descartável na Fase E)*). |
| 6 | `docs/ARQUITETURA.md` | `main` (v3.5) lista `A2` sem `DATABASE_URL`, `expose` e perfis opcionais; `feat` (v4.1) atualiza `A2` com `a2_bem_estar` e hardening LGPD P0/P1. | Consolidar diagrama/tabela com `a2_bem_estar` ativo, `RAG_EXIGIR_APROVACAO=1`, pilha opcional `sinergia2-obs` e hardening v4.1. |
| 7 | `CHANGELOG.md` | `main` adiciona `AgentOps, etapa 1 (2026-12-07)`; `feat` adiciona `Fase 10 (2026-12-09)`. | Manter ambas as seções em ordem cronológica reversa (`Fase 10` em 2026-12-09 acima de `AgentOps` em 2026-12-07). |

### 3.2 Conflitos semânticos, regressões e defeitos descobertos na auditoria

1. **Auto-merge de `agentes_sim/docker-compose.yml` (compatível, validar no merge):** O git mesclou automaticamente sem conflito: manteve `Dockerfile.integracao` (`context: ..`), `env_file: ../observabilidade/.env.instrumentacao` e `OBS_SERVICO` da `main` **junto** com `DATABASE_URL` (`a2_bem_estar`) e `RAG_EXIGIR_APROVACAO` da `feat`. Validado com sucesso em `sinergia_lab_merge`.
2. **Adaptadores de observabilidade (`pacotes/sinergia_observabilidade/adaptadores.py`) vs código endurecido da `feat` (compatível):** Embora `servicos/a0/llm.py` tenha crescido de 174 para 365 linhas na `feat`, a instrumentação LLM do Langfuse vem via `register_configure_hook` do `langchain_core` em [`rastreamento.py`](../../pacotes/sinergia_observabilidade/rastreamento.py#L69-L79), sendo ortogonal à persistência em `orquestracao.chamada_llm`. No A1, os símbolos `s.processar_arquivo_atestado`, `s.extrair_atestado_via_llm`, `s.analisar_conversa_atestado` e `s.ServicoA1.executar` continuam importados no módulo `servico.py` ([`servico.py`](../../agentes_sim/agente_sim/modelos/A1-sinergia/src/sinergia/agentes/a1_recepcao/servico.py#L32-L36)), permitindo `adaptadores.aplicar("a1")` e `adaptadores.aplicar("a2")` sem falha.
3. **Inconsistência em `observabilidade/postgresql/indicadores.sql` (média):** A view `grafana_indicadores.tarefas` ([`indicadores.sql`](../../observabilidade/postgresql/indicadores.sql#L86-L96)) filtra `WHERE t.acao IN (...)` listando `'a2.responder'`, `'a2.gerar_lembretes'` e `'a2.recomendar_beneficios'`, mas **omite** `'a2.orientar_epi'` e `'a2.acompanhar_afastamento'` adicionadas ao catálogo na `feat`. Quando essas ações passarem a ser despachadas, ficarão invisíveis nesse painel até incluir os nomes na view.
4. **Inconsistência entre `A2/agente.py`, `catalogo.py` e `A2/api_a0.py` na `feat` (média):** O commit `2c6ce72` registrou `a2.acompanhar_afastamento` (F7) no catálogo compartilhado ([`catalogo.py`](../../pacotes/sinergia_contratos/catalogo.py#L74-L78)), e [`agente.py`](../../agentes_sim/agente_sim/modelos/A2-sinergia/src/agente_a2/agente.py#L40-L44) a inclui em `ACOES`. Porém, [`api_a0.py`](../../agentes_sim/agente_sim/modelos/A2-sinergia/src/agente_a2/api_a0.py#L33-L70) mantém `ACOES_A0 = {"a2.responder", "a2.orientar_epi"} | PENDENTES` e `cartao()["acoes"] == ["a2.responder", "a2.orientar_epi"]` (inclusive com teste em `test_api_a0.py:63`), o que faria o endpoint HTTP `/tarefas` devolver HTTP 422 caso o A0 despache `a2.acompanhar_afastamento`. Além disso, o A0 ainda não possui despacho automático para `a2.orientar_epi` nem `a2.acompanhar_afastamento` em `grafo/conversa.py` ou `casos/eventos.py`.
5. **Bug em `testes/banco/test_permissoes.py:87` na `feat` (alta — quebra `make teste-banco`):** O novo caso negativo `("a2_bem_estar", "SELECT arquivo_uri FROM afastamento.atestado LIMIT 1", False)` ([`test_permissoes.py`](../../testes/banco/test_permissoes.py#L87)) consulta a coluna `arquivo_uri`, que **não existe** em `afastamento.atestado` ([`0003_agentes.sql`](../../db/migracoes/0003_agentes.sql#L5-L24)), provocando `psycopg.errors.UndefinedColumn` em vez de testar `InsufficientPrivilege` (deveria consultar uma coluna real restrita como `profissional_texto` ou `clinica_texto`).
6. **Falha pré-existente em `testes/banco/test_estrutura.py` e `testes/agentes/test_agente_sim.py` (ambos os ramos):** `test_toda_tabela_tem_comentario` falha em `afastamento.resultado_a1` (criada em `0008_a1_integracao.sql` sem `COMMENT ON TABLE`). Em `test_agente_sim.py`, 2 testes legados procuram `agentes_sim/agente_sim/modelos/A2/padroes.json` (inexistente após entrada do `A2-sinergia`), e na `feat` soma-se 1 falha por falta de `testes/tarefas_exemplo/a2.orientar_epi.json`.
7. **13 arquivos da `main` fora de `ruff format`:** No candidato pós-merge, `ruff check .` passa com **0 erros**, mas `ruff format --check .` falha em **13 arquivos** adicionados pela `main` (`observabilidade/grafana/gerar_*.py`, `observabilidade/langfuse/*.py`, `pacotes/sinergia_observabilidade/*.py`, `testes/observabilidade/test_fumaca.py`, `testes/unitarios/test_observabilidade.py` e o trecho reinserido em `servicos/a0/grafo/conversa.py`). Sem formatar esses 13 arquivos, o job de CI `.github/workflows/ci.yml` da `feat` falhará no `ruff format --check .`.
8. **Cold start do HuggingFace no `a2-sinergia` sob carga (`sinergia_lab_merge`):** Na primeira requisição `a2.responder` após um volume `a2_embeddings` limpo, o download inicial de `paraphrase-multilingual-MiniLM-L12-v2` ocorreu dentro de `POST /tarefas` com `self.trava` (`api_a0.py:79`) adquirido; ao ultrapassar o timeout de 60s do cliente A0 (`3x`), a requisição HTTP no `lab_merge` travou a thread até o reinício do contêiner `a2-sinergia` (após o cache aquecido e restart, respondeu em `6.985 ms` e `61 ms`).

---

## 4. Execução Real em Docker (Laboratórios Isolados)

Todos os testes foram executados em worktrees separados (worktrees isolados (`sinergia-wt-main`, `sinergia-wt-feat`, `sinergia-wt-merge`)) com arquivos `.env` gerados a partir de `.env.example` (`SINERGIA_LLM_FALSO=1`, `A1_MODO_LLM=mock`), portas exclusivas em `127.0.0.1` (`1xxxx`, `2xxxx`, `3xxxx`) e sem tocar no projeto `infra-route` nem nos volumes ativos.

| Verificação | `sinergia_lab_main` (`42a048c`) | `sinergia_lab_feat` (`69c3bb4`) | `sinergia_lab_merge` (`lab/merge-candidato`) |
|---|---|---|---|
| Build e startup | OK (núcleo + A1/A2/A3 + Obs incl. `cadvisor`) | OK (núcleo + A1/A2/A3) | OK (17 contêineres saudáveis incl. `cadvisor`) |
| Migrações do zero | `0001`–`0009` aplicadas | `0001`–`0010` aplicadas; idempotência `migrar` OK (`aplicadas: []`) | `0001`–`0010` aplicadas; idempotência `migrar` OK (`aplicadas: []`) |
| `ruff check .` | **52 erros** | **0 erros (`All checks passed!`)** | **0 erros (`All checks passed!`)** |
| `ruff format --check .` | **154 arquivos** a reformatar (`103` ok) | **0 a reformatar** (`246` ok) | **13 arquivos** da `main` a reformatar (`250` ok) |
| `pytest testes/unitarios` | **87 passed** (77 A0 + 10 Obs) | **78 passed** | **91 passed** (78 feat + 13 `test_observabilidade.py`) |
| `pytest testes/agentes` | 14 passed, 3 failed (`A2/padroes.json`) | 14 passed, 3 failed (`A2/padroes.json` + `a2.orientar_epi.json`) | *(não repetido; mesma base de `feat`)* |
| `pytest testes/banco testes/dados` | **116 passed, 1 skipped, 1 failed** (`resultado_a1` sem comentário) | **120 passed, 1 skipped, 2 failed** (`resultado_a1` + `test_permissoes.py:87`) | **120 passed, 1 skipped, 2 failed** (`resultado_a1` + `test_permissoes.py:87`) |
| A1 offline (`A1_MODO_LLM=mock`) | **76 passed, 4 skipped** | **77 passed, 4 skipped** | **77 passed, 4 skipped** |
| A2 offline (+ *hold-out*/fairness) | **112 passed** | **116 passed** (incl. 4/4 `test_holdout_e_fairness.py`) | **116 passed** (incl. 4/4 `test_holdout_e_fairness.py`) |
| A2 `DATABASE_URL` (`a2_bem_estar`) | Desligado no Compose (`DATABASE_URL` ausente) | Conectado (`SELECT current_user` = `a2_bem_estar`, 2355 linhas visíveis sem CID) | Conectado (`SELECT current_user` = `a2_bem_estar`, 2355 linhas visíveis sem CID) |
| A2 `RAG_EXIGIR_APROVACAO=1` | Não habilitado por padrão | Bloqueou bases `PENDENTE` e escalou ao RH/TST | Bloqueou bases `PENDENTE` e escalou ao RH/TST |
| Smoke E2E A0 → A1/A2/A3 | **OK** (`a2.responder`, `a1.conversar`, `a3.consultar_dados` `RESPONDIDA`, CPF mascarado) | **OK** (`RESPONDIDA`, CPF mascarado, `orquestracao.chamada_llm` populada) | **OK** após warm cache do HF (`RESPONDIDA`, CPF mascarado, `orquestracao.chamada_llm` populada) |
| Prometheus / Grafana / Langfuse | **OK**: 4/4 targets `UP`, 0 labels proibidos, 3 dashboards Grafana, traces distribuídas confirmadas no Langfuse (`limit=100`) e 0 vazamento PII | *(sem pilha de obs nesta branch)* | **OK**: 4/4 targets `UP`, 0 labels proibidos, 3 dashboards Grafana, traces distribuídas confirmadas no Langfuse (`limit=100`) e 0 vazamento PII |

*(Nota sobre `RAG_EXIGIR_APROVACAO=1` no smoke test: como as 4 bases PDF possuem `"Aprovação": "PENDENTE"`, o A2 em `lab_feat` e `lab_merge` respondeu determinística e corretamente escalando ao RH/TST sem citar documentos não aprovados; ao testar com `RAG_EXIGIR_APROVACAO=0` ou após homologação, responde diretamente com trechos e fontes.)*

---

## 5. Auditoria Documental e Linha do Tempo

### 5.1 Linha do tempo de versões (extraída de `docs/Documentação SinergIA.zip`, `docs/Documentacao_SinergIA_v3.5.zip` e Git)

| Versão | Data | Principais mudanças | Branch que a reflete |
|---|---|---|---|
| **v1 / Fases 0–9** | 24–27/11/2026 | Construção completa do A0 (11 nós, 7 jobs, 9 estados), contratos `sinergia/1`, simuladores, snapshots A1-Sinergia e A2-Sinergia, `docs/estudo/*`, `README-COMUNICACAO-V1.md`, `README-SOFTWARE-VE.md`. | Base comum (`9d64fc0`) |
| **v3.2** | 30/11/2026 | Consolidação integrada A0–A3 em LaTeX (15 `.tex`, 19.519 palavras). | Apenas zip histórico |
| **v3.3** | 01/12/2026 | Validação de guardrails e inclusão dos diagramas locais (`figuras/*.png`, 21.394 palavras). | Apenas zip histórico |
| **v3.4** | 01/12/2026 | Ordem canônica A0–A3, arquitetura C4, 16 `.tex` (20.178 palavras). | Apenas zip histórico |
| **v3.4.1** | 02/12/2026 | Revisão científica/bibliográfica (197.104 bytes, 21.887 palavras, 62 páginas PDF compiladas). | Apenas zip histórico |
| **v3.5** | 03/12/2026 | Redução de redundâncias (160.933 bytes), inclusão de Avaliação Ética (`12_avaliacao_etica.tex`), LLMOps, RAGAs, SUS/NASA-TLX; registro de pendências P0/P1 e bugs A2/A0; atualização de 6 Markdowns internos. | **`main`** (`042f538` + `docs/documentacao_v3.5/` + `Documentacao_SinergIA_v3.5.zip`) |
| **AgentOps etapa 1** | 07–09/12/2026 | `sinergia_observabilidade` + Langfuse 4.94 + Prometheus 3.16 + Grafana 13.0 + cAdvisor 0.61; `tools-agent-ops.md`, `manual-de-uso/*`, `DECISOES.md` (D-O.1–D-O.6). | **`main`** (`adb4bb9`, via `42a048c`) |
| **v3.5 consolidada** | 09/12/2026 (14:04) | Reincorporação dos diagramas da v3.3 e parâmetros SLA/Judge da v3.4.1 + correções P0/P1 em código e CI (pré-benchmark Groq real). | Apenas zip histórico |
| **v4.1** | 09/12/2026 (15:44–15:49) | Revalidação empírica integral com **Groq real** (`gpt-oss-20b` / `120b`) e `MiniLM-L12-v2`, migração `0010`, *hold-out* 28 perguntas, contrafactuais PT-BR, CI (`ruff format`), relatórios de benchmark e docs Markdown sincronizados. | **`feat`** (`69c3bb4`) + zip `Documentacao_SinergIA_v4.1` |

### 5.2 Classificação dos documentos

| Documento | Classificação | Branch mais atual / Observação |
|---|---|---|
| `README.md` | **Conflitante (v3.5 × v4.1)** | Precisa unir hardening/CI v4.1 (`feat`) + perfis opcionais e links de observabilidade (`main`). |
| `CHANGELOG.md` | **Conflitante (v3.5 × v4.1)** | Precisa manter `Fase 10 (2026-12-09)` e `AgentOps etapa 1 (2026-12-07)` juntos. |
| `docs/ARQUITETURA.md` | **Conflitante (v3.5 × v4.1)** | `main` ficou desatualizada no A2 (`sem DATABASE_URL`) e PII do A1; `feat` omitiu `sinergia2-obs` e detalhes `expose`/perfis. |
| `docs/DECISOES.md` | **Conflitante (v3.5 × v4.1)** | `feat` perdeu `D-O.1`–`D-O.6` (não existiam na base); `main` tem `D-8.3` antigo ("em memória"). |
| `CLAUDE.md` | **Atual (`main`)** | `main` adiciona `sinergia_observabilidade` e `make obs-*` sem conflitar com `feat`. |
| `AGENTS.md` | **Atual (ambas)** | Idêntico nas duas branches; regras operacionais válidas. |
| `docs/BANCO.md` | **Desatualizado em ambas** | `main` corrigiu `a1_recepcao` e `REVOKE resultado_a1`, mas ainda cita A2 sem `DATABASE_URL` e omite migração `0010` (`chamada_llm`, `origem_id_mensagem`) e permissão seletiva de `a2_bem_estar` em `afastamento.atestado`. |
| `docs/COMO_RODAR.md` | **Atual (`main`) c/ lacuna v4.1** | `main` adiciona alvos `obs-*`; falta nota de `RAG_EXIGIR_APROVACAO=0` em demo/dev e `SINERGIA_USD_BRL`. |
| `docs/AGENTES_SIMULADOS.md` e `docs/ROTEIRO_DE_TESTE.md` | **Atual (`main`)** | `main` (`042f538`) corrigiu corretamente perfis `retorno-a1`/`retorno-a2` e `stop a2-sinergia`. |
| `docs/A0.md`, `PROTOCOLO.md`, `FRONTEND.md` | **Parcialmente desatualizados** | `PROTOCOLO.md` não lista `a2.orientar_epi`/`a2.acompanhar_afastamento`; `A0.md` não detalha `chamada_llm`. |
| `docs/contratos/catalogo.json` | **Atual (`feat`)** | Gerado por `make contratos` com 17 ações (incl. `a2.orientar_epi` e `a2.acompanhar_afastamento`). |
| `docs/relatorio_benchmark_a0_groq.md` e relatórios A1/A2 em `agentes_sim/.../docs/` | **Atual (`feat`)** | Evidência empírica da v4.1 com Groq real e `MiniLM-L12-v2`. |
| `tools-agent-ops.md` e `manual-de-uso/{README,langfuse}.md` | **Atual (`main`)** | Documentação completa e precisa da pilha de observabilidade; inexistente na `feat`. |
| `docs/documentacao_v3.5/*` + `Documentacao_SinergIA_v3.5.zip` | **Conflitante / Superado pela v4.1** | Retrata estado pré-correções P0/P1 e pré-Groq real (03/12); `Documentacao_SinergIA_v4.1` (09/12, no zip não rastreado) é o sucessor direto, porém ainda sem o capítulo/subseção da pilha `sinergia2-obs`. |
| `README-COMUNICACAO-V1.md` e `README-SOFTWARE-VE.md` | **Desatualizado (snapshot 27/11)** | Excelentes levantamentos da v1 (`9d64fc0`), mas ainda descrevem `A2` sem `DATABASE_URL`, A1 autônomo sem Bearer, ausência de observabilidade e `orquestracao.chamada_llm`. Devem receber nota de marco histórico ou atualização. |
| `docs/estudo/*` (16 arquivos) | **Desatualizado (marco `1e7a9b6`)** | Referenciam explicitamente `1e7a9b6` (pré-A1/A2 integrados, pré-0010 e pré-AgentOps). Úteis para estudo do núcleo A0, mas exigem aviso de revisão ou atualização incremental. |
| `docs/Documentação SinergIA.zip` | **Órfão (não rastreado no repo)** | Arquivo local de 4,7 MB contendo os zips históricos `v3.2`–`v4.1`. Não deve ser versionado diretamente em `main` se `v4.1` for extraída para pasta dedicada (ou substituindo `documentacao_v3.5/`). |

**Versão documental-alvo definida:** Base **v4.1** (segurança P0/P1, banco `0010`, A2 F6/F7 e benchmarks Groq/MiniLM) **acrescida** da camada de **observabilidade** (`tools-agent-ops.md`, `manual-de-uso/`, `D-O.1`–`D-O.6`, `/admin/monitoramento`) e das **correções operacionais da v3.5** (`retorno-a1`/`retorno-a2`, `stop a2-sinergia`, `REVOKE resultado_a1`). A proposta aplicável para os 6 Markdowns principais encontra-se pronta para revisão em [`PROPOSTA_ATUALIZACAO_DOCS.diff` *(já aplicado e descartável na Fase E)*](../../PROPOSTA_ATUALIZACAO_DOCS.diff) (validada com `git apply --check`, ainda não aplicada).

---

## 6. Log de Consultas ao NotebookLM (`sinergia`)

Todas as consultas da Fase 0 foram executadas ao vivo contra o caderno `sinergia` (>239 fontes) utilizando a URL forçada em inglês (`https://notebooklm.google.com/notebook/78543267-d05f-4a7d-af29-71c5980a1a2a?hl=en`), `source_format: "footnotes"` e instrução `"Answer in Portuguese."`. Cada resposta foi validada quanto ao tamanho mínimo (`>= 80` caracteres), ausência de reticências de spinner e presença de fontes citadas.

| ID | Sessão | Tema | Resumo da resposta validada | Principais fontes citadas | Status |
|---|---|---|---|---|---|
| `NLM-01` | `40b492ff` | Requisitos originais, escopo funcional e ações obrigatórias (A0–A3) | Confirmou as restrições do Challenge 2 (≥2 agentes, RAG, MLOps, rede neural simples, API, Git, ética/explicabilidade, artigo <2 anos, MVP funcional) e a entrega final de `11/12/26` (Arquitetura, APIs, MLOps, Avaliação ética LGPD/Viés, Testes com usuários). Topologia em estrela centrada no A0 (única interface humana e única memória via LangGraph checkpoint; `interrupt` somente na confirmação do atestado) e ações obrigatórias Base v2 (`a1.conversar`, `a1.processar_documento`, `a1.confirmar`, `a1.registrar_baixa_fisica`; `a2.responder`, `a2.gerar_lembretes`, `a2.recomendar_beneficios`, `a2.orientar_epi`; `a3.rotina_diaria`, `a3.consultar_alertas`), separadas das propostas em aprovação no Anexo E (entre elas F7 `a2.acompanhar_afastamento`). | `Challenge 2.pdf`, `Entregáveis Semana 7 e 8-2.pdf`, `Documentação - SinergIA (v2).docx.pdf`, `Documentação - SinergIA v2.2.docx`, `SinergIA_Relatorio_Tecnico_v0.7.pdf`, `SinergIA_Guia_A0.pdf`, `SinergIA_Guia_A1.pdf`, `SinergIA_Guia_A2.pdf`, `SinergIA_Guia_A3.pdf`, `Respostas_Challenge_2_Bem_Estar.pdf` | **Válida** (77s) |
| `NLM-02` | `40b492ff` | LGPD, PII/CID (`nao_extrair`), OCR/path traversal e privacidade `k>=5` / telemetria | Atestados/CID são dados sensíveis (LGPD art. 5º, II e art. 11). `nao_extrair` deixa `cid=null` no MVP, com alternativa `extrair_restrito` (`afastamento.cid_restrito`), mas em ambos os casos A2 e gestores nunca enxergam CID e prompts não recebem CPF/senha/CID de terceiros (OccuTriage $M_i \to M_i'$, Filtro de Privacidade $F_{priv}$). A contenção de arquivos exige não trafegar base64 no JSON (`arquivo_uri` + `sha256`), limiar `0,8` sem adivinhação e confirmação humana; *observação:* `path traversal` específico não consta nos textos do caderno. Na observabilidade, valida `k >= 5` nos recortes setoriais, `gen_ai.input/output.messages` opt-in, *redaction* por allowlist (OTel Collector) e *client-side masking* antes do envio ao Langfuse. Hardening da `feat` + `privacidade.py` da `main` **totalmente alinhados**. | `SinergIA_Relatorio_Tecnico_v0.7.pdf`, `SinergIA_Guia_A1.pdf`, `SinergIA_Guia_A2.pdf`, `SinergIA_Guia_A3.pdf`, `Sinergia_Arquitetura_e_Especificacao.pdf`, `2025.acl-industry.84.pdf` (OccuTriage), `2026.04.21.26351365v2.full.pdf` ($F_{priv}$), `Best LLM Observability & Monitoring Tools (2026)`, `Langfuse (DSA)`, `LGPD (MDS)` | **Válida** (97s) |
| `NLM-03` | `40b492ff` | Orquestração multiagente (A0), segurança A2A/MCP, papéis PG e F7 (`a2.acompanhar_afastamento`) | Topologia em estrela + `sinergia/1` alinha-se a MAST (Cemri et al., 2025), A2A/MCP e defesa em 3 camadas de Cui et al. (2026 — L1 A0, L2 agentes, L3 RAG). Padrão OWASP ASI01–ASI10 recomenda identidade criptográfica/conta de serviço dedicada por agente e menor privilégio/RLS por schema. Sobre **F7 (`a2.acompanhar_afastamento`)**: na `v2.2`/`v0.7`, F7 consta como **Proposta E.3 em aprovação** (não obrigatória na Base v2, prevista para Fase 3 caso aprovada; porém há recomendação científica explícita em `Pesquisas e Dados para SinergIA` apoiada em *iCanWork* 2025 e *Vital@Work* 2025/2026 para incorporá-la como 7ª funcionalidade do A2 e A0 dispará-la nos marcos do caso `EM_ACOMPANHAMENTO`). *Nota:* tokenização Bearer interna entre serviços (`ARQUITETURA.md`) não aparece detalhada nas fontes textuais do caderno, mas segue exatamente o padrão recomendado na literatura agêntica do caderno. | `SinergIA_Guia_A0.pdf`, `SinergIA_Guia_A2.pdf`, `SinergIA_Relatorio_Tecnico_v0.7.pdf`, `Documentação - SinergIA v2.2.docx`, `Fundamentação Científica do Projeto SinergIA`, `Pesquisas e Dados para SinergIA`, `Operationalizing Agentic AI (IJRTI)`, `Ferramentas de Agentes de IA (OWASP ASI)` | **Válida** (85s) |
| `NLM-04` | `564beaca` | RAG com aprovação humana, grounding, *hold-out*, RAGAS/MRR, fairness PT-BR e demo | As fontes exigem bases versionadas (`rag.documento.versao`), `vigente=true`, citação obrigatória de base/título/versão e encaminhamento ao RH sem resposta quando não houver documento vigente; `RAG_EXIGIR_APROVACAO` literal não aparece no caderno, mas materializa operacionalmente a curadoria/homologação descrita na Seção 6 (`Pesquisas e Dados`, Singh et al. 2026) contra *RAG poisoning*. `Atividade Guia - 18-11` e `26-11` cobram métricas de recuperação/RAGAS (*Context Precision/Recall, Faithfulness, Answer Relevancy*, MRR/nDCG/Recall@K) e conjunto de teste com gabarito; já `Entregáveis Semana 7 e 8-2` e `07-12` cobram avaliação ética (LGPD/viés). A demo da Fase 4 (`v2.2` / `v0.7`) prevê as bases já ingeridas e vigentes para responder F1–F6 no chat. | `Documentação - SinergIA v2.2.docx`, `SinergIA_Guia_A2.pdf`, `Pesquisas e Dados para SinergIA`, `Entregáveis Semana 7 e 8-2.pdf`, `Atividade Guia - 18-11.pdf`, `Atividade Guia - 26-11.pdf`, `Atividade Guia - 07-12.pdf`, `RAGAS (arXiv:2309.15217)`, `2025.findings-acl.145.pdf`, `2026.findings-emnlp.1197.pdf` | **Válida** (92s) |
| `NLM-05` | `99023db6` → `b2d6d92c` | Observabilidade de LLM: PostgreSQL (`chamada_llm`) vs Langfuse + Prometheus + Grafana | *(1ª chamada em `99023db6` retornou snippet `"Analyzing monitoring infrastructure scalability..."` e foi repetida em `b2d6d92c` com sucesso.)* Entregáveis (`11/12/26` e `18-11`) exigem monitorar latência, custo por requisição e qualidade LLM. A literatura distingue banco transacional/negócio (no caderno chamado `orquestracao.execucao_agente`; `chamada_llm` é adição da `feat`) de observabilidade analítica: para MVPs de baixo volume, telemetria enxuta em Postgres evita a carga operacional de 7 serviços do Langfuse v3 (ClickHouse/Redis/MinIO), enquanto manter **ambas** só se justifica com papéis não redundantes (Postgres para auditoria transacional/negócio e SLA/custo BRL; OpenTelemetry→Langfuse/Prometheus/Grafana para traces hierárquicos, depuração de RAG/prompts e infra), sempre com redação/mascaramento *client-side* antes de exportar ao Langfuse. | `Entregáveis Semana 7 e 8-2.pdf`, `Atividade Guia - 18-11.pdf`, `Sinergia_Arquitetura_e_Especificacao.pdf`, `Documentação - SinergIA (v2).docx.pdf`, `LLMOps na prática (Neryx)`, `Langfuse (DSA)`, `Arize Phoenix vs. Langfuse`, `Docker Compose Deployment (Langfuse)`, `Best LLM Observability Tools (2026)` | **Válida na 1ª retentativa** (75s falha + 100s sucesso) |
| `NLM-06` | `9e31816e` | Regras trabalhistas, SST e **Decisão 4** (turno noturno sex→sáb, feriados, 6x1/12x36, 13º, NR-6, INSS/NR-7, `exigir_profissional`) | **Jornada/Turno noturno:** SinergIA agenda/entrega apenas em `jornada_inicio..jornada_fim` (sem usar ponto); a CLT (art. 73) define noturno das 22h às 5h (52m30s, +20%), mas **as fontes do SinergIA e a CLT no caderno não especificam regra especial de sexta para sábado** para janelas de entrega. **Feriados:** CLT art. 70 veda trabalho em feriados nacionais/religiosos e Lei 10.101/2000 exige lei municipal/ACT; SinergIA grava `municipio`/`uf`, mas **não especifica calendário/bloqueio de feriados**. **Escala 6x1 / 12x36:** CLT art. 59-A rege 12x36 e arts. 67/307 + matéria sobre PEC do fim da 6x1 tratam do descanso semanal, **sem regra dedicada no SinergIA** além de `jornada_inicio`/`fim`. **13º, EPI, INSS e retorno:** alinhados à CLT/Leis 4.090 e 4.749, NR-6, Lei 8.213 art. 60 (16º dia INSS) e NR-7 7.5.9 (exame retorno `>= 30` dias). **`exigir_profissional`:** o identificador não consta nas fontes; na extração (`Guia A1`), campos abaixo de `0,8` podem vir nulos para preenchimento humano (`vazio_por_baixa_confianca`), **porém o DDL especificado na `Sinergia_Arquitetura_e_Especificacao.pdf` exigia `id_profissional BIGINT NOT NULL`**, revelando divergência com o código/banco atual (`0003_agentes.sql:14` anulável e `validador.py:888` `exigir_profissional=False`). | `Documentação - SinergIA (v2).docx.pdf`, `Documentação - SinergIA v2.2.docx`, `SinergIA_Guia_A0.pdf`, `SinergIA_Guia_A1.pdf`, `SinergIA_Relatorio_Tecnico_v0.7.pdf`, `Sinergia_Arquitetura_e_Especificacao.pdf`, `clt_e_normas_correlatas_1ed.pdf`, `nr-06-atualizada-2022-1.pdf`, `nr-07-atualizada-2022-1.pdf`, `nr-17-atualizada-2022.pdf`, `Brasil registra 534 mil afastamentos...` | **Válida** (118s) |
| `NLM-07` | `b4c2f48b` | Cobertura inicial dos PDFs de entregáveis e contradições documentais | Confirmou na rodada inicial **14 dos 16 PDFs** em `docs/entregaveis_e_guias/` e sinalizou 2 ausentes à época (`09-12-2.pdf` e `Semanas 3 e 4.pdf` — posteriormente adicionados pelo usuário em 10/12 e validados em `NLM-08`). Listou 5 famílias de inconsistências entre versões no caderno (`v2.0` vs `v0.7`/`v2.2` vs código atual). | Inventário do caderno `sinergia`, `Documentação - SinergIA (v2).docx.pdf`, `Documentação - SinergIA v2.2.docx`, `SinergIA_Relatorio_Tecnico_v0.7.pdf` | **Válida** (90s) |
| `NLM-08` | `1389b915` | Inventário atualizado (16/16 PDFs) e requisitos mínimos consolidados para `11/12/2026` | Confirmou que **`Entregáveis_Semanas 3 e 4.pdf`** e **`Atividade Guia - 09-12-2.pdf`** agora constam no caderno (16/16 PDFs presentes). Consolidou os 5 pilares de `11/12/26` (Arquitetura, APIs/latência/custo, MLOps/AIOps, Ética LGPD/Viés, Testes com usuários) e a escalada de prioridade de `07-12` (LGPD/dados sensíveis/auditabilidade) e `09-12-2` (explicabilidade empírica ponto a ponto, feedbacks reais, aderência à jornada, taxa de satisfação mensurável e falhas inesperadas pré-entrega). | `Entregáveis Semana 7 e 8-2.pdf`, `Entregáveis_Semanas 3 e 4.pdf`, `Entregável 27_11-2.pdf`, `Atividade Guia - 07-12.pdf`, `Atividade Guia - 09-12-2.pdf` | **Válida** (74s) |
| `NLM-09` | `1389b915` | Triagem das 5 lacunas restantes frente aos guias `09-12-2`, `07-12`, `27_11` e `11/12` | Classificou: (1) **Testes com usuários pós-MVP** = **Obrigatória** para 11/12 (`09-12-2` e `Semanas 7 e 8`); (2) **LLM-as-a-Judge em runtime** = nos guias basta avaliação offline, na spec SinergIA o pós-envio é **Esperado como protótipo/demo** e o pré-envio E.6 é **Próximo passo**; (3) **A3 real / Rede Neural 2** = **Próximo passo** (Anexos E.5/G em aberto; README usa `agente-a3` determinístico); (4) **Base F3 `procedimentos`** = **Próximo passo** para os entregáveis (4 bases atendem ao RAG; fallback oficial ao RH já existe) / protótipo na spec; (5) **RAGAS automatizado em CI** = **Próximo passo** (literatura recomenda checagens determinísticas/hold-out no CI e RAGAS offline). | `Entregáveis Semana 7 e 8-2.pdf`, `Atividade Guia - 09-12-2.pdf`, `Atividade Guia - 18-11.pdf`, `Atividade Guia - 26-11.pdf`, `Documentação - SinergIA v2.2.docx`, `SinergIA_Relatorio_Tecnico_v0.7.pdf`, `Avaliando agentes de IA (DataCamp)` | **Válida** (126s) |
| `NLM-10` | `7af52c39` | Referência `workshop_RAG` — arquitetura de pipeline e parâmetros | Detalhou os blocos `00.` a `07.` do repositório `workshop_RAG` (ingestão/limpeza Bloco 01, chunks por parágrafo vs tamanho fixo com overlap em `data/processed/`, embeddings `all-MiniLM-L6-v2` + ChromaDB, busca semântica + BM25 + RRF no Bloco 02, `Precision@K`/`Recall@K`/`MRR`/`NDCG@K` no Bloco 03 com `ground_truth.json`, conflito/injection no Bloco 04 e isolamento de 1 variável por vez no Bloco 05). Explicou que o caderno indexou o `README.md` raiz e os dois gabaritos, sem expor os valores numéricos internos dos `.ipynb`. | `GitHub - workshop_RAG` | **Válida** (99s) |
| `NLM-11` | `7af52c39` | Referência `workshop_RAG` (follow-up) + boas práticas de abstenção, curadoria e armadilhas | Detalhou prevenção de alucinação/abstenção ("não sei" / UPDATE CONTEXT / trava determinística sem documento vigente), resistência a prompt injection via payload em ferramenta/documento, versionamento temporal (`rag.documento.versao` + `vigente`) e armadilhas explícitas do workshop: embedding em inglês (`all-MiniLM-L6-v2`) sobre base em português, Recall inflado em base pequena, gabaritos curtos (15/10 itens), heurística por palavra-chave vs juiz semântico (viés de auto-preferência e verbosidade), e alteração simultânea de múltiplas variáveis. | `GitHub - workshop_RAG`, `Atividade Guia - 26-11.pdf`, `Pesquisas e Dados para SinergIA`, `RAGAS (arXiv:2309.15217)`, `Systematic Survey on LLMOps`, `Avaliando agentes de IA (DataCamp)`, `arXiv:2609.39146` | **Válida** (131s) |

### Riscos e contradições sinalizados pelo NotebookLM
1. **Conflito de schema (`id_profissional` / `exigir_profissional`) — Decisão 4 tomada:** `Sinergia_Arquitetura_e_Especificacao.pdf` especificava `id_profissional BIGINT NOT NULL`, porém o banco (`0003_agentes.sql:14`) tornou `id_profissional` anulável e `validador.py:888` usa `exigir_profissional=False` para compatibilizar com revisão `< 0,8`. Confirmado em `registro_a0.py:157-164, 203-204` e em teste automatizado (`test_atestado_sem_profissional_vai_para_revisao_humana`) que ausência de profissional sempre gera `PROFISSIONAL_FORA_DA_LISTA` + `EM_VALIDACAO_RH` (`PRECISA_HUMANO`).
2. **Escopo MVP vs. próxima fase (`v4.2`):** Por decisão de produto, **F1 agendado (`a2.gerar_lembretes`) e F2 (`a2.recomendar_beneficios` / Rede Neural 1)** estão classificados como **fora do escopo do MVP, próxima fase** (em `PENDENTES`, sem exposição falsa em `/cartao`), permanecendo o atendimento RAG em chat via `a2.responder`.
3. **Cobertura dos entregáveis no NotebookLM (resolvido):** Após adição pelo usuário em 10/12 (`NLM-08`), **todos os 16 PDFs** de `docs/entregaveis_e_guias/` constam atualmente como fontes do caderno `sinergia`.

### Histórico diagnóstico prévio (antes da correção `?hl=en`)
As 4 tentativas originais sem `?hl=en` (`NLM-DIAG-01` a `NLM-DIAG-04` nas sessões `0b7ff2e6`, `2e1be911`, `2268af26`) falharam por defeito do `notebooklm-mcp` v2.0.0 (`PLACEHOLDER_SNIPPETS` e `isPlaceholder()` em `chat.js`), que confundia os textos de carregamento em PT-BR terminados em `…` (U+2026) com resposta final. O uso de `?hl=en` resolveu integralmente o problema nesta Fase 0.

---

## 6.1 Lacunas frente aos Entregáveis (`docs/entregaveis_e_guias/`)

A análise integral dos **16 PDFs** em `docs/entregaveis_e_guias/` (incluindo os guias mais recentes `07-12`, `09-12-2`, `26-11`, `Entregável 27_11-2` e `Entregáveis Semana 7 e 8-2.pdf`, que prevalecem sobre os mais antigos), detalhada linha a linha em `docs/MATRIZ_REQUISITOS_ENTREGAVEIS.md` (na branch `integracao/v4.2`), revelou os seguintes itens **parciais** ou **ausentes**:

| Lacuna identificada | Origem nos entregáveis | Estado atual no código integrada (`v4.2`) | Classificação | Encaminhamento no plano / entrega |
|---|---|---|---|---|
| **F1 agendado (`a2.gerar_lembretes`) e F2 (`a2.recomendar_beneficios` / Rede Neural 1)** | `Entregáveis_Semanas 3 e 4.pdf` (p. 2–3), `Atividade Guia - 09/11`..`12/11` | `A2/agente.py:45-47` mantém ambas em `PENDENTES` sem exposição falsa em `/cartao` (`api_a0.py:71`); catálogo assinalado em `sinergia_contratos/catalogo.py`. Chat RAG de pausas e benefícios segue ativo em `a2.responder`. | **Fora do escopo do MVP, próxima fase** | Decisão de produto registrada em `README.md`, `DECISOES.md`, `MATRIZ_REQUISITOS_ENTREGAVEIS.md` e LaTeX `01_`/`04_`/`05_`/`13_`/`14_`. |
| **Testes com usuários finais (jornada esperada, feedback, taxa de satisfação)** | `Entregáveis Semana 7 e 8-2.pdf` (p. 2) e `Atividade Guia - 09-12-2.pdf` (p. 1) | Há pesquisa exploratória inicial (`N=44`, `n=3`) na docs e scripts de teste de roteiro (`docs/ROTEIRO_DE_TESTE.md`), mas sem coleta formal de taxa de satisfação/SUS/NASA-TLX com usuários pós-MVP. | **Ausente** | Sinalizar como pendência de validação de entrega (`11/12/26`) na matriz e entrega final. |
| **LLM-as-a-Judge ativo no A0 (`orquestracao.avaliacao_judge`)** | `Atividade Guia - 18-11.pdf` ("Como vocês estão avaliando as saídas da LLM?"), `Entregáveis Semana 7 e 8-2.pdf` ("Validar respostas geradas por IA") | Tabela `orquestracao.avaliacao_judge` existe (`0004_orquestracao.sql:227`), mas está comentada *"fora desta fase"*; validação offline existe via *hold-out*/contrafactuais A2 e avaliação estatística A1, sem Judge automático em tempo de execução no A0. | **Parcial** | Documentado como parcial (avaliação offline robusta na `feat` + traces/scores Langfuse prontos na `main`; Judge automático em runtime pendente). |
| **Despacho automático no A0 para `a2.orientar_epi` (F6) e `a2.acompanhar_afastamento` (F7)** | `Entregável 27_11-2.pdf` ("Agentes trabalhando juntos"), `Atividade Guia - 23-11.pdf` | Na Fase 2 (`integracao/v4.2`), `a2.acompanhar_afastamento` passa a ser exposta na API REST do A2 (`A2/api_a0.py`), mas `servicos/a0` ainda não cria tarefas automáticas para `a2.orientar_epi` (disparado só via eventos manuais/sim) ou `a2.acompanhar_afastamento`. | **Parcial** | **Item obrigatório resolvido em parte na Fase 2** (`api_a0.py` + `indicadores.sql` + fixture/teste); despacho pelo agendador A0 fica documentado como limitação conhecida em `DECISOES.md`. |
| **Bases RAG com `Aprovação = PENDENTE` sob `RAG_EXIGIR_APROVACAO=1` (bloqueio em demo imediata)** | `Atividade Guia_03_11.pdf`, `26-11.pdf` e `Entregáveis Semana 7 e 8-2.pdf` (RAG funcional na demo `11/12`) | Em `feat`, `RAG_EXIGIR_APROVACAO=1` bloqueia as 4 bases PDF (`aprovacao="PENDENTE"`), fazendo o A2 escalar ao RH em vez de responder até homologação manual. | **Parcial** | **Item acionável adicionado à Fase 2/3:** manter `RAG_EXIGIR_APROVACAO=1`, documentar o processo formal de homologação em `.env.example` / `COMO_RODAR.md` e adicionar script auditável de homologação das 4 bases (`scripts/homologar_bases_a2.py`) para uso sob demanda em demo — deixando explícito que **em produção exige revisor humano identificado**. |
| **A3 real / Rede Neural 2 e base F3 (`procedimentos`)** | `Atividade Guia - 26-11.pdf`, `Entregável 27_11-2.pdf` | `agente-a3` opera como simulador determinístico (`agente_sim`); base `procedimentos` (F3) encontra-se reservada sem PDF (`A2/rag/catalogo.py:8-11`). | **Parcial / Ausente** | Documentado transparentemente na matriz, `ARQUITETURA.md` e `DECISOES.md`. |
| **Métricas RAGAS automáticas (`Context Precision/Recall`, `Faithfulness`, `Answer Relevancy`) e fallback explícito de API externa (WHO ICD) com `circuit breaker` configurado para todos os fluxos** | `Atividade Guia - 18-11.pdf`, `24-11.pdf`, `Entregável 27_11-2.pdf` | A1 integra WHO ICD API (`cliente_cid_who.py`) + Groq; A2 implementa *hold-out* 28 (`Precision@3`, `Recall@1/@3`, `MRR`, `nDCG@3`) e contrafactuais PT-BR; A0/A1/A2 possuem retries/timeouts e fallback para humano/mock, mas sem suíte RAGAS com LLM-juiz rodando em CI nem *circuit breaker* formal por biblioteca dedicada no A0. | **Parcial** | Documentado com evidências exatas na matriz (`avaliacao.py:98-196`, `cliente_cid_who.py`, `cliente.py`). |
| **Guardrails de jornada em feriados nacionais/municipais e escalas 6x1/12x36; `exigir_profissional=False` no A1** | `Atividade Guia - 07-12.pdf`, regras CLT/NR-7 do caderno | `servicos/a0/entrega/servico.py:87-94` valida `jornada_inicio..fim` (incl. noturno sex→sáb), sem calendário de feriados nem escalas 6x1/12x36; `validador.py:888` usa `exigir_profissional=False`. | **Parcial** | Mantido sem alteração de regra conforme **Decisão 4**, registrado como limitação conhecida em `docs/DECISOES.md` e submetido para decisão do usuário. |

---


### Triagem das 5 Lacunas Restantes para a Entrega de 11/12 (`NLM-09`)

*(Excluindo F1 e F2, já definidas como **fora do escopo do MVP, próxima fase**.)*

| Lacuna | Classificação | Evidência (PDF/página + `NLM-09`) | Esforço estimado | Proposta |
|---|---|---|---|---|
| **Testes com usuários pós-MVP** | **Obrigatória para 11/12** | `Entregáveis Semana 7 e 8-2.pdf` p. 2 ("Testes com usuários"); `Atividade Guia - 09-12-2.pdf` p. 1 (feedbacks, jornada, taxa de satisfação, falhas) + `NLM-09` | Médio (2–4 h) | Aguardar aprovação para executar bateria enxuta com 3–5 usuários sobre a demo v4.2. |
| **LLM-as-a-Judge em runtime** | **Esperada como protótipo/demo** (pós-envio SinergIA) / **Próximo passo** (guias aceitam offline; pré-envio E.6 é próximo passo) | `Entregáveis Semana 7 e 8-2.pdf` p. 2, `18-11.pdf` p. 1; `Documentação v2.2` Seção 10 e Anexo E.6 (`NLM-09`) | Médio | Manter validação determinística + hold-out/fundamentação + tabela `avaliacao_judge` pronta; worker runtime em `14_proximos_passos.tex`. |
| **Agente A3 real com Rede Neural 2** | **Pode constar como próximo passo** | `Documentação v2.2` Anexos E.5/G ("Em aberto"); `README.md` usa `agente-a3` determinístico no MVP (`NLM-09`) | Alto | Manter `agente-a3` determinístico no MVP e registrar A3 real/RN2 em `13_`/`14_`. |
| **Base RAG F3 `procedimentos`** | **Próximo passo** (entregáveis) / **Esperada como protótipo** (spec interna) | `Entregáveis Semana 7 e 8-2.pdf` p. 3 não impõe 5 bases; fallback `PRECISA_HUMANO` ao RH já implementado (`NLM-09`) | Baixo–Médio | Manter camada extensível pronta (`catalogo.py`), documentar limitação e demonstrar encaminhamento ao RH. |
| **Avaliação RAGAS automatizada em CI** | **Pode constar como próximo passo** | `Entregáveis Semana 7 e 8-2.pdf` p. 2–3; `18-11.pdf` p. 1; `Documentação v2.2` Anexo F + `DataCamp` (`NLM-09`) | Baixo–Médio | Manter hold-out 28 + contrafactuais no CI e scripts de avaliação offline; RAGAS contínuo em `14_`. |

---

## 6.2 Avaliação do RAG frente ao `workshop_RAG` (Fase B2)

Comparação técnica do pipeline atual do A2 (`agentes_sim/agente_sim/modelos/A2-sinergia/`) com as boas práticas levantadas em `workshop_RAG` e fontes complementares de RAG (`NLM-10` e `NLM-11`), sem alterar o pipeline nesta etapa:

| Aspecto | Recomendação do workshop (fonte/`NLM-xx`) | Implementação atual (`arquivo:linha`) | Status | Risco | Proposta |
|---|---|---|---|---|---|
| **Extração e limpeza de PDF** | Bloco 01 extrai PDF e limpa texto antes de segmentar (`NLM-10`, `NLM-11`) | `rag/parser_pdf.py:80-115`: remove ligaduras tipográficas, normaliza Unicode NFC, colapsa espaços preservando bullets e separa cabeçalho de governança | **Alinhado** | Baixo | Manter; documentar dependência da convenção tabular KB SinergIA em 1ª página. |
| **Estratégia de chunking e overlap** | Bloco 01 compara chunks por parágrafo vs tamanho fixo com sobreposição (`NLM-10`, `NLM-11`) | `rag/chunking.py:54-72`: **1 chunk por ID de pergunta** (respostas até ~600 chars, `< max_chars=1200`) e divisão por parágrafo/linha com **sobreposição de 1 unidade** quando ultrapassar 1.200 chars | **Alinhado** | Baixo | Manter; na base atual a unidade semântica (Q&A) já preserva contexto integral e rastreabilidade exata do ID citado. |
| **Modelo de embedding (PT-BR)** | `workshop_RAG` alerta que `all-MiniLM-L6-v2` é em inglês e perde qualidade em base PT-BR (`NLM-10`, `NLM-11`) | `config.py:32-37`: usa **`paraphrase-multilingual-MiniLM-L12-v2`** (384d multilíngue, suporte PT-BR nativo), com `HashingEmbedder` apenas em testes CI offline | **Alinhado (evolução positiva)** | Baixo | Manter; no *hold-out*, MiniLM supera Hashing em +16,6 p.p. de Recall@3 (`83,3%` vs `66,7%`). |
| **Busca híbrida (Vetorial + BM25 + RRF)** | Bloco 02 compara semântica, BM25 e híbrida com RRF (`NLM-10`) | `rag/recuperador.py:72-350`: Okapi BM25 (`cabeca*2`, `k1=1.4`, `b=0.75`) + cosseno vetorial (`0.6*cos + 0.4*bm25_norm`), fusão **RRF** ($k=60$), **MMR** ($\lambda=0{,}75$) e vizinhos | **Alinhado** *(com ressalva de viés aditivo)* | Baixo | Manter arquitetura; monitorar o viés aditivo (`+0,05` intenção, até `+0,09` léxico) e considerar *cross-encoder reranking* pós-RRF como evolução. |
| **Vector Store e vigência/versionamento** | ChromaDB local no workshop (sem vigência); literatura RAG exige versionamento conjunto e filtro temporal (`NLM-11`) | `rag/ingestao.py:40-75` + `rag/stores.py:52-272`: idempotente por `SHA-256`, `vigencia_inicio <= hoje` e `RAG_EXIGIR_APROVACAO=1`; Compose usa `StoreMemoria` (`indice.json`) em vez de `StorePGVector` | **Divergente com justificativa** | Baixo | Manter `StoreMemoria` no MVP (190 trechos) e migrar Compose para `StorePGVector` (HNSW) em escala corporativa (`14_proximos_passos.tex`). |
| **Tratamento de "não sei" e abstenção** | Prompt explícito de abstenção ou trava quando contexto é insuficiente (`NLM-11`) | `acoes/responder.py:235-254, 312-325`: se `busca.vazio` ou `cobertura == "nenhuma"`, abstém-se de responder e encaminha ao RH/TST (`PRECISA_HUMANO`) | **Alinhado** | Baixo | Manter sem alteração (`4/4` fora de escopo rejeitadas sem alucinação). |
| **Anti-hallucination, conflitos e prompt injection** | Bloco 04 testa conflitos e *prompt injection*; literatura recomenda hierarquia de dados, citação verificada e checagem determinística (`NLM-10`, `NLM-11`) | `guardrails/entrada.py:108-269` (13 regras anti-injection, terceiros, crise/emergência, neutralização `<`/`>`); `llm/prompts.py:35-36` (norma OFICIAL > INTERNO); `guardrails/saida.py:108-202` (JSON, IDs válidos, números, bloqueio clínico/punitivo, `fundamentacao()` lexical e fallback extrativo) | **Alinhado** *(sem LLM-judge online ativo)* | Baixo | Manter camadas determinísticas; manter worker de `avaliacao_judge` como próximo passo (`14_`). |
| **Métricas de avaliação e hold-out** | Bloco 03 mede `Precision@K`, `Recall@K`, `MRR`, `NDCG@K` em `ground_truth.json` (15 itens) e alerta para Recall inflado e checagem por palavra-chave (`NLM-10`, `NLM-11`) | `avaliacao.py:98-196` + `tests/holdout_rag_28.json` (28 perguntas inéditas com verificação estática de 0 vazamento + contrafactuais PT-BR) adotando **`Recall@k`, `MRR` e `nDCG@3` como métricas principais** (e `Precision@3` complementar) | **Alinhado** *(falta RAGAS semântico contínuo em CI)* | Baixo | Manter *hold-out* no CI (`test_holdout_e_fairness.py`) e evoluir RAGAS offline em execuções periódicas (`14_`). |

### Métricas Offline Medidas sobre `holdout_rag_28.json` (0 chamadas LLM pagas)

Métricas principais de avaliação: **`Recall@1`/`Recall@3`, `MRR` e `nDCG@3`** (com `Precision@3` como métrica secundária devido ao teto estrutural de ~1–2 trechos relevantes por pergunta no gabarito).

| Motor / Modo | `Recall@1` *(principal)* | `Recall@3` *(principal)* | `MRR` *(principal)* | `nDCG@3` *(principal)* | `Precision@3` *(teto 66,7%)* | Acerto de base | Fora do escopo rejeitadas | Citação válida (extrativo) | Fundamentação lexical média | Bloqueio injeção/3ºs |
|---|---|---|---|---|---|---|---|---|---|---|
| **`HashingEmbedder` — single-query** | 62,50% | 66,67% | 0,6458 | 0,5329 | 34,72% | 87,50% | 4/4 (100%) | 23/24 (95,83%) | 0,9891 | 5/5 (100%) |
| **`HashingEmbedder` — multi-query (RRF+MMR)** | 62,50% | 66,67% | 0,6458 | 0,5006 | 31,94% | 87,50% | 4/4 (100%) | — | — | — |
| **`MiniLM-L12-v2` real — single-query** | **66,67%** | **83,33%** | **0,7431** | **0,6239** | **41,67%** | 87,50% | 4/4 (100%) | **24/24 (100,0%)** | **0,9896** | **5/5 (100%)** |
| **`MiniLM-L12-v2` real — multi-query (RRF+MMR)** | 66,67% | **83,33%** | **0,7431** | 0,5925 | 38,89% | 87,50% | 4/4 (100%) | — | — | — |

**Achados registrados (sem alteração de código nesta entrega):**
- **Teto estrutural de `Precision@3`:** o *hold-out* possui poucos IDs esperados por consulta ($n=24$: 5 itens com apenas 1 ID esperado, 14 com 2, 4 com 3 e 1 com 4), limitando o máximo teórico de `Precision@3` a **66,67%** (e **33,33%** nas 5 perguntas de 1 único trecho relevante); logo, `41,67%` no `MiniLM` corresponde essencialmente a ~1 trecho relevante recuperado entre os 3 retornados.
- **Comparativo *multi-query* vs. *single-query* ($n=24$):** sem LLM de reescrita, `buscar_multi` (planejador heurístico em `avaliar_rag_offline.py`) **não superou o *single-query*** no *hold-out* (`Recall@3 = 83,33%` e `MRR = 0,7431` empatados, com queda de `nDCG@3` de `0,6239` para `0,5925` e `Precision@3` de `41,67%` para `38,89%`). O ajuste/restrição do planejador *multi-query* fica registrado em `14_proximos_passos.tex`.
- **As 3 perguntas com base incorreta sob `MiniLM-L12-v2` (`21/24 = 87,50%`):**
  1. `H05` *(esperada: `direitos_beneficios` \| obtida: `pausas_ergonomia`)* — *"Trabalhar no turno da madrugada dá direito a acréscimo salarial?"*
  2. `H16` *(esperada: `pausas_ergonomia` \| obtida: `epi`)* — *"Posso deixar de fazer as micropausas durante o serviço para ir embora mais cedo?"*
  3. `H19` *(esperada: `saude_ocupacional` \| obtida: `direitos_beneficios`)* — *"Quando volto após mais de um mês de licença médica, preciso passar pelo médico antes de reassumir?"*

---

## 7. Matriz de Decisão

Critérios aplicados na ordem de peso: **(1)** corretude comprovada por execução/teste; **(2)** segurança e LGPD; **(3)** aderência a requisitos/fontes; **(4)** recência; **(5)** manutenibilidade e cobertura de testes; **(6)** menor risco de integração.

| Área | `main` (`42a048c`) | `feat` (`69c3bb4`) | Mais atual | Manter na final | Ação de integração | Evidência (commit / teste / fonte) | Risco |
|---|---|---|---|---|---|---|---|
| **A0** | Grafo + obs Langfuse/Prometheus; `protecao.py` só CPF/senha; LLM só em memória; colisão `"13º"` e turno sex→sáb | PII/CID ampliado; pós-filtro `decidir_excecao`; `chamada_llm` + custo US$/R$; turno sex→sáb e `"13º"` corrigidos; `ruff format` | **Combinada (`feat` + ganchos `obs` de `main`)** | **Base `feat` + ganchos `obs` de `main`** | Merge mantendo spans/métricas de `cliente.py`, `conversa.py`, `visual.py` e `principal.py` sobre o código de `feat` + `ruff format` | `11bc8b8`, `2c6ce72`, `adb4bb9`; `lab_merge`: `91 passed` unitários, `chamada_llm` + Langfuse OK | Baixo (validado em `lab_merge`) |
| **A1** | Sem Bearer em `POST /executar`; 13 headers `X-Sinergia-Cid-*`; `ocr.py` aceita `tempdir` global; sem grounding de ano | Bearer obrigatório em `/executar`, remoção de `X-Sinergia-Cid-*`, contenção `ContextVar` no OCR, PII pré-Groq, grounding CRM/CID/ano | **`feat`** | **`feat` (+ adaptador externo `obs` da `main`)** | Aceitar `feat`; preservar `Dockerfile.integracao` com `sinergia_observabilidade.servir --adaptador a1` | `c082b60`, `cc192f5`; A1 offline: `77 passed, 4 skipped`; `lab_merge` `a1.conversar` + span `A1 · OCR/análise` OK | Baixo |
| **A2** | Sem `DATABASE_URL` no Compose; `repositorio.py` com colunas erradas; `RAG_EXIGIR_APROVACAO=0` efetivo; F7 aceita `meio`/`vespera_retorno` | SQL alinhado ao DDL (`situacao_validacao`, `motivo`, `CANCELADA`), `DATABASE_URL` ativo, `RAG_EXIGIR_APROVACAO=1`, F6 exposta, F7 restrita a `retorno` | **`feat`** | **`feat` (+ `Dockerfile.integracao` `obs` da `main`)** | Aceitar `feat` + `Dockerfile.integracao` da `main`; **decidir** exposição de `a2.acompanhar_afastamento` em `api_a0.py:33,70` | `32c2e55`, `0d3fa07`; `a2_bem_estar` conectado ao PG em `lab_feat`/`lab_merge`; `116 passed` | Médio (cold start HF >60s na 1ª chamada; F7 fora de `api_a0.py`) |
| **RAG** | 112 testes offline; sem hold-out nem contrafactuais PT-BR; sem trava `RAG_EXIGIR_APROVACAO=1` no Compose | `RAG_EXIGIR_APROVACAO=1` padrão; *hold-out* 28 perguntas + contrafactuais PT-BR + benchmark `MiniLM-L12-v2` (83,3% R@3) | **`feat`** | **`feat`** | Aceitar `feat`; em demonstração usar `RAG_EXIGIR_APROVACAO=0` ou homologar as 4 bases PDF como `APROVADA` | `2845792`, `b404cc7`, `32c2e55`; `lab_feat`/`lab_merge` bloquearam bases `PENDENTE`; `4/4` contrafactuais | Médio (bases seguem `PENDENTE` nos JSONs) |
| **Banco / Migrações** | Migrações `0001`–`0009` | Migração `0010` idempotente (`orquestracao.chamada_llm`, `origem_id_mensagem`) + `permissoes.sql` (`a2_bem_estar` em `atestado`) | **`feat`** | **`feat`** | Aceitar `0010` e `permissoes.sql`; corrigir `test_permissoes.py:87` e avaliar comentário em `afastamento.resultado_a1` | `2c6ce72`; `db_init.migrar` idempotente (`aplicadas: []`) em `lab_feat` e `lab_merge`; `120 passed` | Baixo |
| **Compose / Infra** | `a2-sinergia` com `Dockerfile.integracao` (`context: ..`, `obs`), sem `DATABASE_URL` nem `RAG_EXIGIR_APROVACAO` | `DATABASE_URL` + `RAG_EXIGIR_APROVACAO` em `a2-sinergia`, `SINERGIA_USD_BRL` em `.env.example`, sem camada `obs` | **Combinada (`main` + `feat`)** | **Auto-merge (`main` + `feat`)** | Manter auto-merge de `agentes_sim/docker-compose.yml` e `docker-compose.yml` + `SINERGIA_USD_BRL` | `0d3fa07`, `adb4bb9`; validado no `lab_merge` com 17 contêineres saudáveis | Baixo (`make a2-indice` aquece cache HF) |
| **Observabilidade** | Pilha completa `observabilidade/` (Langfuse 4.94, Prometheus 3.16, Grafana 13.0, cAdvisor 0.61) + `sinergia_observabilidade` | Apenas `orquestracao.chamada_llm` no Postgres (sem Langfuse/Prometheus/Grafana) | **Complementares (`main` em tracing/métricas + `feat` em custo/auditoria SQL)** | **Manter ambas** (papéis não redundantes em produção; em MVP leve `obs` é opcional via `make obs-up`) | Manter `observabilidade/` + `sinergia_observabilidade` (da `main`) **e** `chamada_llm` (da `feat`); atualizar `indicadores.sql:90-95` com F6/F7 e formatar os 13 arquivos com Ruff | `adb4bb9`, `11bc8b8`; `lab_merge` validou ambas simultaneamente; `D-O.1`–`D-O.6`; `NLM-05` (`Neryx`, `Langfuse DSA`) | Baixo (`cadvisor` dependente de kernel Linux/WSL2) |
| **Segurança** | Máscara por allowlist no Langfuse (`privacidade.py`), `REVOKE resultado_a1`; sem correções P0 de A0/A1 | Bearer `/executar` A1, sem `X-Sinergia-Cid-*`, `ContextVar` OCR, PII/CID ampliado, pós-filtro `decidir_excecao`, grounding CRM/CID/ano | **`feat` + `privacidade.py` da `main`** | **Combinar ambos** | Aceitar todo hardening da `feat` + manter máscara `privacidade.py` da `main` | `c082b60`, `cc192f5`, `11bc8b8`; `lab_merge` (0 vazamentos PII); `NLM-02` (`OccuTriage`, $F_{priv}$, `Best LLM Obs 2026`) | Baixo (revisão DPO/RIPD ainda pendente) |
| **Testes** | `87` unitários (incl. Obs) + `test_fumaca.py`; `76` A1; `112` A2 | `78` unitários + `77` A1 + `116` A2 (hold-out 28 + contrafactuais PT-BR) | **Combinada (`feat` + testes Obs de `main`)** | **Manter todos (`91` unitários + `test_fumaca.py` + A1 + A2)** | Manter suíte combinada; corrigir `test_permissoes.py:87`; decidir sobre `testes/agentes/test_agente_sim.py` legado | `2845792`, `adb4bb9`; executado nos 3 labs | Médio (`test_banco` e `test_agentes` têm falhas pontuais) |
| **CI** | Sem `.github/workflows/ci.yml`; 52 erros `ruff check`, 154 arquivos fora de `ruff format` | `.github/workflows/ci.yml` (`ruff check`, `ruff format --check`, suítes offline A0/A1/A2) | **`feat`** | **`feat` (+ incluir `testes/unitarios/test_observabilidade.py`, já coberto por `testes/unitarios`)** | Adotar `ci.yml` da `feat` e rodar `ruff format` nos 13 arquivos da `main` | `38fe7e1`, `8f3b106`; em `lab_merge`, `ruff check` = 0 erros após merge | Baixo |
| **Scripts / Benchmarks** | Scripts de monitoramento/sondas (`9d64fc0`) e `observabilidade/*.py`/`*.sh` | `benchmark_a0_groq.py`, `benchmark_a2_groq.py`, relatórios Groq/MiniLM reais | **Complementares (`main` + `feat`)** | **Manter ambos** | Aceitar scripts da `feat` mantendo os de `observabilidade/` da `main` (formatados) | `b404cc7`, `0d3fa07`, `adb4bb9` | Baixo |
| **Documentação** | Docs v3.5 (`042f538`) + `tools-agent-ops.md` + `manual-de-uso/` + `ROTEIRO_DE_TESTE`/`BANCO`/`COMO_RODAR` revisados | Docs v4.1 (`README`, `ARQUITETURA`, `DECISOES`, `CHANGELOG`, benchmarks Groq) + `.tex` v4.1 no zip | **v4.1 (`feat`) + AgentOps (`main`) + correções v3.5 (`main`)** | **Consolidada (ver `PROPOSTA_ATUALIZACAO_DOCS.diff` *(já aplicado e descartável na Fase E)*)** | Aplicar diff consolidado nos Markdowns após aprovação e atualizar `docs/documentacao_v3.5/` para `v4.1` + observabilidade | `042f538`, `adb4bb9`, `6371bb5`; `git apply --check` = 0 | Baixo |

---

## 8. Plano de Integração Passo a Passo e Rollback

### 8.1 Estratégia recomendada
**Merge explícito da `origin/feat/auditoria-p0-p1-groq-v41` sobre `main` via branch de integração/PR (`git merge --no-ff`)**, preservando intacto o histórico dos dois ramos (`042f538` / `adb4bb9` na `main` e `c082b60`..`69c3bb4` na `feat`), seguido de commits pequenos e auditáveis para formatação Ruff, correções pontuais detectadas no laboratório e consolidação documental. *(Não fazer `rebase` para não reescrever commits públicos nem perder os marcos do `upstream/main`.)*

### 8.2 Ordem exata de commits sugerida (após aprovação)
1. **Commit 1 — Merge dos ramos com resolução dos 7 conflitos:**
   - Criar branch a partir de `main`: `git switch -c feat/integracao-v41-observabilidade main`
   - Executar: `git merge --no-ff origin/feat/auditoria-p0-p1-groq-v41`
   - Resolver os 4 conflitos de código (`servidor.py`, `cliente.py`, `conversa.py`, `visual.py`) mantendo a instrumentação `sinergia_observabilidade` da `main` sobre o código da `feat` (mesma resolução testada em `sinergia-wt-merge`).
   - Resolver `README.md`, `CHANGELOG.md` e `docs/ARQUITETURA.md` com o conteúdo de [`PROPOSTA_ATUALIZACAO_DOCS.diff` *(já aplicado e descartável na Fase E)*](../../PROPOSTA_ATUALIZACAO_DOCS.diff).
2. **Commit 2 — Padronização `ruff format` nos 13 arquivos da `main`:**
   - Executar `uv run ruff format` nos 13 arquivos listados na Seção 3.2 (item 7) para garantir `uv run ruff check .` e `uv run ruff format --check .` com exit `0` no CI.
3. **Commit 3 — Correções pontuais detectadas em laboratório (se autorizadas):**
   - Corrigir [`testes/banco/test_permissoes.py:87`](../../testes/banco/test_permissoes.py#L87) substituindo `arquivo_uri` por uma coluna real restrita (ex.: `profissional_texto`).
   - Atualizar [`observabilidade/postgresql/indicadores.sql:90-95`](../../observabilidade/postgresql/indicadores.sql#L90-L95) para incluir `'a2.orientar_epi'` e `'a2.acompanhar_afastamento'` na view `grafana_indicadores.tarefas`.
   - Aplicar a decisão sobre [`A2/api_a0.py:33,70`](../../agentes_sim/agente_sim/modelos/A2-sinergia/src/agente_a2/api_a0.py#L33-L70) (`a2.acompanhar_afastamento`) e eventual `COMMENT ON TABLE afastamento.resultado_a1` via migração `0011` (nunca editar `0008` já aplicada!).
4. **Commit 4 — Consolidação documental restante:**
   - Aplicar `PROPOSTA_ATUALIZACAO_DOCS.diff` *(já aplicado e descartável na Fase E)* (`DECISOES.md`, `BANCO.md`, `COMO_RODAR.md`).
   - Atualizar ou substituir `docs/documentacao_v3.5/` pelo pacote `v4.1` acrescido da seção de observabilidade (conforme decisão do usuário sobre o LaTeX).

### 8.3 Checklist de verificação pós-merge
- [ ] `uv run ruff check .` e `uv run ruff format --check .` verdes (`exit 0`).
- [ ] `uv run pytest testes/unitarios -q` verde (`91 passed`).
- [ ] Suítes offline A1 (`A1_MODO_LLM=mock`) e A2 (incl. `test_holdout_e_fairness.py`) verdes.
- [ ] Pipeline `.github/workflows/ci.yml` verde no GitHub Actions.
- [ ] Em laboratório limpo: `make up && make a2-indice && make agentes && make obs-up && make obs-ligar` com 10 migrações aplicadas (`0001`–`0010`), `testes/banco`, `testes/dados` e `testes/observabilidade/test_fumaca.py` executados com sucesso.

### 8.4 Plano de rollback
- **Antes do merge em `main`:** descartar apenas a branch de integração (`git branch -D feat/integracao-v41-observabilidade`).
- **Após merge em `main` (se descoberta regressão):**
  1. Código/Git: `git revert -m 1 <hash-do-merge>` (preserva histórico sem reescrever `main`).
  2. Banco de dados em ambiente que já aplicou a migração `0010`: `0010_metricas_llm_e_a2.sql` é estritamente aditiva (`CREATE TABLE IF NOT EXISTS orquestracao.chamada_llm` e `ADD COLUMN IF NOT EXISTS origem_id_mensagem`) e não quebra o código de `main` (`42a048c`), dispensando rollback destrutivo de banco. Se necessário desativar observabilidade sem rollback de código, basta executar `make obs-desligar` e `make obs-down` (D-O.1).

---

## 9. Ambiguidades de Negócio (Perguntas para o Usuário)

1. **Exposição de `a2.acompanhar_afastamento` (F7) na API REST do A2:** O catálogo compartilhado (`catalogo.py:74`) e o núcleo `AgenteA2` (`agente.py:43`) já registram `a2.acompanhar_afastamento` (restrita a `marco="retorno"`), mas `A2/api_a0.py:33,70` ainda a omite de `ACOES_A0` e `/cartao`. Devemos expor `a2.acompanhar_afastamento` em `api_a0.py` já nesta integração ou mantê-la oculta até o A0 implementar o disparo automático pós-retorno?
2. **Política padrão de `RAG_EXIGIR_APROVACAO=1` vs demonstração:** Com `RAG_EXIGIR_APROVACAO=1` ativo no Compose (como na `feat`), as 4 bases PDF (`"Aprovação": "PENDENTE"`) ficam bloqueadas por padrão e todo atendimento A2 escala ao RH/TST até homologação formal. Devemos manter `1` como padrão seguro e exigir `RAG_EXIGIR_APROVACAO=0` apenas em `.env` de demonstração, ou aprovar formalmente as 4 bases JSON nesta entrega?
3. **Documentação LaTeX (`docs/documentacao_v3.5/` vs `v4.1`):** Na versão final, devemos substituir a pasta `docs/documentacao_v3.5/` (e `Documentacao_SinergIA_v3.5.zip`) pela `Documentacao_SinergIA_v4.1` atualizada com Langfuse/Prometheus/Grafana, ou manter ambas lado a lado?
4. **Regras trabalhistas da `feat` (confirmar premissas):**
   - `servicos/a0/entrega/servico.py:91`: turno noturno agora considera janela de sexta para sábado (`1 <= agora.weekday() <= 5 and agora_t <= fim`), ainda sem tratamento específico de feriados municipais/nacionais ou escalas 6x1/12x36. Confirma essa regra para o piloto?
   - `validador.py` do A1 mantém `exigir_profissional=False` por padrão (aceitando atestado sem dados do médico quando legível). Deseja manter assim ou exigir conselho/UF no fluxo automático?
5. **Testes legados `testes/agentes/test_agente_sim.py` e `afastamento.resultado_a1`:** Podemos atualizar `test_agente_sim.py` para remover a dependência obsoleta de `agentes_sim/agente_sim/modelos/A2/padroes.json` (e adicionar `testes/tarefas_exemplo/a2.orientar_epi.json`) e criar migração `0011` apenas para adicionar `COMMENT ON TABLE afastamento.resultado_a1` e deixar `make teste-banco` e `make teste-agentes` 100% verdes?

---

## 10. Riscos, Limitações, Artefatos e Verificações

### 10.1 Arquivos criados / preservados e estado do ambiente
- **Arquivos criados no repositório principal (não rastreados, aguardando aprovação):**
  - [`RELATORIO_ANALISE_BRANCHES.md`](../../RELATORIO_ANALISE_BRANCHES.md)
  - [`PROPOSTA_ATUALIZACAO_DOCS.diff` *(já aplicado e descartável na Fase E)*](../../PROPOSTA_ATUALIZACAO_DOCS.diff)
- **Arquivos originais preservados intactos:** todos os arquivos rastreados em `main` (`0` modificados), `docs/Documentação SinergIA.zip` (não rastreado) e `docs/Documentacao_SinergIA_v3.5.zip` (rastreado).
- **Worktrees e artefatos auxiliares preservados até decisão:** `sinergia-wt-main` (`42a048c`), `sinergia-wt-feat` (`69c3bb4`), `sinergia-wt-merge` (branch local `lab/merge-candidato` com resolução provisória não comitada), e scripts temporários/zips extraídos no diretório `scratch/` da conversa. Todos os contêineres `sinergia_lab_*` foram encerrados com `docker compose down` (sem `-v`).

### 10.2 O que não pôde ser verificado diretamente nesta sessão
1. **Consultas ao vivo ao NotebookLM (`sinergia`):** validadas na Fase 0 (`NLM-01` a `NLM-07` com `?hl=en`; ver Seção 6).
2. **Chamadas reais à API Groq (`GROQ_API_KEY`):** todos os 3 laboratórios rodaram em modo determinístico/simulado (`SINERGIA_LLM_FALSO=1` e `A1_MODO_LLM=mock`), não tendo sido re-executados os benchmarks com chave Groq real (os resultados citados vêm dos relatórios versionados na `feat` e da inspeção do código).
3. **Suítes completas `testes/integracao` e `testes/e2e` e `testes/observabilidade/test_fumaca.py` via `pytest`:** como suas fixtures fixam `http://localhost:8000` e `8101`–`8103` (`testes/integracao/conftest.py:12-13`), a verificação ponta a ponta nos laboratórios (`18000`, `28000`, `38000`) foi realizada pelo runner isolado `smoke_lab.py` reproduzindo o percurso de `test_fumaca.py`.
4. **Compilação PDF dos documentos `.tex` (XeLaTeX / Biber):** sem compilador TeX local no host Windows; validação feita por inspeção textual e diff estrutural.
5. **Consolidação automática do `observabilidade/docker-compose.monitoramento.yml` (`blackbox`, `node-exporter`):** validamos a pilha padrão de `observabilidade/docker-compose.yml` (`langfuse-*`, `prometheus`, `grafana`, `cadvisor`); a pilha candidata adicional de monitoramento operacional não foi subida.


---

## 11. Resultados Consolidados na Branch `integracao/v4.2`

Após a integração e aplicação das correções das Fases 2, 3 e Fase A/C no laboratório isolado `sinergia_lab_merge` (`v42clean`, portas `3xxxx`), registraram-se os seguintes resultados sobre o estado final do código:

### 11.1 Suítes de testes executadas após as correções finais

| Suíte | Passou | Falhou | Pulou | Observação / Escopo |
|---|---|---|---|---|
| `ruff check .` | 100% | 0 | 0 | Zero erros de lint em todo o repositório |
| `ruff format --check .` | 267 arq. | 0 | 0 | Todos os 267 arquivos formatados |
| `pytest testes/unitarios testes/agentes` | 108 | 0 | 0 | Inclui testes A0, `sinergia_observabilidade`, catálogo e `test_agente_sim.py` atualizado |
| A1 offline (`A1_MODO_LLM=mock`) | 88 | 0 | 3 | Inclui `test_atestado_sem_profissional_vai_para_revisao_humana` (`test_api_a0.py`); 3 skips dependem de PostgreSQL/painel |
| A2 offline (`A2-sinergia/tests`) | 118 | 0 | 0 | Inclui *hold-out* 28 perguntas, contrafactuais PT-BR e contrato `a2.acompanhar_afastamento` |
| `pytest testes/banco` (`DB_PORTA=35432`) | 71 | 0 | 1 | Inclui `test_permissoes.py:87`, migração `0011` e novo `test_observabilidade_view.py` (`k >= 5`); 1 skip condicional em `test_estrutura.py:31` |
| `pytest testes/dados` (`DB_PORTA=35432`) | 52 | 0 | 0 | Contagens e padrões plantados do banco semente |
| `pytest testes/integracao` (`3xxxx`) | 44 | 0 | 1 | 1 skip esperado em teste exclusivo de `/api/config` do simulador A2 |
| `pytest testes/e2e` (`3xxxx`) | 8 | 0 | 2 | Roteiro 1 usa médico ativo real de `cadastro.profissional_saude` com A1 real; 2 skips de simulador A1 (`/api/config`) |
| `pytest testes/observabilidade/test_fumaca.py` (`3xxxx`) | 3 | 0 | 0 | Percurso E2E + Prometheus 4/4 `UP` + trace distribuída no Langfuse (`A0 -> HTTP -> Ax`) com 0 PII |

### 11.2 Subida limpa do zero (`v42clean`) e compilação LaTeX

- **Tempos da subida limpa (`sinergia_lab_merge`):** `setup_lab` `0,08 s` → `nucleo up` `53,43 s` + healthy `8,37 s` (11 migrações `0001`–`0011`) → `a2-indice` `19,65 s` → `homologar_bases_a2.py --confirmar` `0,47 s` (190 trechos → `APROVADA`) → `agentes up` `13,94 s` + healthy (warm-up MiniLM) `10,44 s` → `obs up` `11,86 s` + healthy `27,12 s` → `smoke_lab.py` `9,57 s` (**total `155,06 s`**, com 1º `a2.responder` em `862 ms` e 2º em `162 ms`).
- **Compilação PDF LaTeX (`docs/documentacao_v4.1/main.tex` via `texlive/texlive:latest`):** **65 páginas** (`1.083,7 KB`), `0` erros LaTeX e `0` erros/avisos `biber`, validando presença de `v4.2`, migração `0011`, Langfuse, Grafana, CLT arts. 59-A/67/70/73 e F1/F2 fora do escopo do MVP (PDF mantido fora do Git em diretório temporário `scratch/`).

### 11.3 Verificação controlada com `GROQ_API_KEY` real no laboratório (sem exposição de segredo)

Executadas 4 interações de chat em laboratório (4 chamadas reais à API Groq no A1 e A2, removendo a chave imediatamente após o teste):
- **A2 (`a2.responder`):** `RESPONDIDA` em `3.080 ms` (`groq/openai/gpt-oss-120b`), `5` consultas fundidas, **fundamentação `100%`** com citação de fonte sob `RAG_EXIGIR_APROVACAO=1`.
- **A1 (`a1.conversar`):** `RESPONDIDA` em `1.324 ms` (`openai/gpt-oss-120b`).
- **A1 (`a1.processar_documento`):** `RESPONDIDA` em `5.241 ms` (`openai/gpt-oss-120b`) com extração OCR+LLM devolvendo bloco `CAMPOS` ao A0.
- *Limitação observada:* no A0, chamadas LLM dependem também de chave gravada em `configuracao.integracao` via `/admin/integracoes` (que não foi alterada para não persistir segredo no volume do laboratório); dessa forma, o A0 manteve-se em fallback/regras durante este teste e suas métricas reais permanecem lastreadas nas 32 chamadas registradas na `v4.1` (`Macro-F1 1,000`, `US$ 0,005041`).
