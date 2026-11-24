# Imagem sinergia2-app: A0 (FastAPI + HTMX), db-init e gerador de dados fictícios.
# Estágio 1: compila o Tailwind com o CLI standalone (sem Node).
FROM python:3.12-slim AS tailwind
ARG TAILWIND_VERSAO=v4.3.5
ADD https://github.com/tailwindlabs/tailwindcss/releases/download/${TAILWIND_VERSAO}/tailwindcss-linux-x64 /usr/local/bin/tailwindcss
RUN chmod +x /usr/local/bin/tailwindcss
WORKDIR /src
COPY servicos/a0 servicos/a0
RUN tailwindcss -i servicos/a0/static/css/entrada.css -o /saida/app.css --minify

# Estágio 2: aplicação Python.
FROM python:3.12-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends postgresql-client curl \
 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.13.9 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH PYTHONUNBUFFERED=1 TZ=America/Sao_Paulo
WORKDIR /app
COPY pyproject.toml uv.lock .python-version README.md ./
RUN uv sync --frozen --no-dev --extra app --no-install-project
COPY . .
RUN uv sync --frozen --no-dev --extra app
COPY --from=tailwind /saida/app.css servicos/a0/static/css/app.css
RUN mkdir -p /dados/arquivos /dados/backups
EXPOSE 8000
CMD ["uvicorn", "a0.principal:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
