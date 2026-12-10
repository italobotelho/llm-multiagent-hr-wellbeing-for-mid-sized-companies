# SinergIA 2 — AgentOps, etapa 1: observabilidade e monitoramento

Guia de instalação, operação, manutenção e extensão da camada de observabilidade do SinergIA 2
(Langfuse + OpenTelemetry + Prometheus + Grafana + cAdvisor).

**Atalho** (sistema completo com observabilidade, a partir do repositório limpo):

```bash
make up && make agentes      # sistema principal (como sempre)
make obs-up                  # gera segredos locais e sobe Langfuse, Prometheus, Grafana, cAdvisor
make obs-ligar               # liga métricas e traces no A0 e nos agentes (recria os contêineres)
make obs-verificar           # confere saúde, alvos, conectividade e exposição
```

| Interface | Endereço | Login |
|---|---|---|
| Langfuse (traces) | http://localhost:3000 | `admin@sinergia2.local` + `LANGFUSE_ADMIN_SENHA` de `observabilidade/.env` |
| Grafana (dashboards) | http://localhost:3001 | `admin` + `GRAFANA_ADMIN_SENHA` de `observabilidade/.env` |
| Prometheus (métricas) | http://localhost:9090 | sem login (só em 127.0.0.1) |

---

## 1. Visão geral

### 1.1 Objetivo

Dar visibilidade operacional ao sistema multiagente — o que cada agente fez, quanto demorou, onde falhou e quanto
LLM foi usado — **sem mudar o comportamento do SinergIA 2**. A camada é transversal e opcional: desligada (padrão sem o
arquivo `observabilidade/.env.instrumentacao`), o sistema roda exatamente como antes; ligada, se o Langfuse, o
Prometheus ou o Grafana caírem, os agentes continuam atendendo (testado, ver §10).

### 1.2 Ferramentas e papel de cada uma no SinergIA 2

| Ferramenta | O que é | Papel aqui |
|---|---|---|
| **Langfuse 4.94** (self-hosted) | Plataforma de observabilidade de LLM/agentes | Traces de cada solicitação: execução do LangGraph (nós e decisões das arestas), chamadas aos agentes, chamadas ao LLM (modelo, tokens, latência, erros), OCR do A1, RAG/embeddings do A2, status final. |
| **OpenTelemetry** (SDK 1.45/1.46, W3C Trace Context) | Padrão de rastreamento distribuído | O SDK do Langfuse 5.3 é construído sobre OTel. O cabeçalho `traceparent` liga o span do A0 ao span do agente em outro contêiner: uma trace só. Sem Collector. |
| **Prometheus 3.16** | Banco de séries temporais | Coleta a cada 15 s as métricas operacionais (requisições, latência, erros, falhas de comunicação, operações) pela rede interna. |
| **Grafana 13.0** | Painéis | Três dashboards provisionados: visão geral, desempenho dos agentes, infraestrutura. |
| **cAdvisor 0.61** | Métricas de contêineres | CPU, memória e rede por contêiner (um contêiner leve, só leitura). |

### 1.3 Escopo da etapa 1

Dentro: rastreamento (Langfuse/OTel), métricas (Prometheus), painéis (Grafana), contêineres (cAdvisor), privacidade da
telemetria, ligar/desligar, documentação e testes.
Fora (próximas etapas, §10.4): avaliações automáticas (DeepEval, Ragas, LLM-as-judge), Instructor, LiteLLM, Presidio,
Guardrails, alertas (Alertmanager), novos contratos Pydantic.

---

## 2. Arquitetura

### 2.1 Arquitetura original identificada

| Peça | O que faz (confirmado no código) |
|---|---|
| **A0** `servicos/a0` (contêiner `a0`, porta 8000) | FastAPI + Jinja2/HTMX; orquestrador com **LangGraph 1.2** (checkpoint no PostgreSQL, schema `langgraph`); APScheduler; único que fala com pessoas e agentes. |
| Grafo da conversa (`grafo/conversa.py`) | Nós: `receber → proteger → classificar → (responder_a0 \| abrir_ou_carregar_caso \| preparar_a2) → despachar → (aguardar_resultado [interrupt] →) aplicar_resultado → tratar_eventos → enfileirar_entrega`. Arestas condicionais: `depois_de_classificar`, `depois_de_abrir`, `depois_de_despachar`, `depois_de_aguardar`. Estado `Estado` (TypedDict) com texto, nome, ids — **sensível**. |
| LLM do A0 (`llm.py`) | Groq via `langchain-groq` (`openai/gpt-oss-20b` rápido, `openai/gpt-oss-120b` principal), saída estruturada; chave cifrada no banco; modo falso sem chave. Usado em classificar assunto, cumprimento, intenção do chat do RH e exceções. |
| **A1** = A1-Sinergia (`agentes_sim/agente_sim/modelos/A1-sinergia`, contêiner `a1-sinergia`, 8101 interna) | Recepção de atestados: OCR (RapidOCR/PyMuPDF), extração estruturada (ChatGroq ou `MockLLM` — aqui `A1_MODO_LLM=mock`), registro no banco com o papel `a1_recepcao`. |
| **A2** = A2-Sinergia (`.../A2-sinergia`, contêiner `a2-sinergia`, 8102 interna) | Bem-estar e orientação: **RAG** híbrido (BM25 + embeddings `paraphrase-multilingual-MiniLM-L12-v2` em CPU, 4 bases em PDF), guardrails, LLM Groq opcional (sem chave → respostas extrativas). Estado em SQLite. |
| **A3** = simulado (`agentes_sim/agente_sim`, contêiner `agente-a3`, 8103) | Respostas por modelos JSON, modo automático/manual, console HTMX. Sem banco. |
| Comunicação | HTTP REST, envelope `sinergia/1`: A0 → `POST /tarefas` (200 síncrono / 202 assíncrono); agentes → `POST /agentes/registrar`, `/agentes/{X}/sinal`, `/agentes/resultados`. Token Bearer por agente. |
| Dados | PostgreSQL 16 (`db`, 127.0.0.1:5432) com papéis por serviço; Mailpit (8025/1025); Adminer (8080). |
| Docker | Projetos `sinergia2` (núcleo) e `sinergia2-agentes`; rede `sinergia2-rede`; volumes `pg_dados`, `arquivos`, `backups`, `a1_cadastro`, `a2_*`, `agentes_sim_dados`; healthcheck em todos. |
| Logs | Texto, uma linha por evento (`sinergia_comum/logs.py`); chamadas LLM guardadas em memória (últimas 50) e tráfego dos agentes em `orquestracao.tarefa_agente`. |
| Observabilidade existente | Nenhuma (sem métricas, traces ou painéis). |

### 2.2 Arquitetura após a implementação

```mermaid
flowchart LR
  subgraph Host["Host (127.0.0.1)"]
    NAV[Navegador]
  end
  subgraph Rede["rede sinergia2-rede"]
    A0["a0 :8000<br/>FastAPI + LangGraph<br/>/metrics :9464 (interna)"]
    A1["a1-sinergia :8101<br/>/metrics :9464"]
    A2["a2-sinergia :8102<br/>/metrics :9464"]
    A3["agente-a3 :8103<br/>/metrics :9464"]
    DB[(db :5432)]
    LFW["langfuse-web :3000<br/>(OTLP /api/public/otel)"]
    PROM["prometheus :9090"]
  end
  subgraph Obs["rede sinergia2-obs (só observabilidade)"]
    LFWK[langfuse-worker]
    LPG[(langfuse-postgres)]
    CH[(langfuse-clickhouse)]
    RD[(langfuse-redis)]
    S3[(langfuse-minio)]
    GRA["grafana :3000"]
    CAD["cadvisor :8080"]
  end
  A0 -- "POST /tarefas + traceparent" --> A1 & A2 & A3
  A0 --> DB
  A0 & A1 & A2 & A3 -. "spans OTLP/HTTP (assíncrono)" .-> LFW
  PROM -. "coleta :9464 a cada 15 s" .-> A0 & A1 & A2 & A3
  PROM -.-> CAD
  LFW --> LPG & CH & RD & S3
  LFWK --> LPG & CH & RD & S3
  GRA --> PROM
  NAV -- ":3000" --> LFW
  NAV -- ":3001" --> GRA
  NAV -- ":9090" --> PROM
  NAV -- ":8000" --> A0
```

`langfuse-web` e `prometheus` são os únicos serviços da observabilidade que entram na `sinergia2-rede`; o resto fica
isolado na `sinergia2-obs`. Nenhum serviço do SinergIA passou a depender da observabilidade (sem `depends_on`).

### 2.3 Trace distribuída A0 → A2 (sequência real)

```mermaid
sequenceDiagram
  autonumber
  participant P as Pessoa (navegador)
  participant A0 as A0 (a0)
  participant G as LangGraph (no A0)
  participant A2 as A2 (a2-sinergia)
  participant LF as Langfuse
  P->>A0: POST /chat/mensagem
  A0->>G: span "A0 · conversa" (raiz, sessão = pseudônimo da conversa)
  G->>G: nós receber, proteger, classificar → aresta depois_de_classificar = "preparar_a2"
  G->>A2: span "A0 → A2 · a2.responder" — POST /tarefas<br/>traceparent: 00-<trace>-<span>-01<br/>baggage: langfuse_trace_id=<trace>
  A2->>A2: span "A2 · POST /tarefas" (filho do span do A0)<br/>→ "A2 · executar TAREFA" → "A2 · RAG busca híbrida" → "A2 · embedding da consulta"
  A2-->>G: 200 RESULTADO
  G->>G: aplicar_resultado, tratar_eventos, enfileirar_entrega
  A0-->>P: resposta no chat
  A0--)LF: spans do A0 (lote em segundo plano)
  A2--)LF: spans do A2 (lote em segundo plano)
  Note over LF: mesma trace_id → uma árvore só, com os dois contêineres
```

O `baggage` carrega **apenas** `langfuse_trace_id` (o mesmo id do `traceparent`): é o aviso do SDK de que a raiz da
trace já existe no A0; sem ele o span do agente apareceria como uma trace à parte na lista do Langfuse.

### 2.4 Coleta de métricas

