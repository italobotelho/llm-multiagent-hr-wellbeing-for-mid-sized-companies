# Decisões tomadas durante a construção

Formato: contexto → decisão → alternativa considerada.

## Fase 0

**D-0.1 Um projeto uv com extras em vez de workspace com vários membros.**
Contexto: a especificação pede `uv` (workspace) e lista vários pacotes. → Decisão: um único `pyproject.toml` na raiz,
com os pacotes `sinergia_comum`, `sinergia_contratos`, `a0`, `db_init`, `dados_ficticios` e `agente_sim` empacotados
juntos (hatchling) e dois extras (`app`, `agente`) para que a imagem do agente simulado fique leve. Um lock só.
→ Alternativa: workspace com 6 membros e 6 `pyproject.toml` (mais peças, mesmo resultado).

**D-0.2 Modelos padrão da Groq.** Em 24/11/2026 a Groq já desligou `llama-3.1-8b-instant` e `llama-3.3-70b-versatile`
(16/08/2026). → Padrões: rápido `openai/gpt-oss-20b`, principal `openai/gpt-oss-120b`. Ambos configuráveis no painel.

**D-0.3 Versões fixadas.** Python 3.12, FastAPI 0.165, SQLAlchemy 2.1, psycopg 3.3, LangGraph 1.2, langgraph-checkpoint-postgres 3.2,
langchain-groq 1.2, APScheduler 3.11 (a 4.x não é estável), Tailwind 4.3.5 (CLI standalone), HTMX 2.0.11, Alpine 3.17.5,
Chart.js 4.6.2, fontes Inter e Poppins (fontsource 5.3). Tudo no `uv.lock` e em `servicos/a0/static/`.

**D-0.4 Pastas de teste extras.** Além de `unitarios/`, `integracao/`, `e2e/`, existem `testes/banco`, `testes/dados` e
`testes/agentes`, um por alvo do Makefile. → Alternativa: marcadores do pytest numa pasta só (menos claro).

**D-0.5 SinergIA antigo parado.** As portas do sinergia2 (5432, 8000, 8025, 1025, 8080, 8101–8103) estavam ocupadas
pelo sistema anterior; por decisão do usuário, os contêineres antigos foram parados (sem apagar volumes).

**D-0.6 Tailwind v4.** Configuração do tema em CSS (`@theme`) em `servicos/a0/static/css/entrada.css`; classes próprias
reutilizáveis (`btn`) declaradas com `@utility`, as demais em `@layer components`.

## Fase 1

**D-1.1 Permissões fora das migrações.** `db/permissoes.sql` é reaplicado a cada db-init (revoga e concede), em vez
de GRANTs espalhados em migrações. → Mantém a matriz num lugar só e cobre tabelas novas. Alternativa: GRANT em cada migração.

**D-1.2 Grupo mínimo com GROUPING SETS.** As visões entregam os níveis empresa/área/setor já agregados, para que
somar grupos protegidos nunca seja necessário. Contagens protegidas saem como NULL + coluna `_exib` com "menos de 5".

**D-1.3 `online` do agente em visão.** Coluna gerada não pode usar `now()`; `configuracao.vw_agente` calcula.

**D-1.4 Scripts SQL pelo cursor do psycopg.** O migrador executa cada arquivo pelo cursor cru (sem parâmetros) para
que `%` dentro do SQL não seja interpretado como marcador.

## Fase 2

**D-2.1 Gerador em memória + COPY.** O gerador monta todas as linhas com ids explícitos e grava com COPY numa
transação só; depois acerta as sequências. Assim os ids dos padrões plantados são estáveis (atestados 1–14 etc.).

**D-2.2 Um hash de senha para todos.** Os 418 usuários de demonstração recebem o mesmo hash Argon2id de `1234`
(calcular 418 hashes levaria ~20 s). Só desenvolvimento.

**D-2.3 Restauração preserva `configuracao`.** "Restaurar dados de demonstração" limpa cadastro, afastamento,
bem_estar, apoio, orquestracao e langgraph, mas mantém assuntos, agentes aprovados, integrações e jobs: os agentes
continuam aprovados e o que o admin configurou não se perde. As sessões caem (todos entram de novo).

**D-2.4 Anexos do histórico em SVG.** Os casos do histórico vindos do chat têm um "atestado" fictício em SVG
(marcado como DOCUMENTO FICTÍCIO), gravado no volume `arquivos` em `seed/`. Sem biblioteca de imagem.

