# SinergIA 2 — convenções para o Claude Code

Sistema multiagente fictício de atestados e bem-estar (Metalúrgica Horizonte S.A.).
A especificação completa (v4.0) foi entregue pelo usuário no prompt (não está no repositório); o que foi decidido está em `docs/DECISOES.md` e a documentação em `docs/`. Decisões tomadas durante a construção: `docs/DECISOES.md`.

## Idioma
Português do Brasil em código de domínio (tabelas, colunas, funções de negócio), comentários, mensagens e docs.
Termos técnicos consagrados podem ficar em inglês.

## Estrutura
- `pacotes/sinergia_comum` — config, tempo (data de referência), conexão por papel, cifra, proteção de CPF/senha, logs
- `pacotes/sinergia_contratos` — envelope `sinergia/1` (Pydantic), catálogo de ações e eventos
- `servicos/db_init` — migrações (`db/migracoes/*.sql`), papéis, carga dos dados fictícios, restauração
- `servicos/dados_ficticios` — gerador do banco fictício (SEED=42)
- `servicos/a0` — orquestrador: FastAPI + Jinja2/HTMX/Tailwind + LangGraph + APScheduler
- `agentes_sim/agente_sim` — agente simulado (A1/A2/A3 pelo `AGENTE`), sem acesso ao banco
- `pacotes/sinergia_observabilidade` — métricas Prometheus (porta interna 9464), traces Langfuse/OTel, máscara de
  privacidade, lançador `servir` dos agentes (opcional; desligado = no-op). Pilha em `observabilidade/`; guia `tools-agent-ops.md`
- `testes/{unitarios,banco,dados,agentes,integracao,e2e}`

Um único projeto `uv` (pyproject na raiz) com extras: `app` (imagem sinergia2-app) e `agente` (imagem do simulado).

## Comandos
- `make up` / `make agentes` / `make down` / `make reset` / `make status`
- Observabilidade: `make obs-up` / `obs-down` / `obs-ligar` / `obs-desligar` / `obs-verificar` / `teste-obs`
- `make teste` (tudo), `make teste-unit`, `make teste-banco`, `make teste-dados`, `make teste-agentes`,
  `make teste-integracao`, `make teste-e2e`, `make lint`
- Testes rodam no host com `uv run` e alcançam os serviços por `localhost` (banco em 127.0.0.1:5432).
- Testes de banco/dados precisam do núcleo no ar; integração e e2e precisam também dos agentes aprovados.
- `make css` compila o Tailwind localmente (o build da imagem já compila).

## Padrões
- Cada módulo começa com docstring: o que faz, quem chama, que tabelas lê e grava.
- Regras de negócio como **dados** (tabelas de transição, evento → ações), não `if` espalhado.
- Regras primeiro; LLM só quando é preciso critério (cliente único `servicos/a0/llm.py`, modo falso sem chave).
- Cada serviço conecta ao banco **só** com o seu papel (`sinergia_comum.bd.criar_engine(papel)`).
- SQL via SQLAlchemy core (`text()`), sem ORM.
- Migrações: arquivo novo `db/migracoes/NNNN_nome.sql`; nunca alterar um já aplicado (o hash é conferido).
- Frontend: Jinja2 + HTMX 2 + Tailwind v4 (classes de componente em `static/css/entrada.css`), Alpine só para detalhes.
  Sem CDN: tudo em `servicos/a0/static`. Nome SinergIA visível em todas as páginas.
- Nunca mostrar CID; nunca pedir doença; grupos < 5 aparecem como "menos de 5".
- Antes de escrever código contra uma biblioteca, conferir a API da versão instalada (`uv pip show`, código-fonte em `.venv`).

## Fim de fase
Testes da fase verdes, `make reset && make up` sobe do zero, docs da fase, `CHANGELOG.md`, commit `fase N: <resumo>`.