```mermaid
flowchart LR
  subgraph Servico["Cada serviço (A0, A1, A2, A3)"]
    MW["Middleware ASGI<br/>sinergia_http_*"] --> REG[(registro prometheus_client)]
    OPS["operacao(...)<br/>sinergia_operacao_*"] --> REG
    CLI["A0: cliente dos agentes<br/>sinergia_agente_*"] --> REG
    REG --> SRV["servidor HTTP interno :9464/metrics"]
  end
  PROM[Prometheus] -- "GET /metrics a cada 15 s<br/>rede sinergia2-rede" --> SRV
  PROM -- "a cada 30 s" --> CAD[cAdvisor :8080]
  PROM --> TSDB[(volume prometheus_dados<br/>15 dias / 2 GB)]
```

### 2.5 Consulta e visualização no Grafana

```mermaid
flowchart LR
  U[Pessoa] -- "http://localhost:3001" --> GF[Grafana]
  GF -- "PromQL (fonte provisionada 'Prometheus')" --> PR[Prometheus]
  GF -. "provisionamento (somente leitura)" .- ARQ["observabilidade/grafana/<br/>provisioning + dashboards/*.json"]
```

### 2.6 Decisões de arquitetura (e por quê)

| Decisão | Motivo |
|---|---|
| Pilha em **Compose separada** (`observabilidade/docker-compose.yml`, projeto `sinergia2-obs`), não profiles | Sobe/desce sem tocar no núcleo; segredos próprios; os dados do Langfuse não entram no `make reset` do núcleo. |
| **Langfuse v4 self-hosted** com os 6 serviços da compose oficial, sem AI gateway nem exportação em lote | v4 é a linha suportada e a única que recebe OTLP; o SDK Python 5.x exige servidor v4. Os serviços de apoio são obrigatórios na v4. |
| **Sem OpenTelemetry Collector** | O SDK do Langfuse já exporta OTLP/HTTP direto e propaga W3C; um Collector só acrescentaria um contêiner. |
| **TracerProvider próprio, não global** | O FastAPI 0.16x liga telemetria OTel **nativa** quando encontra um provider global; isso criaria spans do FastAPI no meio da cadeia (e mudaria o comportamento de bibliotecas). Com provider próprio, nenhuma outra biblioteca é afetada. |
| **Métricas numa porta interna 9464** (não em `/metrics` da porta da app) | O A0 publica 8000 em 0.0.0.0 e o A3 publica 8103: `/metrics` ali ficaria exposto. A 9464 não é publicada no host. |
| **Lançador `sinergia_observabilidade.servir`** para A1, A2 e A3 | Instrumenta o app e chama o comando original (mesmo uvicorn/`main`), **sem editar o código** dos agentes. |
| **Adaptadores** (A1: OCR, extração; A2: RAG, embeddings, execução) | Spans técnicos dentro dos agentes por "embrulho" de funções; o retorno volta intacto. |
| **Hook de configuração do LangChain** | Todo `invoke` LangChain/LangGraph ganha o `CallbackHandler` do Langfuse sem mexer nos callbacks/config existentes; um handler novo por execução raiz (seguro entre threads). |
| **A2 ganhou `Dockerfile.integracao`** (contexto na raiz, como o A1) | O Dockerfile próprio do A2 não vê `pacotes/`. As camadas pesadas são as mesmas (cache reaproveitado; torch e `pip install -e` vieram do cache). |
| **`pip freeze` como restrição** nas imagens A1/A2 | As dependências do A1/A2 não têm versão fixa; a restrição garante que **nenhum** pacote já instalado mude de versão (conferido: 0 alterações, só acréscimos). |
| **cAdvisor incluído**, com métricas reduzidas | Um contêiner, ~25 MB de RAM, sem porta publicada. |
| **PostgreSQL do SinergIA como fonte do Grafana: não nesta etapa** | `orquestracao.tarefa_agente` guarda o envelope completo (dados pessoais); exigiria uma visão agregada nova (migração) e um papel só-leitura. As mesmas contagens por agente/ação já vêm do Prometheus. Fica como próxima etapa (§10.4). |

---

## 3. Serviços e portas

Portas do SinergIA 2 **não mudaram** (8000, 8025, 1025, 8080, 127.0.0.1:5432, 8101 interna/127.0.0.1:8101 do console
do A1, 8102 interna, 8103). Portas novas no host, todas presas a 127.0.0.1 e verificadas livres (não estavam em uso:
3000, 3001, 9090; 5432/6379/8123/9000 do Langfuse **não** são publicadas para não conflitar).

| Serviço | Container | Porta interna | Porta externa | URL | Rede | Finalidade |
|---|---|---|---|---|---|---|
| langfuse-web | sinergia2-obs-langfuse-web-1 | 3000/tcp | 127.0.0.1:3000 | http://localhost:3000 (host) · http://langfuse-web:3000 (rede) | sinergia2-obs, sinergia2-rede | Interface do Langfuse e ingestão OTLP (`/api/public/otel`) |
| langfuse-worker | sinergia2-obs-langfuse-worker-1 | 3030/tcp | — | — | sinergia2-obs | Processa a fila de ingestão |
| langfuse-postgres | sinergia2-obs-langfuse-postgres-1 | 5432/tcp | — | — | sinergia2-obs | Metadados do Langfuse (usuários, projetos, chaves) |
| langfuse-clickhouse | sinergia2-obs-langfuse-clickhouse-1 | 8123, 9000/tcp | — | — | sinergia2-obs | Armazenamento das traces/observações |
| langfuse-redis | sinergia2-obs-langfuse-redis-1 | 6379/tcp | — | — | sinergia2-obs | Fila e cache |
| langfuse-minio | sinergia2-obs-langfuse-minio-1 | 9000, 9001/tcp | — | — | sinergia2-obs | Armazenamento S3 dos eventos brutos |
| prometheus | sinergia2-obs-prometheus-1 | 9090/tcp | 127.0.0.1:9090 | http://localhost:9090 | sinergia2-obs, sinergia2-rede | Coleta e guarda métricas |
| grafana | sinergia2-obs-grafana-1 | 3000/tcp | 127.0.0.1:3001 | http://localhost:3001 | sinergia2-obs | Dashboards |
| cadvisor | sinergia2-obs-cadvisor-1 | 8080/tcp | — | http://cadvisor:8080/metrics (rede) | sinergia2-obs | Métricas dos contêineres |
| métricas do A0 | sinergia2-a0-1 | 9464/tcp | — | http://a0:9464/metrics | sinergia2-rede | `/metrics` interno do A0 |
| métricas do A1 | sinergia2-agentes-a1-sinergia-1 | 9464/tcp | — | http://a1-sinergia:9464/metrics | sinergia2-rede | `/metrics` interno do A1 |
| métricas do A2 | sinergia2-agentes-a2-sinergia-1 | 9464/tcp | — | http://a2-sinergia:9464/metrics | sinergia2-rede | `/metrics` interno do A2 |
| métricas do A3 | sinergia2-agentes-agente-a3-1 | 9464/tcp | — | http://agente-a3:9464/metrics | sinergia2-rede | `/metrics` interno do A3 |

Dependências: `langfuse-web`/`worker` dependem de Postgres, ClickHouse, Redis e MinIO saudáveis; `grafana` depende do
`prometheus`. Os serviços do SinergIA não dependem de nenhum deles.

**Por que só três portas publicadas:** só há interface humana no Langfuse, no Grafana e no Prometheus. O tráfego de
máquina (spans, coletas) fica nas redes internas. Tudo em 127.0.0.1: para acesso de outra máquina, use um túnel SSH
(`ssh -L 3001:127.0.0.1:3001 servidor`) em vez de abrir a porta.

---

## 4. Instalação e execução

Pré-requisitos: Docker Engine com Compose ≥ 2.24 (testado com Compose 5.8), `make`, `python3`, `uv` (testes), ~3 GB
de RAM livres para a pilha (medido: ≈2,3 GB em repouso) e ~2 GB de disco para começar.

```bash
# 1) Variáveis de ambiente (gera observabilidade/.env e observabilidade/.env.instrumentacao, permissão 600, fora do Git)
make obs-config
#    Ver/alterar portas, retenção, senhas: edite observabilidade/.env ANTES do primeiro obs-up
#    (senhas e chaves do Langfuse são gravadas no banco dele na primeira subida).

# 2) Dependências Python (só para rodar os testes no host; as imagens instalam sozinhas)
uv sync --all-extras

# 3) Construir as imagens (núcleo e agentes já incluem a camada de instrumentação)
docker compose build
docker compose --env-file .env --env-file agentes_sim/.env -f agentes_sim/docker-compose.yml build

# 4) Iniciar o sistema principal (sem mudança de comportamento)
make up && make agentes

# 5) Iniciar SOMENTE a observabilidade (funciona com o núcleo parado; cria a rede se preciso)
make obs-up

# 6) Sistema completo (principal + observabilidade + instrumentação ligada)
make tudo-obs                 # = make up agentes obs-up obs-ligar

# 7) Ligar / desligar a instrumentação no A0 e nos agentes (recria só os contêineres que mudaram)
make obs-ligar
make obs-desligar

# 8) Parar SOMENTE a observabilidade (mantém os dados; o SinergIA continua no ar)
make obs-down

# 9) Reiniciar serviços
make obs-reiniciar                    # todos da observabilidade
make obs-reiniciar S=grafana          # um só
docker compose restart a0             # um serviço do núcleo

# 10) Status dos contêineres
make status          # núcleo e agentes
make obs-status      # observabilidade

# 11) Logs
make obs-logs
docker compose --env-file observabilidade/.env -f observabilidade/docker-compose.yml logs -f --tail=100 langfuse-web
docker logs -f --tail=100 sinergia2-a0-1 | grep sinergia.obs

# 12) Verificar endpoints, alvos, conectividade entre contêineres e exposição (só leitura)
make obs-verificar
curl -s http://127.0.0.1:3000/api/public/health
curl -s http://127.0.0.1:3001/api/health
curl -s http://127.0.0.1:9090/-/ready
curl -s 'http://127.0.0.1:9090/api/v1/query?query=up'
docker exec sinergia2-a0-1 curl -s http://localhost:9464/metrics | grep '^sinergia_' | head
docker exec sinergia2-obs-prometheus-1 wget -qO- http://a2-sinergia:9464/metrics | grep sinergia_operacao | head
docker exec sinergia2-a0-1 curl -s http://langfuse-web:3000/api/public/health

# 13) Testes
make teste-obs        # unitários da camada + fumaça ponta a ponta (A0→A1/A2/A3, Prometheus, Langfuse, privacidade)
make teste-unit       # inclui testes/unitarios/test_observabilidade.py
make teste            # suíte completa do projeto

# 14) Regenerar os dashboards depois de editar o gerador
make obs-dashboards
```