**D-2.5 Subtipo "relato de avaria" como assunto próprio.** "EPI — relato de avaria" é um assunto editável com intenção
`F5:avaria` (o A0 envia `intencao=F5` e `subtipo=avaria` ao A2), em ordem antes do assunto EPI.

**D-2.6 Indicadores por setor calculados no gerador** (mesma regra da visão de absenteísmo), porque `carga_dados`
não lê o schema `relatorio`.

## Fase 3

**D-3.1 Variantes "virtuais" nos simulados.** `conforme_decisao` e `conforme_intencao` fazem o modo automático seguir
a própria TAREFA (decisão do RH; relato de avaria), para os roteiros funcionarem sem trocar variante à mão.

**D-3.2 Recadastro exige nova aprovação.** Se o A0 não reconhece o token (banco recriado, volume do agente apagado),
o agente se cadastra de novo e volta para "Aguardando aprovação". Mais seguro que reaproveitar a aprovação.

**D-3.3 Mesmo CSS para A0 e consoles.** A imagem do agente compila o mesmo `entrada.css` com os templates dos dois e
copia js/fontes/imagens do A0. Fora do contêiner, o agente usa `servicos/a0/static` direto.

**D-3.4 `X-Sinergia-Teste: 1`** marca a chamada do botão "Testar" do painel (aceita sem token só antes da aprovação).

## Fase 4

**D-4.1 Sem Alpine.js.** A CSP do A0 usa `script-src 'self'` (sem `unsafe-eval`), e o Alpine precisa avaliar
expressões. Os poucos comportamentos de interface (menu no celular, toasts, passos do formulário, tema) ficam em
`static/js/sinergia.js`. HTMX configurado com `allowEval: false`. Estilos inline permitidos (`style-src 'unsafe-inline'`).

**D-4.2 A0 síncrono.** Rotas, banco (SQLAlchemy), chamadas aos agentes (httpx) e o grafo rodam em código síncrono
no threadpool do FastAPI: menos peças que asyncio de ponta a ponta. As reações da tabela de eventos e os e-mails vão
para um ThreadPoolExecutor (`a0/fundo.py`), para a pessoa não esperar o A3.

**D-4.3 TAREFA de teste do painel** usa `thread_id = "teste:<login>"` e nunca é aplicada a casos (só aparece no tráfego).

**D-4.4 Resultado assíncrono atrasado** (depois de EXPIRADA) é aceito e aplicado, com a nota "resposta chegou depois do prazo".

## Fase 5

**D-5.1 Assunto escolhido no menu vale para a próxima mensagem.** Clicar num chip do A2 faz o A0 perguntar "qual é a
sua dúvida?" e guardar o assunto no estado do grafo; a mensagem sensível continua tendo prioridade.

**D-5.2 Saídas do agente na conversa.** No chat, as saídas `mensagem` para a própria pessoa aparecem como balão do
agente; as que sugerem e-mail também viram entrega (painel + e-mail). Fora do chat, tudo vira entrega.

**D-5.3 RESULTADO assíncrono depois que a conversa seguiu.** Se a pessoa mandou outra mensagem antes do agente
responder, o grafo já não está em `aguardar_resultado`; o A0 aplica o resultado do mesmo jeito e publica na conversa.

**D-5.4 Modo manual na resposta 202.** O agente simulado informa `"modo": "manual"` no corpo do 202, para o chat
mostrar a indicação na hora (sem esperar o próximo sinal de vida).

**D-5.5 Anexos.** JPG, PNG, WEBP e PDF até `tamanho_max_arquivo_mb`; SVG enviado por pessoas é recusado. Anexos são
servidos com CSP `sandbox`.

## Fase 6

**D-6.1 Alertas só em leitura no A0.** O A0 não grava em `apoio` (papel sem permissão); a tela de alertas do RH
mostra os alertas do A3 com filtros e destaca os "sem resposta". Tratar o alerta é trabalho do A3 real.

**D-6.2 Dashboards no nível certo.** O dashboard consulta as visões no nível do filtro (empresa, área ou setor) em vez
de somar setores; o gestor vê só os setores dele. Paleta dos gráficos validada para daltonismo (claro e escuro):
violeta da marca, laranja e aqua; toda figura tem "Ver tabela".

