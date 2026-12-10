# Imagem sinergia2-agente-sim: o mesmo serviço para A1, A2 e A3 (variável AGENTE).
FROM python:3.12-slim AS tailwind
ARG TAILWIND_VERSAO=v4.3.5
ADD https://github.com/tailwindlabs/tailwindcss/releases/download/${TAILWIND_VERSAO}/tailwindcss-linux-x64 /usr/local/bin/tailwindcss
RUN chmod +x /usr/local/bin/tailwindcss
WORKDIR /src
COPY servicos/a0/static/css servicos/a0/static/css
COPY servicos/a0/templates servicos/a0/templates
COPY agentes_sim/agente_sim/templates agentes_sim/agente_sim/templates
RUN tailwindcss -i servicos/a0/static/css/entrada.css -o /saida/app.css --minify

FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.9 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH PYTHONUNBUFFERED=1 TZ=America/Sao_Paulo
WORKDIR /app
COPY pyproject.toml uv.lock .python-version README.md ./
RUN uv sync --frozen --no-dev --extra agente --no-install-project
COPY pacotes pacotes
COPY agentes_sim/agente_sim agentes_sim/agente_sim
# o empacotamento lista todos os pacotes; os que o agente não usa entram vazios
RUN mkdir -p servicos/a0 servicos/db_init servicos/dados_ficticios \
 && touch servicos/a0/__init__.py servicos/db_init/__init__.py servicos/dados_ficticios/__init__.py \
 && uv sync --frozen --no-dev --extra agente
COPY servicos/a0/static/js agentes_sim/agente_sim/static/js
COPY servicos/a0/static/fontes agentes_sim/agente_sim/static/fontes
COPY servicos/a0/static/img agentes_sim/agente_sim/static/img
COPY --from=tailwind /saida/app.css agentes_sim/agente_sim/static/css/app.css
ENV STATIC_DIR=/app/agentes_sim/agente_sim/static
# O lançador instrumenta o app se OBS_* estiver ligado (tools-agent-ops.md) e chama o mesmo uvicorn de antes.
CMD ["sh", "-c", "exec python -m sinergia_observabilidade.servir --app agente_sim.servidor:app -- uvicorn agente_sim.servidor:app --host 0.0.0.0 --port ${PORTA}"]