`make down` também para a observabilidade (se configurada) para que a rede `sinergia2-rede` possa ser removida;
`make reset` apaga só os volumes do núcleo/agentes — **os dados da observabilidade são preservados**.

---

## 5. Guia do Langfuse

**Acessar:** http://localhost:3000 → e-mail `admin@sinergia2.local` (ou `LANGFUSE_ADMIN_EMAIL`) e a senha
`LANGFUSE_ADMIN_SENHA` (`grep LANGFUSE_ADMIN_SENHA observabilidade/.env`). Cadastro de novos usuários desligado.

**Projeto e chaves:** criados automaticamente na primeira subida (organização e projeto `sinergia2`, "SinergIA 2"),
com as chaves `LANGFUSE_PUBLIC_KEY`/`LANGFUSE_SECRET_KEY` geradas pelo `make obs-config`. As mesmas chaves vão para
`observabilidade/.env.instrumentacao`, lido pelo A0 e pelos agentes. Para trocar: Settings → API Keys → *Create new*;
copie para `.env.instrumentacao` (`LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`) e rode `make obs-ligar`; depois
revogue a antiga. (As variáveis `LANGFUSE_INIT_*` só agem na primeira subida.)

**Ver uma trace:** menu *Tracing*. O filtro padrão `isRootObservation:true` lista uma linha por solicitação:

| Raiz | Nome da trace | Quando |
|---|---|---|
| `A0 · conversa` | `sinergia.conversa` | cada mensagem do funcionário no chat (uma execução do grafo) |
| `A0 · retomada do grafo` | `sinergia.conversa` | RESULTADO assíncrono que retoma um grafo em espera |
| `A0 · chat de dados do RH` / `A0 · ação confirmada no chat do RH` | `sinergia.chat_rh` | perguntas e ações do RH |
| `A0 → A3 · a3.rotina_diaria` (e outras) | o próprio nome | TAREFAS do agendador e despachos fora do chat |
| `A0 · POST /agentes/resultados` | o próprio nome | RESULTADO assíncrono recebido de um agente |

Clique na linha para abrir a árvore. Saída da raiz `A0 · conversa` = **status final** (`tipo_rota`, `acao`, `status`
do despacho, `destino`, `estado` do caso, `interrompido`).

**Identificar os agentes:** pelo prefixo do nome de cada observação — `A0 …` (orquestrador), `A0 → A2 · a2.responder`
(chamada do A0 ao A2, tipo *AGENT*), `A2 · POST /tarefas` (recebida **dentro do contêiner do A2**), `A2 · …`
(operações internas). Os metadados de cada span trazem `servico`.

**Ver os nós do LangGraph:** dentro de `A0 · conversa` há o span `LangGraph` e, abaixo, um span por nó
(`receber`, `proteger`, `classificar`, `preparar_a2`, `despachar`, `aplicar_resultado`...). As **decisões de
roteamento** aparecem como spans das arestas (`depois_de_classificar`, `depois_de_despachar`...) cuja *output* é o nó
escolhido (ex.: `"preparar_a2"`); a saída de `classificar` mostra `tipo_rota` e `rota.como/intencao`. Metadados
`langgraph_node`, `langgraph_step` e `langgraph_triggers` também ficam visíveis.

**Identificar erros:** filtro *Level = ERROR* (ou coluna *Status Message*). Erros do LLM (ex.: `Connection error.`),
falhas de comunicação (`A2: rede`, `A1: http`...) e exceções dos agentes aparecem com mensagem já limpa de dados.

**Tokens e latência:** observações do tipo *GENERATION* (`ChatGroq`, dentro de `llm.*` ou do nó que chamou):
modelo (ex.: `openai/gpt-oss-20b`), tokens de entrada/saída/raciocínio (*usage*) e latência.
Colunas *Latency*, *Input/Output Tokens* e *Total Cost* na lista; *Dashboards* do Langfuse agregam por modelo.
**Custo:** o Langfuse só calcula se conhecer o preço do modelo. Para os modelos da Groq, cadastre em
*Settings → Models → Add model definition* (nome `openai/gpt-oss-20b`, *match pattern* `(?i)^openai/gpt-oss-20b$`,
preços por token de entrada/saída da tabela da Groq); passa a valer para as próximas observações.

**Acompanhar uma solicitação entre contêineres:** abra a raiz e expanda `A0 → A2 · a2.responder`: o filho
`A2 · POST /tarefas` veio do outro contêiner (mesma *Trace ID*, `parentObservationId` = span do A0). No A2 seguem
`A2 · executar TAREFA` (saída: `status`, `modo` — `extrativo`, `llm`, `cache`, `guardrail`...), `A2 · RAG busca híbrida`
(tipo *RETRIEVER*: nº de consultas, intenção, nº de trechos, bases, melhor pontuação) e `A2 · embedding da consulta`
(tipo *EMBEDDING*: modelo e dimensão). No A1: `A1 · executar TAREFA`, `A1 · OCR do documento` (*TOOL*: mime,
legibilidade, confiança média, nº de caracteres), `A1 · extração estruturada`, `A1 · análise da conversa`.
*Sessions* agrupa as mensagens da mesma conversa (sessão = pseudônimo `conversa-<hash>`, nunca o id do usuário).

**O que nunca aparece:** textos das mensagens, do atestado, do OCR, das perguntas e dos trechos do RAG; nomes; CPF;
ids de colaborador/usuário/caso; prompts e respostas do LLM (aparecem só como `[omitido: N car.]`). Ver §9.1.

---

## 6. Guia do Prometheus

**Acessar:** http://localhost:9090 (só no host; sem login — não exponha fora de 127.0.0.1).

**Targets monitorados:** *Status → Targets* (ou `curl -s localhost:9090/api/v1/targets`). Jobs: `sinergia-a0`,
`sinergia-a1`, `sinergia-a2`, `sinergia-a3` (rótulos `componente=A0..A3`, `camada=nucleo|agente`) e `prometheus`,
`grafana`, `cadvisor` (`camada=observabilidade`). *State = UP* e *Last Scrape* recente = coletando.

**Métricas sendo coletadas?** Em *Graph*, consulte `up` ou `count by (job) ({__name__=~"sinergia_.*"})`.

**Métricas do SinergIA** (labels sempre de baixa cardinalidade):

| Métrica | Tipo | Labels | Onde |
|---|---|---|---|
| `sinergia_http_requisicoes_total` | counter | servico, metodo, rota (modelo, ex. `/agentes/{agente}/sinal`), status | todos |
| `sinergia_http_duracao_segundos` | histogram | servico, metodo, rota | todos |
| `sinergia_http_em_andamento` | gauge | servico | todos |
| `sinergia_agente_tarefas_total` | counter | agente, acao, resultado (`ok`, `erro_agente`, `aguardando`, `falha`) | A0 |
| `sinergia_agente_tarefa_duracao_segundos` | histogram | agente, acao | A0 |
| `sinergia_agente_falhas_comunicacao_total` | counter | agente, motivo (`nao_cadastrado`, `nao_aprovado`, `rede`, `http`, `resultado_invalido`, `outro`) | A0 |
| `sinergia_agente_tarefas_em_andamento` | gauge | agente | A0 |
| `sinergia_operacao_duracao_segundos` | histogram | servico, operacao (`a0.grafo_conversa`, `a0.chat_rh`, `a1.ocr`, `a1.extracao`, `a1.executar`, `a2.rag_busca`, `a2.embedding`, `a2.executar`...), resultado | todos |
| `sinergia_dependencia_disponivel` | gauge | servico, dependencia (`banco`) | A0 |
| `up` | gauge | job, componente, camada | Prometheus |

**Exemplos de PromQL**

```promql
up{camada=~"nucleo|agente"}                                                    # serviços no ar (1/0)
sum by (componente) (rate(sinergia_http_requisicoes_total{rota!="/saude"}[5m])) # req/s por serviço
histogram_quantile(0.95, sum by (le, componente) (rate(sinergia_http_duracao_segundos_bucket{rota!="/saude"}[5m])))  # P95
histogram_quantile(0.99, sum by (le, componente) (rate(sinergia_http_duracao_segundos_bucket{rota!="/saude"}[5m])))  # P99
sum(rate(sinergia_http_requisicoes_total{status=~"5.."}[5m])) / sum(rate(sinergia_http_requisicoes_total[5m]))     # taxa de 5xx
sum by (agente, resultado) (increase(sinergia_agente_tarefas_total[1h]))       # TAREFAS por agente e resultado
sum by (agente, motivo) (increase(sinergia_agente_falhas_comunicacao_total[1h]))  # falhas de comunicação
histogram_quantile(0.95, sum by (le, agente) (rate(sinergia_agente_tarefa_duracao_segundos_bucket[5m])))  # latência por agente
histogram_quantile(0.95, sum by (le, operacao) (rate(sinergia_operacao_duracao_segundos_bucket[15m])))     # OCR, RAG...
sinergia_dependencia_disponivel{dependencia="banco"}                           # banco visto pelo A0
```

**Diagnosticar serviço indisponível:** target *DOWN* → leia *Last Error*:
`no such host` = contêiner parado ou fora da `sinergia2-rede` (`make status`); `connection refused` = instrumentação
desligada (`OBS_METRICAS=0`) ou serviço subindo (`docker exec <ctn> env | grep OBS_`); `context deadline exceeded` =
serviço travado (veja `docker logs`). `up=1` com `sinergia_dependencia_disponivel=0` = A0 no ar mas sem banco.

