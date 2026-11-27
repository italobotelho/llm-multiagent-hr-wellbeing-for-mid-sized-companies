# SinergIA 2 — atalhos. Veja docs/COMO_RODAR.md.
NUCLEO  = docker compose
AGENTES = docker compose --env-file .env --env-file agentes_sim/.env -f agentes_sim/docker-compose.yml
# Os testes rodam no computador (fora dos contêineres) e alcançam os serviços por localhost.
TESTE_ENV = DB_HOST=localhost SMTP_HOST=localhost A0_URL_PUBLICA=http://localhost:8000
PYTEST = $(TESTE_ENV) uv run --all-extras pytest -q

.PHONY: up agentes a1-console a2-indice a2-console tudo down reset status logs logs-init logs-a0 restaurar-demo contratos \
        teste teste-unit teste-banco teste-dados teste-agentes teste-integracao teste-e2e teste-tela lint css

up:            ## sobe o núcleo (banco, carga, A0, Mailpit, Adminer)
	$(NUCLEO) up -d --build

agentes:       ## sobe A1-Sinergia, A2-Sinergia e A3 simulado (núcleo precisa estar no ar)
	$(AGENTES) build a1-sinergia
	$(AGENTES) --profile retorno-a1 stop agente-a1
	$(AGENTES) up -d --build

a1-console:    ## sobe o painel local do A1-Sinergia em 127.0.0.1:8101
	$(AGENTES) up -d --build --no-deps a1-console

a2-indice:     ## prepara o índice do A2 com as bases da imagem
	$(AGENTES) run --rm --build --no-deps a2-console python -m agente_a2 ingerir

a2-console:    ## abre o chat próprio do A2 em 127.0.0.1:8112 no host Linux
	$(AGENTES) run --rm --no-deps a2-console

tudo: up agentes

down:          ## para tudo, mantém os dados
	-$(AGENTES) --profile retorno-a1 --profile console-a1 --profile retorno-a2 --profile console-a2 down
	$(NUCLEO) down

reset:         ## para tudo e APAGA os volumes (banco, arquivos, histórico dos agentes)
	-$(AGENTES) --profile retorno-a1 --profile console-a1 --profile retorno-a2 --profile console-a2 down -v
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

# Use PG* ou PGSERVICE para selecionar o banco e o papel de leitura.
MONITOR = uv run --locked --extra app python scripts/monitoramento/monitor.py
.PHONY: monitor-trafego monitor-casos monitor-agentes

monitor-trafego:
	$(MONITOR) trafego $(ARGS)

monitor-casos:
	$(MONITOR) casos $(ARGS)

monitor-agentes:
	$(MONITOR) agentes $(ARGS)
