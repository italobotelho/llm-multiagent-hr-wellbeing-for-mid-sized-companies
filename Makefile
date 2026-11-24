# SinergIA 2 — atalhos. Veja docs/COMO_RODAR.md.
NUCLEO  = docker compose
AGENTES = docker compose -f agentes_sim/docker-compose.yml
# Os testes rodam no computador (fora dos contêineres) e alcançam os serviços por localhost.
TESTE_ENV = DB_HOST=localhost SMTP_HOST=localhost A0_URL_PUBLICA=http://localhost:8000
PYTEST = $(TESTE_ENV) uv run --all-extras pytest -q

.PHONY: up agentes tudo down reset status logs logs-init logs-a0 restaurar-demo contratos \
        teste teste-unit teste-banco teste-dados teste-agentes teste-integracao teste-e2e teste-tela lint css

up:            ## sobe o núcleo (banco, carga, A0, Mailpit, Adminer)
	$(NUCLEO) up -d --build

agentes:       ## sobe os três agentes simulados (núcleo precisa estar no ar)
	$(AGENTES) up -d --build

tudo: up agentes

down:          ## para tudo, mantém os dados
	-$(AGENTES) down
	$(NUCLEO) down

reset:         ## para tudo e APAGA os volumes (banco, arquivos, histórico dos agentes)
	-$(AGENTES) down -v
	$(NUCLEO) down -v

status:
	$(NUCLEO) ps
	-$(AGENTES) ps

logs:
	$(NUCLEO) logs -f --tail=100

logs-init:
	$(NUCLEO) logs -f db-init

logs-a0:
	$(NUCLEO) logs -f --tail=200 a0

restaurar-demo: ## faz backup e recria os dados fictícios (só em desenvolvimento)
	$(NUCLEO) run --rm db-init python -m db_init.restaurar

contratos:     ## exporta o JSON Schema do envelope para docs/contratos/
	uv run --all-extras python -m sinergia_contratos.exportar

css:           ## compila o Tailwind localmente (precisa do binário em ~/.cache/sinergia2/tailwindcss)
	~/.cache/sinergia2/tailwindcss -i servicos/a0/static/css/entrada.css -o servicos/a0/static/css/app.css

teste: lint teste-unit teste-banco teste-dados teste-agentes teste-integracao teste-e2e

teste-unit:
	$(PYTEST) testes/unitarios

teste-banco:
	$(PYTEST) testes/banco

teste-dados:
	$(PYTEST) testes/dados

teste-agentes:
	$(PYTEST) testes/agentes

teste-integracao:
	$(PYTEST) testes/integracao

teste-e2e:
	$(PYTEST) testes/e2e

teste-tela:
	@echo "Testes de tela (Playwright) são opcionais e não foram incluídos nesta construção."

lint:
	uv run ruff check .