---

## 7. Guia do Grafana

**Acessar:** http://localhost:3001 → usuário `admin`, senha `GRAFANA_ADMIN_SENHA` (`grep GRAFANA observabilidade/.env`).
Para trocar a senha depois da primeira subida: *Administration → Users → admin* (a variável só vale no primeiro uso)
ou `docker exec sinergia2-obs-grafana-1 grafana cli admin reset-admin-password '<nova>'`.

**Dashboards** (pasta *SinergIA 2*; a página inicial abre a Visão geral; o menu "Dashboards SinergIA 2" alterna):

1. **SinergIA 2 — Visão geral** — status do A0/A1/A2/A3, do banco e da própria observabilidade; disponibilidade no
   período; tabela de alvos; requisições no período; taxa de 5xx; falhas de comunicação; em processamento;
   requisições/s; códigos HTTP; latência média, P95 e P99; taxa de erros por serviço; P95 das operações relevantes.
2. **SinergIA 2 — Desempenho dos agentes** — variável **Agente** (A1/A2/A3, múltipla): agentes no ar; TAREFAS no
   período e em andamento; **taxa de sucesso** e **de erros** por agente; comparação de latência média; TAREFAS/min;
   resultado das TAREFAS; latência P50/P95; falhas de comunicação por motivo; tabela por ação; e a visão *de dentro*
   de cada agente (POST /tarefas recebidos, P95 no agente, operações internas como OCR e RAG).
3. **SinergIA 2 — Infraestrutura (contêineres)** — variável **Contêiner**: CPU (% de 1 núcleo), memória (working set),
   rede recebida/enviada, uso da máquina e contêineres vistos.

**Interpretar:** *No ar/Fora do ar* = última coleta; *Disponibilidade* = fração das coletas OK no intervalo (inclui
o tempo antes de ligar a instrumentação). Os painéis HTTP excluem `/saude` (healthchecks a cada 5–10 s). *Sucesso* =
`ok` + `aguardando` (aceito para resposta assíncrona); *erro_agente* = o agente respondeu `status: ERRO`; *falha* =
sem RESULTADO válido (ver motivo). Latência do A0→agente é o tempo da chamada HTTP; a do agente é o tempo do
`POST /tarefas` dentro dele — a diferença é rede/serialização.

**Selecionar um agente:** no topo do dashboard 2, campo *Agente* (desmarque *All*). **Histórico:** seletor de tempo
(canto superior direito: *Last 6 hours*, *Last 7 days*... ou intervalo absoluto) — retenção de 15 dias/2 GB.
Use *Explore* para consultas livres (PromQL do §6).

Os dashboards são **provisionados como somente leitura**; para mudar, edite `observabilidade/grafana/gerar_dashboards.py`
e rode `make obs-dashboards` (o Grafana relê em até 60 s). Para rascunhos, *Save as* cria uma cópia editável.

---

## 8. Configurações e arquivos

### 8.1 Arquivos criados

| Arquivo | Finalidade |
|---|---|
| `tools-agent-ops.md` | Este guia. |
| `pacotes/sinergia_observabilidade/__init__.py` | API da camada: `configurar`, `instrumentar_app`, `operacao`, `rastreado`, `cabecalhos_rastreamento`, `com_contexto`, `registrar_tarefa_agente`, `registrar_verificacao`, middleware de rastreamento. |
| `pacotes/sinergia_observabilidade/privacidade.py` | Máscara por lista de permissões, limpeza de mensagens de erro, pseudônimo da conversa. |
| `pacotes/sinergia_observabilidade/rastreamento.py` | Cliente Langfuse (TracerProvider próprio, amostragem `ParentBased`), hook do LangChain, injeção/extração W3C. |
| `pacotes/sinergia_observabilidade/metricas.py` | Métricas Prometheus, servidor interno :9464, middleware ASGI, verificação de dependências. |
| `pacotes/sinergia_observabilidade/adaptadores.py` | Spans técnicos no A1 (OCR, extração, conversa, execução) e no A2 (execução, RAG, embedding) sem editar o código deles. |
| `pacotes/sinergia_observabilidade/servir.py` | Lançador dos agentes: instrumenta e chama o comando original. |
| `agentes_sim/agente_sim/modelos/A2-sinergia/Dockerfile.integracao` (+ `.dockerignore`) | Imagem do A2 na integração (contexto na raiz, mesmas camadas do Dockerfile próprio + camada de observabilidade). |
| `observabilidade/docker-compose.yml` | Pilha Langfuse + Prometheus + Grafana + cAdvisor (projeto `sinergia2-obs`). |
| `observabilidade/configurar.sh` | Gera `.env` e `.env.instrumentacao` com segredos aleatórios (não sobrescreve). |
| `observabilidade/verificar.sh` | Verificação só-leitura (saúde, alvos, conectividade, exposição). |
| `observabilidade/.env.example`, `observabilidade/instrumentacao.env.example` | Modelos versionados (sem segredos). |
| `observabilidade/prometheus/prometheus.yml` | Alvos e intervalos de coleta, filtro das métricas do cAdvisor. |
| `observabilidade/grafana/provisioning/datasources/prometheus.yml` | Fonte de dados Prometheus (provisionada). |
| `observabilidade/grafana/provisioning/dashboards/sinergia.yml` | Provedor dos dashboards (pasta *SinergIA 2*). |
| `observabilidade/grafana/gerar_dashboards.py` | Gerador dos dashboards (fonte da verdade). |
| `observabilidade/grafana/dashboards/sinergia-{visao-geral,agentes,infraestrutura}.json` | Dashboards gerados. |
| `testes/unitarios/test_observabilidade.py` | 10 testes: máscara, mensagens de erro, pseudônimo, no-op desligado, métricas por rota-modelo, trace do LangGraph+LLM com `traceparent`, baggage, erro limpo. |
| `testes/observabilidade/test_fumaca.py` | Fumaça ponta a ponta (funcional sempre; Prometheus e Langfuse quando ligados). |

Arquivos **locais, fora do Git** (gerados por `make obs-config`, permissão 600): `observabilidade/.env`,
`observabilidade/.env.instrumentacao`.

### 8.2 Arquivos modificados

| Arquivo | Mudança |
|---|---|
| `servicos/a0/principal.py` | `obs.configurar("a0")`, `obs.instrumentar_app(app, rastrear=("/agentes/resultados",))`, verificação do banco, `obs.encerrar()` no fim. |
| `servicos/a0/agentes/cliente.py` | `despachar` virou um envelope com span + métricas em volta da função original (renomeada `_despachar`, lógica intacta); `traceparent` acrescentado aos cabeçalhos do `POST /tarefas`. |
| `servicos/a0/grafo/conversa.py` | Span `A0 · conversa`/`A0 · retomada do grafo` em volta do `invoke` (sessão pseudonimizada, status final); nomes dos nós liberados na máscara. Grafo, estado, checkpoint e callbacks inalterados. |
| `servicos/a0/fundo.py` | Leva o contexto da trace para a thread de segundo plano (`obs.com_contexto`). |
| `servicos/a0/chat_rh/servico.py` | Decoradores de span em `responder` e `executar`. |
| `pyproject.toml`, `uv.lock` | `langfuse==5.3.0` e `prometheus-client==0.26.0` nos extras `app` e `agente`; pacote novo no wheel. Lock: só acréscimos + `opentelemetry-api` 1.45.2 → 1.46.1 (exigência do SDK). |
| `docker-compose.yml` | `env_file` opcional `observabilidade/.env.instrumentacao` (`required: false`). |
| `agentes_sim/docker-compose.yml` | Mesmo `env_file` opcional; build do A2 pelo `Dockerfile.integracao`; `OBS_SERVICO` nos A1/A2 simulados (perfis). |
| `agentes_sim/agente_sim/modelos/A1-sinergia/Dockerfile.integracao` (+ `.dockerignore`) | Camada de observabilidade no estágio `integracao` e `CMD` pelo lançador (mesmo uvicorn). |
| `docker/agente_sim.Dockerfile` | `CMD` pelo lançador (mesmo uvicorn). |
| `Makefile` | Alvos `obs-*`, `tudo-obs`, `teste-obs`; `down`/`reset` param a observabilidade (sem apagar os dados dela). |
| `CHANGELOG.md`, `docs/DECISOES.md`, `docs/COMO_RODAR.md`, `CLAUDE.md` | Registro desta etapa. |

### 8.3 Variáveis de ambiente novas

`observabilidade/.env.instrumentacao` (lido pelo A0 e pelos agentes):

| Variável | Padrão | Efeito |
|---|---|---|
| `OBS_METRICAS` | `0` sem o arquivo | `1` abre o servidor de métricas interno e o middleware HTTP. |
| `OBS_PORTA_METRICAS` | `9464` | Porta interna do `/metrics`. |
| `OBS_LANGFUSE` | `0` sem o arquivo | `1` liga as traces (precisa das chaves). |
| `LANGFUSE_BASE_URL` | `http://langfuse-web:3000` | Endereço do Langfuse na rede Docker. |
| `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` | geradas | Chaves do projeto `sinergia2`. |
| `LANGFUSE_TRACING_ENVIRONMENT` | `desenvolvimento` | Ambiente mostrado no Langfuse. |
| `LANGFUSE_SAMPLE_RATE` | `1.0` | Fração das traces enviadas (o agente segue a decisão do A0). |
| `OBS_LANGFUSE_TIMEOUT_S` | `3` | Tempo-limite de cada envio de lote ao Langfuse (em segundo plano). |
| `OBS_SAL_PSEUDONIMO` | aleatório | Sal do pseudônimo da sessão (trocar = sessões novas). |
| `OBS_SERVICO` | — | Nome do serviço nas métricas quando não vem do código (A1/A2 simulados). |