**D-6.3 Abrir a ficha do colaborador fica no log de acesso**, como abrir documento de saúde.

## Fase 8

**D-8.1 Validação com chave real pendente.** Este ambiente de construção não tem `GROQ_API_KEY`; o caminho real foi
conferido até a API (a Groq responde 401 com chave falsa, e o A0 mostra "assistente indisponível" + menu). Com uma
chave, o roteiro 5 deve mostrar `llm` no rastro; a lógica está coberta por testes com a Groq simulada.

**D-8.2 Repetição em 429/5xx pelo SDK.** `ChatGroq(max_retries=2)` usa o cliente oficial da Groq, que já respeita
`retry-after`. Erro que sobra vira `LLMIndisponivel` e o sistema segue pelas regras.

**D-8.3 Registro e persistência das chamadas LLM.** Além das últimas 50 chamadas em memória (`CHAMADAS`), a migração `0010_metricas_llm_e_a2.sql` persiste tokens, latência e custo estimado (US$/R$) na tabela imutável `orquestracao.chamada_llm`, exibidos nas telas Integrações e Saúde (com fallback em memória quando sem banco). As decisões nas exceções ficam também em `orquestracao.decisao` e a classificação no rastro da mensagem.

## Fase 9

**D-9.1 Teste de tela (Playwright) não incluído no `make teste`.** É opcional na especificação; a revisão visual foi feita
com capturas do Chrome sem janela durante a construção. `make teste-tela` só explica isso. Ponto de extensão: um
`testes/tela/` com Playwright (`channel="chrome"`) cobrindo login, chat e fila do RH.

## AgentOps, etapa 1 (observabilidade)

**D-O.1 Camada opcional e à prova de falhas.** Sem `observabilidade/.env.instrumentacao` (ou com `OBS_*=0`) nada muda;
com a pilha fora do ar, o envio de spans falha em segundo plano sem afetar a resposta. Detalhes em `tools-agent-ops.md`.

**D-O.2 TracerProvider próprio (não global).** O FastAPI 0.16x liga telemetria OpenTelemetry nativa quando há provider
global; isso criaria spans não exportados no meio da cadeia. O Langfuse recebe um provider só dele.

**D-O.3 Métricas na porta interna 9464.** `/metrics` na porta da aplicação ficaria publicado (A0 em 0.0.0.0:8000).

**D-O.4 Agentes instrumentados por fora.** Lançador `sinergia_observabilidade.servir` + adaptadores, sem editar o
código do A1-Sinergia, A2-Sinergia e do A3 simulado; nas imagens do A1/A2 o `pip freeze` vira restrição para nenhum
pacote existente mudar de versão.

**D-O.5 Privacidade por lista de permissões.** Só valores técnicos saem para o Langfuse; textos, nomes, ids e prompts
viram `[omitido]`; sessão = pseudônimo do `thread_id`; do baggage W3C só atravessa `langfuse_trace_id`.

**D-O.6 PostgreSQL do SinergIA na observabilidade.** O Prometheus coleta contagens em runtime na porta `:9464`; adicionalmente, [`observabilidade/postgresql/indicadores.sql`](../observabilidade/postgresql/indicadores.sql) expõe visões analíticas agregadas com grupo mínimo $k \ge 5$ (incluindo `a2.orientar_epi` e `a2.acompanhar_afastamento` em `grafana_indicadores.tarefas`).

## Integração v4.2 e Decisões de Negócio/Operação

**D-10.1 Exposição de `a2.acompanhar_afastamento` (F7) na API REST do A2 (Decisão 1).**
`A2/api_a0.py` (`ACOES_A0` e `/cartao`) passa a expor `a2.acompanhar_afastamento` (restrita a `marco="retorno"`), alinhada ao núcleo `AgenteA2` e ao catálogo `sinergia/1`. *Limitação conhecida:* o agendador/casos do `servicos/a0` ainda não dispara F6 nem F7 automaticamente; ficam disponíveis via chamada direta ou extensão do A0.

