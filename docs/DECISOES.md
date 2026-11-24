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