`observabilidade/.env` (só a pilha): `LANGFUSE_PG_SENHA`, `LANGFUSE_SALT`, `LANGFUSE_ENCRYPTION_KEY`,
`NEXTAUTH_SECRET`, `CLICKHOUSE_SENHA`, `MINIO_SENHA`, `REDIS_SENHA`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`,
`LANGFUSE_ADMIN_EMAIL`, `LANGFUSE_ADMIN_SENHA`, `GRAFANA_ADMIN_SENHA`, `LANGFUSE_PORTA`, `GRAFANA_PORTA`,
`PROMETHEUS_PORTA`, `PROMETHEUS_RETENCAO`. Versões das imagens fixadas na compose (`LANGFUSE_VERSAO` pode trocar a do
Langfuse; MinIO fixado por digest).

---

## 9. Segurança e manutenção

### 9.1 Proteção de informações sensíveis

- **Lista de permissões, não de bloqueio** (`privacidade.py`): em entradas, saídas e metadados de toda observação só
  passam valores técnicos de chaves conhecidas (`tipo_rota`, `acao`, `status`, `modo`, `estado`, nó do grafo, modelo,
  contagens de tokens/trechos...), e mesmo assim só se forem curtos e sem espaços (nunca 6+ dígitos seguidos). Todo o
  resto vira `[omitido: N car.]` (texto) ou `[omitido]` (números). Estrutura (nomes das chaves) continua visível.
- **Estado do LangGraph**: aparece mascarado (texto, nome, ids de usuário/colaborador/conversa, `thread_id` omitidos).
- **Prompts e respostas do LLM**: só o papel (`system`/`user`) e o tamanho; nunca o conteúdo.
- **Mensagens de erro**: na exportação (`mask_otel_spans`) tira trechos entre aspas, `input_value` do Pydantic,
  CPF, e-mail e números longos; limite de 200 caracteres. Exceções dos nossos spans não viram eventos com traceback.
- **Guardrails do A2**: exportado só `modo = guardrail` (não qual — crise, emergência — porque isso já seria dado de saúde).
- **Sessão**: pseudônimo `conversa-<sha256(sal+thread_id)[:16]>`; o `thread_id` contém o id do usuário e nunca sai.
- **Sem `user_id`** nas traces. **Baggage**: só `langfuse_trace_id` atravessa serviços (filtrado na ida e na volta).
- **Métricas**: nenhum label com pessoa, conversa, mensagem, caso ou trace (teste automático confere).
- **Testes**: a fumaça envia um CPF sintético (`529.982.247-25`) e uma pergunta, e confere que nenhum dos dois (nem o
  login usado) aparece no Langfuse.

### 9.2 Gerenciamento de credenciais

Segredos só em `observabilidade/.env` e `observabilidade/.env.instrumentacao` (gerados com `secrets` do Python,
permissão 600, ignorados pelo Git — `git check-ignore -v observabilidade/.env` confirma). A secret key do Langfuse
fica só nos contêineres do SinergIA (variável de ambiente). Nenhuma porta da pilha aceita conexão de fora do host.
Telemetria do próprio Langfuse (`TELEMETRY_ENABLED`) e do Grafana (relatórios, notícias, checagem de atualização)
desligadas. Rotação: §5 (chaves do Langfuse) e §7 (senha do Grafana); para ClickHouse/MinIO/Redis/Postgres do Langfuse,
troque no `.env` e recrie a pilha **com os volumes novos** (as senhas ficam gravadas na primeira subida).

### 9.3 Persistência e retenção

| Volume (projeto `sinergia2-obs`) | Conteúdo | Retenção |
|---|---|---|
| `langfuse_clickhouse`, `langfuse_minio`, `langfuse_postgres`, `langfuse_redis`, `langfuse_clickhouse_logs` | traces e configuração do Langfuse | sem expiração automática configurada; apague pelas configurações do projeto na interface ou recriando os volumes |
| `prometheus_dados` | séries temporais | 15 dias **ou** 2 GB (o que vier primeiro): `PROMETHEUS_RETENCAO` |
| `grafana_dados` | usuários, preferências | permanente |

Os volumes ficam fora do `make reset` do núcleo. Para apagar **só** os dados da observabilidade (irreversível):
`docker compose --env-file observabilidade/.env -f observabilidade/docker-compose.yml down -v`.

### 9.4 Manutenção

- **Atualizar versões**: mude as tags na compose (Langfuse: web e worker sempre na mesma versão, via `LANGFUSE_VERSAO`)
  e rode `make obs-up`. SDKs: mude `langfuse==`/`prometheus-client==` no `pyproject.toml` **e** nos Dockerfiles do A1/A2
  (`Dockerfile.integracao`), `uv lock`, `make up && make agentes`.
- **Backup** do Langfuse: `docker exec sinergia2-obs-langfuse-postgres-1 pg_dump -U langfuse langfuse > lf.sql` + cópia
  dos volumes do ClickHouse/MinIO com a pilha parada.
- **Dashboards**: edite o gerador, `make obs-dashboards`.
- **Recarregar o Prometheus** sem reiniciar: `curl -X POST http://127.0.0.1:9090/-/reload`.

### 9.5 Diagnóstico de falhas

| Sintoma | Verifique |
|---|---|
| **Conflito de porta** ao subir (`address already in use`) | `ss -ltnp \| grep -E ':(3000\|3001\|9090)'`; troque `LANGFUSE_PORTA`/`GRAFANA_PORTA`/`PROMETHEUS_PORTA` em `observabilidade/.env` (com Langfuse em outra porta, `NEXTAUTH_URL` acompanha). |
| **Sem traces** | 1) `docker exec sinergia2-a0-1 env \| grep -E 'OBS_LANGFUSE\|LANGFUSE_BASE_URL'` (precisa `OBS_LANGFUSE=1`; senão `make obs-ligar`); 2) `docker logs sinergia2-a0-1 \| grep sinergia.obs` deve ter "traces Langfuse ativas"; 3) `docker exec sinergia2-a0-1 curl -s http://langfuse-web:3000/api/public/health`; 4) chaves iguais às do projeto; 5) a ingestão é assíncrona (fila + ClickHouse): espere 10–60 s; 6) `docker logs sinergia2-obs-langfuse-worker-1`. |
| Span do agente como trace separada | Agente com imagem antiga (sem o baggage `langfuse_trace_id`): `make agentes`. |
| **Sem métricas** | `make obs-verificar`; alvo *DOWN* → §6; `OBS_METRICAS=1` no contêiner; painel vazio pode ser só ausência de eventos (ex.: falhas = 0). |
| Langfuse *unhealthy* | `docker logs sinergia2-obs-langfuse-web-1` (migrações na 1ª subida levam ~1 min); dependências saudáveis em `make obs-status`. |
| **Consumo excessivo** | `docker stats`; limites já definidos (ClickHouse 3 GB, web/worker 1,5 GB, Prometheus 1 GB, Grafana/Redis/MinIO/Postgres 512 MB, cAdvisor 256 MB e 0,5 CPU). Para aliviar: `LANGFUSE_SAMPLE_RATE=0.2`, `PROMETHEUS_RETENCAO=7d`, parar o cAdvisor (`docker compose ... stop cadvisor`) ou a pilha inteira (`make obs-down`). Medido em repouso: ≈2,3 GB de RAM para a pilha toda. |

### 9.6 Desativar ou reverter com segurança

1. **Desligar a instrumentação, manter a pilha**: `make obs-desligar` (A0 e agentes recriados com `OBS_*=0`; nenhum
   span, nenhuma porta 9464).
2. **Parar a pilha**: `make obs-down` (dados preservados). O SinergIA continua igual com a instrumentação ligada ou não
   (o envio falha em silêncio, em segundo plano).
3. **Remover a instrumentação do ambiente**: apague `observabilidade/.env.instrumentacao` e rode `make up && make agentes`.
4. **Reverter o código** (último recurso): `git revert` do commit desta etapa e `make up && make agentes`. As imagens
   antigas do A1/A2 continuam reproduzíveis porque as camadas originais não mudaram.

---

## 10. Resultados e próximas etapas

### 10.1 Referência antes das mudanças (mesmo ambiente)

| Suíte | Antes | Depois (observabilidade ligada) |
|---|---|---|
| `make lint` | 52 erros (todos no código importado do A1/A2) | 52 (iguais); código novo/alterado: 0 |
| `teste-unit` | 74 ok | 84 ok (74 + 10 novos) |
| `teste-banco` | 64 ok, 1 falha, 1 pulado | idem (mesma falha: `test_toda_tabela_tem_comentario`) |
| `teste-dados` | 45 ok, 7 falhas | idem (mesmas 7, ligadas à data de referência dos dados) |
| `teste-agentes` | 14 ok, 3 falhas | idem (mesmas 3, modelos JSON do A2 antigo) |
| `teste-integracao` / `teste-e2e` | 1 ok, 44 pulados / 10 pulados | idem — esperam os A1/A2 **simulados** em 8101/8102 no host; hoje rodam os reais na rede interna (pré-existente) |
| `teste-obs` (novo) | — | 13 ok |

### 10.2 Validações executadas

| Validação | Resultado |
|---|---|
| Serviços sobem (núcleo, A1, A2, A3) com e sem observabilidade | ok, todos *healthy* |
| A0 → A1 (`a1.conversar`), A0 → A2 (`a2.responder`), A0 → A3 (`a3.consultar_dados`) | `RESPONDIDA` nos três cenários (ligada, desligada, pilha fora do ar) |
| Fluxos conversacionais (cumprimento com LLM, pergunta → A2, atestado → A1, chat do RH → A3) | ok |
| Chamadas ao LLM | Groq real no A0: *generation* com `openai/gpt-oss-20b`, tokens entrada/saída/raciocínio, latência; erro de conexão registrado como ERROR e o A0 seguiu pelas regras |
| RAG | span *RETRIEVER* (consultas, trechos, bases, pontuação) + *EMBEDDING* (MiniLM, 384 dim) |
| Banco | `sinergia_dependencia_disponivel{dependencia="banco"}=1` |
| Frontend | inalterado (nenhum template/estático tocado); login e chat pelo HTTP nos testes |
| Langfuse disponível, projeto/chaves criados sozinhos | ok |
| Trace completa e correlação entre contêineres | ok: `A0 → A2 · a2.responder` é pai de `A2 · POST /tarefas` na mesma trace; spans dos agentes **não** viram raízes |
| Prometheus coleta os 7 alvos | ok (`up=1`) |
| Grafana: 3 dashboards provisionados, 38 consultas executam sem erro | ok; renderização conferida com capturas de tela do Chrome sem janela |
| cAdvisor | CPU, memória e rede por contêiner |
| Sistema com observabilidade desligada | ok (porta 9464 fechada, `OBS_*=0`, fluxo funcional igual) |
| Pilha inteira parada com instrumentação ligada | ok: tarefas respondidas (A2 em 107 ms), 0 linhas de erro nos logs |
| Subir só a observabilidade com o núcleo parado, depois o núcleo | ok (rede criada com os rótulos do Compose, núcleo aceitou sem aviso) |
| Ausência de dados sensíveis | ok (CPF sintético, texto da pergunta e login ausentes do Langfuse; labels proibidos ausentes do Prometheus) |
| Versões dos pacotes pré-existentes no A1/A2 | 0 alterações (só acréscimos) |

