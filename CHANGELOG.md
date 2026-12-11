# Changelog

## v4.2.3 — Resiliência LAN, fallback LLM em cascata, composto A1+A2, kit de sala e revisão documental (2026-12-11)
- **Concorrência A0/A2:** middleware `Sessao.dispatch` com `run_in_threadpool` e *throttle* de `ultimo_acesso > 60s`, ampliação do pool `PostgresSaver` (`min_size=2, max_size=20`), polling HTMX adaptativo (`4s` ocioso / `2s` pendente), travas finas no A2 liberando chamadas HTTP à Groq em paralelo (sem `self.ultimo_diagnostico` compartilhado) e `RAG_REESCRITA=0` como padrão recomendado.
- **Fallback LLM em cascata:** cadeia `openai/gpt-oss-120b ↔ openai/gpt-oss-20b → qwen/qwen3.8-27b` com `max_retries=0`, cooldown de `45s` em HTTP `429`, orçamento de tempo por degrau, sanitização de `<think>...</think>`, tarifas em `servicos/a0/llm.py` e registro do modelo real e motivo do fallback em `orquestracao.chamada_llm`, `a2_interacao` e Langfuse.
- **Roteamento composto A1 + A2:** suporte a intenção composta no A0 sem sobreposição de respostas nem replay pós-`interrupt()`, mantendo precedência absoluta de `SENSIVEL`/injeção, filtro normativo anti-falso-positivo e isolamento LGPD entre ramos.
- **Publicação segura na LAN:** `docker-compose.lan.yml` e `agentes_sim/docker-compose.lan.yml` usando `!override` para restringir portas auxiliares em `127.0.0.1` (expondo apenas `8000` do A0), repasse explícito de `GROQ_API_KEY` aos agentes, `build:` adicionado ao serviço `a0` em `docker-compose.yml` e `scripts/trocar_senhas_privilegiadas.py`.
- **Kit do experimento presencial e extrator A1:** guias em `docs/experimento_turma/` (`GUIA_SERVIDOR_COLEGA.md`, `OPERACAO_SALA.md`, `ROTEIRO_TURMA.md`, `SLIDES_TURMA.md`/`.pdf`, `MATRICULAS_TURMA.json`, `CHECKLIST_LAN.md`), rota `/amostras-teste` gerando PDF/PNG sintéticos personalizados por colaborador autenticado, `scripts/gerar_fichas_turma.py`, `scripts/gerar_slides_turma.py`, `scripts/resumo_experimento_turma.py` (com parser do Google Forms oficial e exportação JSONL para RAGAS offline) e suporte a rótulo `Paciente (...):` + datas ISO no extrator determinístico do A1 (`extrator_llm.py`).
- **Revisão documental v4.2.3:** unificação editorial da árvore LaTeX em `docs/documentacao_v4.1/` (PDF em `docs/entrega/SinergIA_v4.2.3.pdf`, fora do Git), correções na Tabela 21 (`11_validacao.tex`) e em `referencias.bib`.

## v4.2.2 — Conciliação das sondagens primárias (N=44 e RH n=3) (2026-12-10)
- **Sondagem de colaboradores (`N = 44`, coleta até 09/11/2026):** atualização integral em `01_informacoes.tex`, `02_contexto.tex`, `03_modelagem.tex`, `09_materiais_metodos.tex`, `11_validacao.tex`, `13_riscos_limitacoes.tex`, `14_proximos_passos.tex`, `15_repositorio.tex`, `docs/MATRIZ_REQUISITOS_ENTREGAVEIS.md`, `docs/DECISOES.md` e `docs/analises/RELATORIO_ANALISE_BRANCHES.md` a partir do PDF original completo do Google Forms (`52,3%` sem clareza plena de canais, `40,9%` com dificuldades de orientação / `62,1%` entre quem já precisou se afastar, `52,3%` pouco ou nada confortáveis, `97,7%` considerando importante/muito importante identificar padrões coletivos preservando privacidade, `81,8%` Sim / `4,5%` Talvez / `13,6%` Não para canal digital integrado — `86,4%` de abertura potencial — e remoção da nota metodológica equivocada sobre inversão).
- **Sondagem de RH (`n = 3`, coleta de 01/12/2026):** correção dos percentuais reais de Q5 (`1/3` entre **15 e 30 horas/semana** na conferência manual de atestados, corrigindo a citação anterior `5–15 h/semana`; `2/3` menos de 5 horas) e inclusão dos achados verificados de Q3 (`2/3` automação parcial), Q7 (`2/3` controle manual/planilhas para exames, vacinas e treinamentos) e Q9 (`2/3` de 10 a 30 dúvidas repetitivas/dia), além de remoção de afirmação não suportada em `02_contexto.tex`.
- **PDF final:** recompilação via XeLaTeX/Biber para `docs/entrega/SinergIA_v4.2.2.pdf` (fora do Git).