**D-10.2 Padrão seguro `RAG_EXIGIR_APROVACAO=1` com fluxo de homologação formal (Decisão 2).**
Mantido `RAG_EXIGIR_APROVACAO=1` no Compose padrão, evitando respostas sem base homologada. Como os PDFs originais trazem `"Aprovação": "PENDENTE"`, disponibilizou-se o script idempotente [`scripts/homologar_bases_a2.py`](../scripts/homologar_bases_a2.py) (`--confirmar`) para registro auditável da homologação das 4 bases em `indice.json` ou `pgvector` sem desligar a trava de segurança. **Em produção, essa aprovação exige obrigatoriamente revisão prévia de conteúdo por um revisor humano identificado** (RH/TST/jurídico, informado em `--responsavel`), não devendo ser executada de forma cega ou automática.

**D-10.3 Documentação canônica v4.1+v4.2 e arquivamento da v3.5 (Decisão 3).**
Os fontes LaTeX v4.1 (atualizados com Langfuse, Prometheus, Grafana, migração `0011`, warm-up do A2 e lacunas dos entregáveis) foram promovidos para `docs/documentacao_v4.1/`; os documentos v3.5 foram movidos para `docs/historico/documentacao_v3.5/` e os arquivos `.zip` preservados intactos.

**D-10.4 Regras trabalhistas e profissionais (Decisão 4).**
- **Profissional de saúde no atestado — decisão tomada (`exigir_profissional=False` mantido em `validador.py:888`):** mantido por padrão para evitar conflito entre o `id_profissional BIGINT NOT NULL` da especificação teórica v0.7 (`Sinergia_Arquitetura_e_Especificacao.pdf`) e o fluxo de revisão humana para campos com confiança `< 0,8` (`id_profissional` já anulável em `db/migracoes/0003_agentes.sql:14`). Confirmado em código (`A1/registro_a0.py:157-164, 203-204`) e por teste automatizado (`test_atestado_sem_profissional_vai_para_revisao_humana`) que atestados sem profissional recebem `PROFISSIONAL_FORA_DA_LISTA`, `situacao_validacao = "EM_VALIDACAO_RH"`, `estado_proposto = "EM_VALIDACAO_RH"` e `status = "PRECISA_HUMANO"`, nunca sendo aprovados automaticamente.
- **Jornada, turno noturno, feriados e escalas 6x1/12x36 — limitação conhecida e próximo passo (`servicos/a0/entrega/servico.py:87-94`):** mantido o controle atual baseado em `jornada_inicio..jornada_fim` em dias úteis (com cobertura da transição noturna sexta→sábado `weekday 1..5`). Ficam como próximo passo regras de feriados nacionais/municipais (aproveitando `cadastro.feriado` já existente no banco) e tratamento específico de escalas `6x1` e `12x36` conforme **CLT arts. 59-A, 67, 70 e 73**.

**D-10.5 Pré-carregamento do A2 no startup e serialização por `id_mensagem`.**
Para evitar *ReadTimeout* no primeiro `POST /tarefas` durante carga de `paraphrase-multilingual-MiniLM-L12-v2` (~470 MB), `A2/api_a0.py` inicializa o agente de forma síncrona no `lifespan` (`ciclo`) sob `self.trava_init` antes de o servidor HTTP abrir para requisições (ou seja, durante o warm-up inicial as conexões são recusadas até `carregar_agente()` concluir, momento em que `/saude` passa a responder `200`; `/saude` só retorna `503` se `pronto` ficar `False` já com o serviço no ar), e `Dockerfile`/`Dockerfile.integracao` incluem `ARG A2_PRECARREGAR_EMBEDDINGS=1` (~3,07 GB vs. ~2,14 GB sem pré-carregamento; configurável com `A2_PRECARREGAR_EMBEDDINGS=0` + volume `a2_embeddings`).