### 10.3 Limitações e pendências

- **Custo estimado** do LLM: o Langfuse não tem preço cadastrado para os modelos da Groq; cadastre (§5).
- **A1 em modo `mock`** e **A2 sem chave Groq** neste ambiente: as *generations* deles só aparecerão com LLM real
  (o hook já cobre `ChatGroq` em ambos; testado no A0 e por teste unitário com modelo falso).
- **Resultados assíncronos do A3 simulado** (`POST /agentes/resultados`) chegam sem `traceparent` (o A3 não foi
  alterado, como pedido): viram uma trace própria `A0 · POST /agentes/resultados`, com a retomada do grafo dentro.
- **Tamanho dos textos omitidos** (`[omitido: N car.]`) é exportado — útil para diagnóstico; se for indesejado, troque
  `_texto_omitido` em `privacidade.py`.
- **Testes de integração/e2e** antigos continuam pulados (pré-existente, ver §10.1); a fumaça nova cobre o percurso.
- **Retenção do Langfuse** OSS não expira sozinha; acompanhe o volume do ClickHouse.
- Teste de "subir do zero" com `make reset` **não** foi executado (apagaria os dados); foi feito `make down` +
  `make obs-up` + `make up`.

### 10.4 Próximas etapas de AgentOps (não implementadas agora)

1. **Avaliação de qualidade**: scores no Langfuse (LLM-as-judge, DeepEval/Ragas sobre o RAG do A2 com datasets
   sintéticos); a tabela `orquestracao.avaliacao_judge` já existe.
2. **Alertas**: Alertmanager ou alertas do Grafana (agente fora do ar, P95 alto, falhas de comunicação, LLM em erro).
3. **Indicadores de negócio no Grafana**: visão agregada só-leitura no PostgreSQL (grupo mínimo de 5, sem dados
   pessoais) + papel `leitura_obs`.
4. **Gateway de LLM** (LiteLLM) com custo, cota e fallback por modelo; prompts versionados no Langfuse.
5. **Proteção de PII dedicada** (Presidio/Guardrails) antes do LLM e da telemetria, além da lista de permissões atual.
6. **Logs estruturados** correlacionados com o `trace_id` (Loki ou exportação OTLP de logs).
7. **Propagação no caminho assíncrono** (agentes devolvendo o `traceparent` em `POST /agentes/resultados`).

## 11. Monitoramento operacional e indicadores de negócio

A pilha ativa usa os complementos operacional e PostgreSQL, com os dashboards anteriores e os três dashboards desta etapa. O complemento `observabilidade/docker-compose.monitoramento.yml` carrega os arquivos operacionais. O complemento `observabilidade/docker-compose.grafana-postgresql.yml` acrescenta a fonte PostgreSQL e o dashboard de negócio.

### 11.1 Arquitetura, portas e acesso

```mermaid
flowchart LR
    A0["A0 · FastAPI / LangGraph"] -->|"TAREFA HTTP"| A1["A1 · integração"]
    A0 -->|"TAREFA HTTP"| A2["A2 · integração"]
    A0 -->|"TAREFA HTTP"| A3["A3 · simulado"]
    A3 -->|"RESULTADO assíncrono"| A0
    A0 --> DB["PostgreSQL Sinergia"]
    P["Prometheus"] -->|"9464 /metrics"| A0
    P -->|"9464 /metrics"| A1
    P -->|"9464 /metrics"| A2
    P -->|"9464 /metrics"| A3
    P -->|"9115 /probe"| B["Blackbox Exporter"]
    B -->|"HTTP /saude"| A0 & A1 & A2 & A3
    P -->|"8080"| C["cAdvisor"]
    P -->|"9100"| N["Node Exporter"]
    G["Grafana"] -->|"9090 / PromQL"| P
    G -->|"5432 / SQL agregado"| DB
```

| Serviço | Porta interna | Acesso publicado existente |
|---|---:|---|
| A0 | 8000 | `http://127.0.0.1:8000` e `http://<IP-LAN>:8000` |
| A1 integração | 8101 | Rede Docker. Console separado em `http://127.0.0.1:8101` |
| A2 | 8102 | Rede Docker |
| A3 simulado | 8103 | `http://127.0.0.1:8103` e `http://<IP-LAN>:8103` |
| PostgreSQL Sinergia | 5432 | `127.0.0.1:5432` |
| Grafana | 3000 | `http://127.0.0.1:3001` |
| Prometheus | 9090 | `http://127.0.0.1:9090` |
| Métricas dos agentes | 9464 | Rede Docker |
| cAdvisor / Blackbox / Node Exporter | 8080 / 9115 / 9100 | Rede Docker |

Os endereços publicados dependem do ambiente Compose local. O complemento reaproveita as redes `sinergia2-obs` e `sinergia2-rede` e os volumes existentes do Prometheus e Grafana. A inclusão do Grafana em `sinergia2-rede` permite alcançar `db:5432`; é uma mudança de rede sujeita à aprovação. Blackbox e Node Exporter são dependências propostas em imagens com versão fixa. O teste de laboratório usou as imagens locais do Prometheus e PostgreSQL.

### 11.2 Dashboards, consultas e métricas

- **SINERGIA — MONITORAMENTO OPERACIONAL** (`/d/sinergia-operacional` no Grafana) usa a fonte existente `prometheus-sinergia`. Atualização de 30 s e filtros de agente, serviço, contêiner e período.
- **SINERGIA — INDICADORES DE NEGÓCIO** (`/d/sinergia-negocio`) usa `postgres-sinergia`. Atualização de cinco minutos. Granularidade diária, semanal, mensal ou anual. Área, setor e cargo filtram a distribuição cadastral; agente e categoria filtram tarefas.
- O inventário de PromQL e SQL por painel está nos campos `targets[].expr` e `targets[].rawSql` dos JSON em `observabilidade/grafana/candidatos/`. Alterações devem ser feitas em `observabilidade/grafana/gerar_monitoramento.py`, seguido de `python3 observabilidade/grafana/gerar_monitoramento.py`. O catálogo das views, com tabelas, campos e junções, está em `observabilidade/postgresql/indicadores.sql`.

Coleta em 15 s para HTTP e saúde, 30 s para cAdvisor, com retenção configurada de 15 dias e limite de TSDB de 2 GB. Consulte `observabilidade/prometheus/candidato/prometheus.yml` para o inventário de targets e a lista exata de famílias aceitas do cAdvisor. Os exporters também expõem métricas próprias do processo e da coleta.

| Sinais utilizados | Interpretação |
|---|---|
| `up`, `probe_success`, `sinergia_dependencia_disponivel` | Scrape, resposta HTTP de saúde e dependência verificada pelo A0 |
| `sinergia_http_requisicoes_total`, `sinergia_http_duracao_segundos_{bucket,sum,count}`, `sinergia_http_em_andamento` | Contagem e códigos HTTP; requisições/s; média e P50/P95/P99 em segundos; requisições simultâneas. A rota de saúde fica fora das taxas de tráfego |
| `sinergia_agente_falhas_comunicacao_total` | Falhas finais de despacho. A categoria `timeout` aparece após implantar a instrumentação complementar do A0 |
| `container_cpu_usage_seconds_total`, `container_memory_working_set_bytes`, `container_spec_memory_limit_bytes` | 100% de CPU equivale a um núcleo. Memória em bytes ou percentual de limite reportado |
| `container_network_{receive,transmit}_bytes_total`, `container_fs_{reads,writes}_total`, `container_last_seen`, `container_start_time_seconds` | Bytes/s, operações/s, presença recente e tempo desde o início do contêiner |
| `node_cpu_seconds_total`, `node_memory_Mem{Available,Total}_bytes`, `node_filesystem_{avail,free,size}_bytes`, `node_load1` | CPU do host como fração de todos os núcleos; RAM e disco em bytes; carga média de um minuto |
| `ALERTS` | Alertas pendentes e ativos avaliados pelo Prometheus |

A saúde HTTP mede a resposta de `/saude`. Timeouts não medem chamadas ao LLM. O tráfego do host depende da série raiz do cAdvisor. A presença de I/O depende do runtime, kernel e cgroups. Uso de memória como percentual depende de um limite válido. Reinicializações históricas exigem uma fonte persistente de eventos do Docker.

| Indicador | Origem e campos | Unidade e visualização |
|---|---|---|
| Quadro cadastrado, ativos e desligados | `cadastro.colaborador.situacao` | Pessoas, cards |
| Admissões e quadro histórico estimado | `data_admissao`, `data_desligamento` | Pessoas/mês, linhas. Admissão é a data disponível |
| Distribuição cadastral | `colaborador.id_setor/id_cargo`, `setor.id_area`, nomes de área, setor e cargo | Pessoas, tabela |
| Usuários, mensagens e novos usuários | `orquestracao.mensagem.autor/criada_em/id_conversa`, `conversa.id_usuario` | Pessoas e mensagens por período, linhas |
| Adesão, média e frequência | Atividade acima e `cadastro.usuario.id_colaborador` | Percentual, mensagens por usuário e usuários por faixa, tabela e barras |
| Padrões de uso | Hora e dia local de `mensagem.criada_em`, `conversa.tipo` | Mensagens por faixa, tabela |
| Volume, participação e situação das tarefas | `tarefa_agente.enviada_em/destino/acao/status/id_caso`, `caso.id_colaborador` | Tarefas/mês e percentual das tarefas publicáveis, linhas e tabelas |
| Casos A0 por canal e estado | `caso.aberto_em/origem/estado/id_colaborador` | Casos/mês, tabela |
| Anexos e atestados | `arquivo.enviado_em/enviado_por`, `usuario.id_colaborador`, `atestado.criado_em/tipo/situacao_validacao/id_colaborador` | Registros/mês, tabela |
| Férias, benefícios e bem-estar | `ferias.inicio/situacao`, `colaborador_beneficio.aderido_em`, `lembrete.criado_em`, `recomendacao_beneficio.competencia/resposta`, vínculo ao colaborador em cada origem | Registros/mês, tabela |