## v4.2.1 — Alinhamento documental final e limpeza do LaTeX (2026-12-10)
- **Transparência sobre avaliação com usuários:** registro explícito em `docs/MATRIZ_REQUISITOS_ENTREGAVEIS.md`, `docs/DECISOES.md` e LaTeX (`01_`, `10_`, `11_validacao.tex`, `13_`, `14_`) de que testes moderados pós-MVP com usuários reais (SUS/NASA-TLX/satisfação) não foram executados nesta entrega e seguem como limitação conhecida e próximo passo, preservando em evidência o levantamento pré-MVP ($N=42$/$n=3$), todas as suítes automatizadas v4.2 (`92` unitários, `16` agentes, `88` A1, `120` A2 c/ *hold-out* 28 + contrafactuais PT-BR + concorrência por `id_mensagem`, `71` banco, `52` dados, `44` integração, `8` E2E, `3` observabilidade) e a validação controlada com Groq real.
- **Limpeza do LaTeX e links:** remoção do protocolo pendente/quadros tracejados `[INSERIR PRINT DE TELA]` em `11_validacao.tex` e `16_anexo_usabilidade.tex` (convertido em guia operacional das 5 jornadas sem placeholders), correção de avisos `hyperref` e atualização dos links do repositório para `main`.

## v4.2 — Consolidação, observabilidade e correções de integração (2026-12-10)
- **Integração e CI:** merge da `origin/feat/auditoria-p0-p1-groq-v41` sobre `main` mantendo todo o código endurecido P0/P1/LGPD, migração `0010` (`chamada_llm`) e CI `.github/workflows/ci.yml` junto com a camada opcional `pacotes/sinergia_observabilidade` (Langfuse 4.94, Prometheus 3.16, Grafana 13.0, cAdvisor 0.61); 13 arquivos formatados com `ruff format`.
- **Banco e observabilidade SQL:** migração idempotente `0011_comentario_resultado_a1.sql` (`COMMENT ON TABLE afastamento.resultado_a1`), correção da coluna restrita testada em `testes/banco/test_permissoes.py:87` (`arquivo_uri` → `profissional_texto`) e atualização da view `grafana_indicadores.tarefas` em `observabilidade/postgresql/indicadores.sql` com `'a2.orientar_epi'` e `'a2.acompanhar_afastamento'`.
- **A2 (API, warm-up, concorrência e homologação):** exposição de `a2.acompanhar_afastamento` (F7 restrita a `marco="retorno"`) em `A2/api_a0.py` e `/cartao` + teste de contrato; pré-carregamento do modelo `paraphrase-multilingual-MiniLM-L12-v2` no `lifespan` de startup antes do atendimento HTTP (sem segurar `self.trava` em I/O e `ARG A2_PRECARREGAR_EMBEDDINGS=1` em `Dockerfile`/`Dockerfile.integracao`), além de trava por `id_mensagem` + `trava_exec` em `Estado.responder`; adição de `scripts/homologar_bases_a2.py` para homologar bases sem desligar `RAG_EXIGIR_APROVACAO=1` (em produção exige revisor humano identificado).
- **Testes e documentação canônica:** fixtures `a2.orientar_epi.json` / `a2.acompanhar_afastamento.json` e ajuste de `testes/agentes/test_agente_sim.py`; promoção da v4.1+v4.2 para `docs/documentacao_v4.1/`, arquivamento da v3.5 em `docs/historico/documentacao_v3.5/`, matriz `docs/MATRIZ_REQUISITOS_ENTREGAVEIS.md` e registro das decisões/limitações conhecidas em `docs/DECISOES.md`.