**D-10.6 Concorrência LAN, `RAG_REESCRITA=0`, fallback em cascata e roteamento composto (`v4.3` / experimento em sala).**
- **Concorrência segura A0/A2:** no A0, `Sessao.dispatch` move `sessao.carregar` para `run_in_threadpool` com atualização de `ultimo_acesso` throttled (`> 60s`), `PostgresSaver` opera com `ConnectionPool(min_size=2, max_size=20)` (mantendo `--workers 1` por causa do `APScheduler`), e o polling HTMX ocioso desacelera para `4s` (`2s` apenas quando há tarefa pendente). No A2, mantendo `_trava_mensagem` por `id_mensagem`, travas finas protegem apenas cache/idempotência/SQLite e recuperação local (`trava_exec` global removida; `self.ultimo_diagnostico` eliminado), permitindo paralelismo real na chamada HTTP externa à Groq.
- **`RAG_REESCRITA=0` como padrão:** no *hold-out* de 24 perguntas respondíveis, a reescrita multi-consulta (`RAG_REESCRITA=1`) não superou a consulta única em `Recall@3`/`nDCG@3` e consome ~1 chamada LLM adicional por pergunta, aumentando o risco de esgotar `8.000 TPM` em uso simultâneo com chave gratuita da Groq. Mantido `RAG_REESCRITA=0` por padrão (`config.py`, `docker-compose.yml` e `.env.example`).
- **Fallback em cascata com cooldown de 45 s (`A0`, `A1` e `A2`):** `ChatGroq` passa a `max_retries=0` por degrau com orçamentos de `8–15s` (teto total `<= 32s`, abaixo do `tempo_limite_s=60s` do A0), saltando em `< 50 ms` em HTTP `429`/`timeout`/`5xx` pela cascata `openai/gpt-oss-120b` $\leftrightarrow$ `openai/gpt-oss-20b` $\rightarrow$ `qwen/qwen3.8-27b` (validado em `GET /models` e `json_schema`, com remoção defensiva de `<think>...</think>`) antes de recair no fallback determinístico (`PRECISA_HUMANO` / `EM_VALIDACAO_RH` no A1; `_extrativo` no A2; menu no A0). O modelo realmente vencedor é tarifado em `orquestracao.chamada_llm`, `a2_interacao` e Langfuse.
- **Roteamento composto `A1 + A2` e isolamento LGPD:** `classificar.py` e `conversa.py` passam a detectar demandas compostas (`ATESTADO + F*` ou `RH + F*`), mantendo precedência absoluta para `SENSIVEL` e filtro anti-falso-positivo para menções normativas (`"quem está de atestado perde férias?"` $\rightarrow$ somente A2). O ramo A2 recebe apenas payload isolado sem `id_caso`, `arquivo_uri`, OCR ou CID; quando `A1` responde `202 AGUARDANDO`, o A2 síncrono é publicado antes de `interrupt()` para impedir repetição na retomada do callback.
- **Hardening de LAN:** `docker-compose.lan.yml` e `agentes_sim/docker-compose.lan.yml` usam `ports: !override` para prender `8025`, `1025`, `8080`, `8101–8103` em `127.0.0.1`, expondo apenas `8000` (A0) na rede do roteador dedicado.

## Escopo futuro e lacunas dos entregáveis (fora do MVP)

- **F1 (lembretes de pausa) e F2 (recomendação de benefícios / Rede Neural 1) — fora do escopo do MVP, próxima fase:** `a2.gerar_lembretes` e `a2.recomendar_beneficios` permanecem em `PENDENTES` no `A2-sinergia` (`agente.py:45-47`), sem exposição como capacidade ativa em `GET /cartao`, e com o catálogo `sinergia_contratos/catalogo.py` sinalizando que estão fora do escopo do MVP. O atendimento conversacional sobre NR-17/pausas e direitos/benefícios segue ativo via RAG (`a2.responder`).
- **Agente A3 real e Rede Neural 2 — próxima fase:** `agente-a3` segue determinístico/simulado; papéis `a3_apoio` já existem no banco.
- **Judge em runtime e avaliação pós-MVP com usuários reais — limitações conhecidas e próximos passos:** `orquestracao.avaliacao_judge` permanece reservada (avaliação offline do RAG ativa; worker runtime é próximo passo). **Testes moderados pós-MVP com usuários reais (SUS, NASA-TLX e taxa de satisfação) não serão executados nesta entrega**, permanecendo registrados como limitação conhecida e próximo passo; a evidência atual apoia-se no levantamento pré-MVP ($N=44$/$n=3$), nas suítes unitárias/agentes/A1/A2/banco/dados/integração/E2E/observabilidade, no *hold-out* 28 + contrafactuais PT-BR e na validação controlada com Groq real (ver `docs/MATRIZ_REQUISITOS_ENTREGAVEIS.md`).
- **Evolução do pipeline RAG (avaliação `workshop_RAG`):** migração unificada para `StorePGVector` (HNSW + vigência temporal), *reranking* pós-fusão RRF e automação de avaliação semântica RAGAS em execuções offline periódicas.