As séries usam calendário de São Paulo. O filtro temporal seleciona inícios dos intervalos agregados e as tabelas acumuladas cobrem o histórico. As views suprimem grupos com menos de cinco pessoas, usuários ou colaboradores conforme a fonte. As tarefas exibidas precisam estar vinculadas a casos para validar a quantidade de colaboradores distintos. A0 aparece como casos em separado, pois o registro de envio de tarefas tem A1–A3 como destinos. Indicadores ausentes incluem pedidos de férias, OCR uniforme, categorias de dúvidas administrativas, histórico de cadastro do colaborador e RAG no PostgreSQL principal. Esses indicadores dependem de registro persistente com granularidade e definição apropriadas.

### 11.3 Alertas e calibração

| Alerta | Limite inicial | Sustentação |
|---|---|---|
| Saúde HTTP ou coleta da sonda indisponível | Última sonda ou scrape com valor zero | 2 min |
| CPU do servidor | Acima de 85% | 15 min |
| Memória do servidor | Disponível abaixo de 10% | 15 min |
| Disco raiz | Disponível abaixo de 15% | 15 min |
| Respostas 5xx | Acima de 5%, com 30 ou mais requisições em 5 min | 10 min |
| P95 HTTP | Acima de 10 s, com 30 ou mais respostas medidas em 5 min | 10 min |

Ajuste `expr` e `for` em `observabilidade/prometheus/candidato/regras.yml` após estabelecer a linha de base por agente. O dashboard apresenta o estado das regras. Encaminhamento para canais externos requer uma configuração própria.

### 11.4 Ativação aprovada e reversão

1. Confirme que o PostgreSQL principal aceita TLS em `db:5432` e que o papel exclusivo tem somente as permissões esperadas. O modelo da fonte de dados usa `sslmode: require`. Aplique `observabilidade/postgresql/indicadores.sql` e, com o login dedicado criado sem associação a outros papéis e sem privilégios administrativos, aplique `observabilidade/postgresql/acesso.sql`. Use credencial forte fornecida ao processo por mecanismo local de segredos. Evite expandir o segredo em comandos de inspeção e logs.
2. Valide o complemento operacional com `config --quiet` e aplique apenas os serviços listados abaixo após aprovação. Para ativar o dashboard de negócio em seguida, defina `GRAFANA_SINERGIA_PG_SENHA` no ambiente seguro que invoca Compose e acrescente o complemento PostgreSQL. A classificação de timeout entra em operação no próximo rebuild aprovado do A0.
3. Verifique `/targets` e `/rules` no Prometheus e as duas fontes no Grafana. Compare as contagens dos dashboards com SQL direto usando a mesma janela, granularidade e supressão. Verifique filtros, atualização automática e saúde do A0–A3. Compare CPU, RSS, amostras TSDB e tempo das consultas SQL com a referência anterior.

```bash
monitoramento() {
  docker compose --project-name sinergia2-obs --env-file observabilidade/.env \
    -f observabilidade/docker-compose.yml \
    -f observabilidade/docker-compose.monitoramento.yml "$@"
}
monitoramento config --quiet
monitoramento up -d --no-deps blackbox node-exporter cadvisor prometheus grafana
monitoramento ps
monitoramento logs --tail=50 prometheus grafana cadvisor node-exporter blackbox
monitoramento stop node-exporter blackbox
monitoramento restart prometheus
# Após validar o TLS, criar o papel e aplicar as views com autorização
monitoramento -f observabilidade/docker-compose.grafana-postgresql.yml config --quiet
monitoramento -f observabilidade/docker-compose.grafana-postgresql.yml up -d --no-deps grafana
```

Para voltar à configuração anterior, pare os dois exporters adicionais e execute o Compose base da observabilidade com `up -d --no-deps cadvisor prometheus grafana`. Isso restaura os mounts, a configuração e as redes do Compose base, usando os volumes existentes. Se a fonte de dados permanecer cadastrada no Grafana, retire-a pelo UID `postgres-sinergia` após aprovação. Revogue os grants e desabilite o login exclusivo antes de remover as views em ordem de dependência, em uma transação separada.

### 11.5 Arquivos e validação da preparação

- `observabilidade/docker-compose.monitoramento.yml`, `observabilidade/docker-compose.grafana-postgresql.yml`, `observabilidade/blackbox/blackbox.yml` e `observabilidade/prometheus/candidato/` contêm os serviços, a coleta e as regras candidatas.
- `observabilidade/grafana/gerar_monitoramento.py` e `observabilidade/grafana/candidatos/` contêm a geração e os JSON dos dashboards.
- `observabilidade/postgresql/` contém as views, grants e o modelo da fonte.
- `servicos/a0/agentes/cliente.py` classifica falhas finais de timeout para a métrica já existente.
- Antes das edições, os arquivos existentes foram copiados para `/tmp/sinergia-monitoramento.GC69Oa`, com acesso restrito. Os arquivos Compose e Prometheus base foram restaurados dessa cópia ao isolar a proposta.
- O Compose combinado passou em `config --quiet`. O promtool validou os targets e sete regras. Em PostgreSQL 16 descartável, as migrações e views foram aplicadas, e as consultas de painéis e filtros passaram em `EXPLAIN` com a conta dedicada. A conta apresentou transação somente leitura, limite de cinco segundos e ausência de privilégios de leitura individual, DDL no schema e inserção nas views.
- Validação pendente do negócio: TLS, comparação com contagens do banco ativo, privacidade e uso pela interface. O acompanhamento do consumo sob carga permanece pendente.

Na medição de referência, o Prometheus usava aproximadamente 96 MiB de memória residente, o cAdvisor entregava 202 amostras após relabeling e havia 18 séries de presença com label de serviço Compose. O cAdvisor retornou séries de rede da raiz. A sessão somente leitura confirmou `ssl=off` no PostgreSQL atual. O TLS foi habilitado depois, conforme a ativação registrada na seção 11.8.

As 35 consultas PromQL do novo dashboard também foram aceitas pela API local do Prometheus, com período e filtros substituídos por valores de teste. Os dois testes unitários selecionados para métricas de tarefas e desativação da instrumentação passaram. A execução integral do arquivo de testes de observabilidade ficou sem conclusão durante esta etapa.


### 11.6 Reinício e verificação do monitoramento

O ciclo de parada e subida incluiu Grafana, Prometheus, cAdvisor, Blackbox e Node Exporter. A primeira inicialização do Grafana encontrou um conflito de montagem dentro do diretório de dashboards somente leitura. O provisionamento passou a usar diretórios próprios por dashboard e o Grafana subiu com o mesmo volume de dados.

A verificação concluiu com 12 de 12 targets ativos, as quatro sondas de saúde retornando 1, sete regras carregadas, métricas de carga e disco do host e 107 séries de cada operação de leitura e escrita do cAdvisor. O Grafana retornou saúde normal, confirmou a fonte Prometheus e publicou o dashboard operacional com atualização configurada em 30 s. A0 respondeu HTTP 200 e os agentes, o banco e o Langfuse continuaram em execução. A ativação de negócio ocorreu depois, conforme a seção 11.8.

O [manual de uso](manual-de-uso/README.md) reúne acesso, interpretação dos painéis e procedimentos de operação.

### 11.7 Dashboard de usuários e frequência de uso

O complemento PostgreSQL provisiona também **SINERGIA — USUÁRIOS E FREQUÊNCIA DE USO**, UID `sinergia-usuarios`, com atualização de cinco minutos. O JSON fica em `observabilidade/grafana/candidatos/negocio/sinergia-usuarios.json`.

| Indicador | View e origem | Visualização |
|---|---|---|
| Total de contas e estado cadastral | `contas_usuario`, com `cadastro.usuario.ativo` | Cards acumulados |
| Contas por perfil atual | `contas_por_perfil`, com `cadastro.usuario.perfil` | Tabela acumulada |
| Novos cadastros | `cadastros_usuario_mensais`, com `cadastro.usuario.criado_em` | Série mensal |
| Logins bem-sucedidos e contas que efetuaram login | `logins_mensais`, com `orquestracao.log_acesso.evento/ocorrido_em/id_usuario` | Série mensal |
| Usuários e mensagens de chat | `atividade_periodica`, a partir das conversas e mensagens de autoria humana | Série diária, semanal ou mensal |
| Frequência de uso do chat | `frequencia_uso`, com faixas de mensagens por conta | Barras acumuladas |