## Fase 10 — Revalidação P0/P1, Groq real e CI/CD (2026-12-09)
- **Segurança A1/A0:** autenticação Bearer obrigatória em `POST /executar` e remoção dos cabeçalhos `X-Sinergia-Cid-*` (`api.py`); contenção estrita de storage via `ContextVar` em `ocr.py`/`api_a0.py` (bloqueando `cwd` e `tempdir` global em produção); mascaramento ampliado de PII/CID em `pacotes/sinergia_comum/protecao.py` e `A1/prompts.py`; pós-filtro LGPD em `decidir_excecao` e *grounding* de CRM, CID e ano em `A1/extrator_llm.py`.
- **Telemetria, Regras e Banco:** migração `0010_metricas_llm_e_a2.sql` (idempotente) criando `orquestracao.chamada_llm` (`somente_insercao`) e alinhando `apoio.solicitacao_epi.origem_id_mensagem`; tarifas/custo US$/R$ em `servicos/a0/llm.py` e totais em `/admin/saude` e `/admin/integracoes`; ajuste de turno noturno sexta→sábado e remoção de colisão `"13º"`.
- **A2, Contratos e Benchmarks:** `A2/repositorio.py` alinhado ao DDL (`situacao_validacao`, `motivo`, `CANCELADA`), `DATABASE_URL` (`@db:5432`) e `RAG_EXIGIR_APROVACAO=1` no Compose, `a2.orientar_epi` (F6) e `a2.acompanhar_afastamento` (F7 restrita a `retorno`) no catálogo `sinergia/1`, `holdout_rag_28.json`, testes contrafactuais PT-BR e relatórios de benchmark Groq/MiniLM.
- **CI/CD e Qualidade:** `.github/workflows/ci.yml` com `ruff check .`, `ruff format --check .` e suítes offline A0/A1/A2.

## AgentOps, etapa 1 — Observabilidade e monitoramento (2026-12-07)
- Pacote `pacotes/sinergia_observabilidade` (opcional, no-op quando desligado): métricas Prometheus em porta interna
  9464, traces no Langfuse 5.3 (OpenTelemetry, W3C `traceparent`), máscara de privacidade por lista de permissões.
- A0: span por execução do grafo (nós e decisões das arestas pelo callback do LangChain), por chamada a agente e no chat
  do RH; métricas por agente/ação/resultado e falhas de comunicação. Sem mudança de lógica, prompts, contratos ou portas.
- A1, A2 e A3 instrumentados sem editar o código deles (lançador `servir` + adaptadores: OCR, extração, RAG, embeddings).
  A2 ganhou `Dockerfile.integracao` (contexto na raiz); versões dos pacotes existentes do A1/A2 inalteradas.
- Pilha separada `observabilidade/` (projeto `sinergia2-obs`): Langfuse 4.94 self-hosted, Prometheus 3.16, Grafana 13.0
  com 3 dashboards provisionados, cAdvisor 0.61. Portas só em 127.0.0.1 (3000, 3001, 9090).
- Alvos `make obs-*`, `tudo-obs`, `teste-obs`; testes unitários (10) e fumaça ponta a ponta. Guia: `tools-agent-ops.md`.

## Fase 9 — Acabamento (2026-11-24)
- Revisão visual das telas no celular (390 px) e no desktop (1440 px) com capturas do Chrome sem janela; correções
  (item ativo do menu, nomes dos tipos de atestado, total de alertas, rótulo do modo).
- `docs/COMO_RODAR.md`, `docs/ROTEIRO_DE_TESTE.md` (14 roteiros), `docs/ARQUITETURA.md` (inclui agente em outro computador), `docs/FRONTEND.md`, README.
- Restaurar demonstração pela tela do admin conferido (backup + recriação, agentes continuam aprovados).
- Do zero (`make reset && make up && make agentes`): `make teste` verde — 263 testes.

## Fase 8 — LLM (2026-11-24)
- Cliente único `a0/llm.py` (langchain-groq, saída estruturada `json_schema` validada por Pydantic, até 2 repetições em 429/5xx pelo SDK,
  modo falso sem chave), usado na classificação de assuntos, no chat do RH e na decisão das exceções (com regra de reserva).
- Testar conexão lista os modelos em `{url_base}/models` e confere os configurados; chamadas registradas (modelo, tokens, latência, falso).
- Testes unitários com a Groq simulada.

## Fase 7 — Agendador e chat do RH (2026-11-24)
- Jobs com Executar agora testados (os que chamam agentes aparecem no tráfego; a rotina do A3 gera avisos, alertas e trata `prazo_legal` e `alerta.sem_resposta`).
- Chat de dados do RH: intenções por palavra-chave (LLM se ambíguo), tabelas do A3, normas do A2, ações com confirmação, rastro em cada resposta.
- Resultado assíncrono no chat do RH (modo manual) publicado na conversa.

## Fase 6 — Painéis (2026-11-24)
- RH: início com os números do dia, casos (linha do tempo, baixa do original, retomar acompanhamento), alertas, médicos e clínicas
  (incluir, editar, desativar, importar CSV), modelos de mensagem (editor com pré-visualização), colaboradores (busca e ficha).
- Admin: usuários (proteções: não se desativar, nunca sem admin), assuntos (ordem, Testar roteamento, aviso de palavra repetida),
  integrações (Groq com chave mascarada e Testar; SMTP), parâmetros, agendamentos (Executar agora), histórico, restaurar demonstração.