As consultas completas estão em `targets[].rawSql` no JSON. Os grants abrangem as novas views finais e mantêm a conta do Grafana sem leitura de registros de usuário e de auditoria. Na distribuição por perfil, se apenas um grupo pequeno fosse suprimido, o menor grupo publicável também é ocultado para que a diferença em relação ao total não revele o valor. Consulte o [manual](manual-de-uso/README.md#usuários-e-frequência-de-uso) para interpretar os painéis.


### 11.8 Ativação do PostgreSQL e dos dashboards de negócio

O PostgreSQL ativo passou a aceitar TLS após recarga da configuração. O banco Sinergia conservou o volume, a publicação local e as conexões existentes. O Grafana foi recriado com acesso à rede Docker `sinergia2-rede`. O papel `grafana_sinergia` tem `CONNECT` explícito no banco `sinergia`, leitura nas views listadas em `observabilidade/postgresql/acesso.sql`, transações somente leitura por padrão e limite de cinco segundos por consulta. A sessão do Grafana foi confirmada com TLS ativo. A fonte usa `sslmode=require`, que exige cifragem e não valida a identidade do servidor.

Para reiniciar o Grafana mantendo os três dashboards, use o comando completo do [manual](manual-de-uso/README.md#operação-dos-serviços), com os dois complementos Compose e o arquivo privado `observabilidade/.env.grafana-postgresql`. O certificado e a chave do PostgreSQL ficam no subdiretório privado `sinergia-tls` do volume existente. O certificado local foi emitido para `db` com validade de 365 dias. Renove antes do vencimento. A configuração ativa é persistida em `postgresql.auto.conf`. A cópia anterior e os backups dos arquivos do repositório estão em `/tmp/sinergia-tls.rU7JJ4`, com acesso restrito.

A API do Grafana confirmou as duas fontes e os três dashboards. Foram executadas 13 consultas do dashboard de negócio e 6 do dashboard de usuários usando filtros resolvidos e a janela de um ano. As 418 contas exibidas pelo Grafana coincidiram com o `count(*)` direto na tabela de usuários. O papel do Grafana permaneceu sem permissão de leitura direta nessa tabela. Os 12 targets estavam ativos e as quatro sondas de A0–A3 retornaram sucesso.

## 12. Langfuse — revisão da observabilidade dos agentes

A revisão está ativa em A0–A3. A instalação Langfuse 4.94.0, o projeto existente e o SDK Python 5.3.0 continuam em uso. Os cinco dashboards foram publicados no projeto.

```mermaid
flowchart LR
  A0["A0 · LangGraph e PostgreSQL"] -->|"TAREFA HTTP / W3C"| A1["A1 · recepção e OCR"]
  A0 -->|"TAREFA HTTP / W3C"| A2["A2 · RAG e geração"]
  A0 -->|"TAREFA HTTP / W3C"| A3["A3 · simulador"]
  A3 -->|"RESULTADO assíncrono / W3C"| A0
  A0 & A1 & A2 -->|"Callback ChatGroq uma vez por chamada"| G["Groq"]
  A0 & A1 & A2 & A3 -->|"OTLP HTTP assíncrono"| W["Langfuse web :3000"]
  W --> WK["Worker, ClickHouse, PostgreSQL interno, Redis e MinIO"]
```

O Langfuse permanece em `http://127.0.0.1:3000`. Internamente os agentes alcançam `langfuse-web:3000` em `sinergia2-rede`. Os serviços auxiliares permanecem na rede `sinergia2-obs` e usam os volumes existentes. A retenção automática não está configurada. Verifique o crescimento de ClickHouse e armazenamento de objetos e a política aplicável à edição antes de promover a coleta.

### Instrumentação e privacidade

- **A0** reutiliza o callback LangChain no grafo e as observações de entrada e despacho existentes. Cada tentativa HTTP possui uma observação com destino, número da tentativa e código de resposta, quando disponível. `bd.linhas` e `bd.executar` acrescentam duração e estado apenas dentro de uma trace existente. A instrução SQL, os parâmetros e as linhas ficam no aplicativo.
- **A1** reutiliza a instrumentação de OCR, extração e execução. Gerações dependem do backend real e da existência de uma chamada ao modelo. O estado de implantação identifica o serviço integrado. O modo `mock` é uma condição do backend, distinta do estado de implantação.
- **A2** reutiliza o recuperador e acrescenta contagem de documentos distintos e trechos selecionados, score e sinal de resultado vazio. A montagem de trechos recebe duração própria. O score híbrido reflete a ordenação entre sinais léxicos e vetoriais, com seleção por diversidade quando aplicável. A observação exporta contagens e scores arredondados, sem exportar títulos, texto, documentos ou identificadores de documentos.
- **A3** é marcado como simulado e não produz consumo de LLM. O contexto W3C das últimas 256 tarefas manuais fica na memória do processo, separado por mensagem. O resultado enviado enquanto o contexto estiver disponível continua a trace. Uma tarefa anterior ao reinício ou que saiu do cache inicia uma nova trace de retorno.
- As observações recebem metadados fixos de sistema, agente e implantação. O ambiente vem de `LANGFUSE_TRACING_ENVIRONMENT`. A sessão é HMAC com chave de `OBS_SAL_PSEUDONIMO`, e fica ausente quando a chave não está configurada. A mudança do algoritmo cria uma nova série de pseudônimos para traces futuras. O mascaramento omite chaves livres, conteúdo de prompts e respostas e texto livre das mensagens de erro. Somente o identificador válido de trace passa pelo baggage.
- `OBS_LANGFUSE`, `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_SAMPLE_RATE`, `LANGFUSE_TRACING_ENVIRONMENT`, `OBS_LANGFUSE_TIMEOUT_S` e `OBS_SAL_PSEUDONIMO` controlam o cliente. Preserve o arquivo de instrumentação privado. O envio usa o exportador em segundo plano e um prazo configurável. O conjunto atual de dependências foi reaproveitado.

### Modelos e custos

Os identificadores de referência do A0 são `openai/gpt-oss-20b` e `openai/gpt-oss-120b`. Confirme o identificador observado e a tarifa do plano antes de cadastrar. Na revisão de 9 de dezembro de 2026, as páginas individuais da Groq listavam respectivamente US$ 0,075 e US$ 0,15 por milhão de tokens de entrada, e US$ 0,30 e US$ 0,60 por milhão de tokens de saída. Havia preços específicos para entrada em cache. Cadastre-o apenas se o SDK demonstrar uso de cache como classe separada e sem duplicá-lo no total de entrada. Use a data de vigência que o provedor ou o contrato indicar. Essas tarifas são referências comerciais, não valores faturados. O cadastro ativo ainda não foi alterado. [Modelo 20B](https://console.groq.com/docs/model/openai/gpt-oss-20b) · [Modelo 120B](https://console.groq.com/docs/model/openai/gpt-oss-120b) · [Configuração de custos no Langfuse](https://langfuse.com/docs/observability/features/token-and-cost-tracking)

### Dashboards, arquivos e reversão

Os cinco dashboards nativos são gerados por `python3 observabilidade/langfuse/gerar_dashboards.py` em `observabilidade/langfuse/dashboards/`. Visão geral usa observações raiz como aproximação do número de traces. Monitoramento por agente usa a execução principal para seu denominador e filtra gerações pelo metadado de agente. Tokens e custos contam gerações. Desempenho e erros agrupa por operação e modelo. RAG do A2 tem contadores e latências; a distribuição de scores e as contagens detalhadas ficam na observação individual. A média de custo por trace exige relacionar gerações e traces e não está no pacote. Os passos para importação, filtros e diagnóstico estão no [manual do Langfuse](manual-de-uso/langfuse.md).

Arquivos alterados incluem `pacotes/sinergia_observabilidade/{__init__,adaptadores,privacidade,rastreamento,servir}.py`, `agentes_sim/agente_sim/servidor.py`, `servicos/a0/bd.py`, `servicos/a0/agentes/cliente.py`, `testes/unitarios/test_observabilidade.py`, o manual e este guia. Backup local em `/tmp/sinergia-langfuse.8FVtGK`.

Para reverter uma implantação aprovada, volte às imagens anteriores e reaplique a configuração de instrumentação anterior. Também é possível desligar somente as traces com `OBS_LANGFUSE=0` e recriar os serviços afetados em janela autorizada. Preserve o projeto e os volumes. A remoção de dashboards do projeto, se necessária, deve ser feita pelos nomes importados, preservando os dashboards anteriores.

### Validação desta revisão

- Os 13 testes unitários de observabilidade passaram. Eles cobrem privacidade, uma geração por chamada com tokens sintéticos conhecidos, hierarquia do LangGraph, continuação da trace, limpeza de contexto, erro e falha ao iniciar uma observação.
- A API v2 do Langfuse aceitou as 60 consultas dos cinco dashboards, com janela de um dia. Esse teste valida medidas, dimensões e filtros da API. A publicação foi feita pela API após essa etapa. A atualização com um novo atendimento ainda precisa ser observada no teste funcional.
- A suíte conjunta anterior encontrou três falhas no simulador A2 por ausência dos fixtures esperados, incluindo `modelos/A2/padroes.json`. O caminho A3 manual da suíte passou. O A2 em execução é o serviço de integração, distinto desse simulador.
- A comparação com tokens e cobrança da Groq, a confirmação do custo no Langfuse, o teste de indisponibilidade integral do exportador e a execução distribuída em contêineres com o código novo permanecem pendentes. Os testes unitários usaram exportação em memória e nenhum registro de laboratório foi gravado no projeto ativo.


### Ativação para teste

Os quatro contêineres foram recriados um por vez a partir de imagens derivadas das versões em execução. O build copiou a camada de observabilidade e somente os módulos de integração modificados de A0 e A3. Configuração de ambiente, dependências, portas e volumes foram preservados. Os contêineres do Langfuse, Prometheus, Grafana e PostgreSQL continuaram em execução. As imagens anteriores têm a tag `antes-langfuse-g40euR`; as revisadas têm `langfuse-g40euR`.

A publicação foi feita com `observabilidade/langfuse/publicar_dashboards.py` pela API local documentada na instalação 4.94.0. A API confirmou os cinco dashboards e os 60 widgets. As definições de preços ainda não foram alteradas. O [teste rápido no manual](manual-de-uso/langfuse.md#teste-rápido) indica como abrir uma trace de um atendimento no portal.

Para reverter, em operação aprovada, retagueie cada imagem anterior para a tag ativa e recrie somente os serviços afetados, com os mesmos arquivos Compose de núcleo e agentes. As imagens são `sinergia2-app`, `sinergia2-a1`, `sinergia2-a2` e `sinergia2-agente-sim`. Preserve os volumes e as observações já coletadas.

Após a recriação, os healthchecks Docker de A0–A3 passaram. O Prometheus confirmou 12 de 12 targets ativos e quatro sondas HTTP bem-sucedidas. Os quatro processos alcançaram o Langfuse pela rede interna e carregaram a revisão com `OBS_LANGFUSE=1`. Uma segunda execução do publicador confirmou os mesmos dashboards sem criar duplicatas.