- Dashboards Chart.js com recorte por perfil (gestor só os seus setores) e grupo mínimo; migração 0007 (`vw_alertas_resumo`).
- Testes: cada perfil em cada página (403 no resto), roteiros 12–14.

## Fase 5 — Conversa e casos (2026-11-24)
- Roteamento por assuntos (botão/anexo → palavra-chave → LLM → menu); mensagem sensível, falar com o RH, fora do escopo.
- Grafo LangGraph da conversa com checkpoint no PostgreSQL e `interrupt`/`resume` para respostas assíncronas.
- Chat (balões, anexo, chips, "aguardando o agente", conferir/corrigir campos, rastro), formulário em 3 passos, Meus atestados.
- Fila de validação do RH (validar, validar e adicionar à lista, pedir correção, rejeitar) e caixa de mensagens do RH.
- Entregas no painel e por e-mail (Mailpit) com link "marcar como lida"; Mensagens; Meus dados com confirmação de e-mail por código.
- `make teste-unit` (67) e `make teste-e2e` (roteiros 1–9).

## Fase 4 — Núcleo do A0 (2026-11-24)
- Login (Argon2id, bloqueio após 5 falhas, mesma mensagem para tudo), sessão no servidor, CSRF, aviso de privacidade, troca de senha.
- Layout base com a identidade SinergIA (barra lateral, menu por perfil, modo escuro, toasts), CSP sem `unsafe-inline` em scripts.
- Cadastro dos agentes com código, aprovação, desativação, edição da conexão (http/https, certificado, tempos), Testar conexão, TAREFA de teste.
- Cliente REST síncrono/assíncrono com repetição em erro de rede; `POST /agentes/resultados` idempotente; expiração; link de arquivo (15 min).
- Tráfego entre agentes (atualiza a cada 2 s, filtros, JSON lado a lado) e Saúde do sistema.
- Máquina de estados e tabela de eventos como dados; processador de resultados; fila de entrega (painel/e-mail); agendador; cliente LLM com modo falso.
- `make teste-integracao` (21 testes).

## Fase 3 — Contratos e agentes simulados (2026-11-24)
- `sinergia_contratos`: envelope `sinergia/1` (Tarefa, Resultado, Saída, Evento...), catálogo de ações e eventos, JSON Schema (`make contratos`).
- `agente_sim`: `/tarefas` (síncrono e assíncrono), `/saude`, `/cartao`, cadastro e sinal de vida, console HTMX, 37 modelos de resposta.
- Imagem `sinergia2-agente-sim` e `agentes_sim/docker-compose.yml` (A1 :8101, A2 :8102, A3 :8103).
- Uma TAREFA de exemplo por ação em `testes/tarefas_exemplo/`; `make teste-agentes` (17 testes).

## Fase 2 — Dados fictícios (2026-11-24)
- Gerador `servicos/dados_ficticios` (SEED=42, datas relativas): empresa, 400 colaboradores, ponto, férias, atestados,
  SST, EPIs, benefícios, bem-estar, alertas, histórico do A0 (30 casos, tráfego, conversas, caixa do RH, entregas).
- Configuração inicial: assuntos (4 fixos + 6 editáveis), agentes, código de registro dev, integrações, modelos, jobs, parâmetros.
- Padrões plantados A3.1–A3.7 documentados em `docs/BANCO.md`.
- `python -m db_init.restaurar` (backup + recriação). `make teste-dados` (52 testes).

## Fase 1 — Banco (2026-11-24)
- Migrações 0001–0006: schemas, tabelas de todos os donos, triggers de só inserção, visões de `relatorio` com grupo mínimo.
- Papéis `a0_orquestrador`, `a1_recepcao`, `a2_bem_estar`, `a3_apoio`, `rh_consulta`, `carga_dados`, `manutencao` e `db/permissoes.sql`.
- `db-init` aplicando papéis, migrações (com hash), permissões e data de referência.
- `make teste-banco`: matriz de acesso, triggers, GRANT por coluna, grupo mínimo, controle de migrações.
- `docs/BANCO.md` com diagrama e matriz de acesso.

## Fase 0 — Preparação (2026-11-24)
- Repositório, `CLAUDE.md`, estrutura de pastas, `.env.example`, `Makefile`.
- Compose do núcleo (`db`, `db-init` provisório, `a0`, `mailpit`, `adminer`) na rede `sinergia2-rede`.
- Imagem `sinergia2-app` com Tailwind 4 compilado no build (CLI standalone, sem Node).
- Página de boas-vindas do A0 com o logotipo SinergIA e as cores da marca; `GET /saude`.
- Bibliotecas de frontend e fontes dentro do projeto; versões verificadas e fixadas; modelos da Groq atualizados.
