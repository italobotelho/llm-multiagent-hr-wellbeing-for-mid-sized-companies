#!/usr/bin/env bash
# SinergIA 2 — gera a configuração local da observabilidade (chamado por `make obs-config`).
#
#   observabilidade/.env                 segredos da pilha (Langfuse, ClickHouse, MinIO, Redis, Grafana)
#   observabilidade/.env.instrumentacao  o que o A0 e os agentes leem (OBS_*, chaves do projeto no Langfuse)
#
# Nunca sobrescreve um arquivo que já existe. Os dois ficam fora do Git (.gitignore) e com permissão 600.
# Segredos gerados com o módulo `secrets` do Python (aleatoriedade criptográfica).
set -euo pipefail
cd "$(dirname "$0")"
umask 077

hex() { python3 -c "import secrets; print(secrets.token_hex($1))"; }
uuid() { python3 -c "import uuid; print(uuid.uuid4())"; }

if [ -f .env ]; then
  echo "observabilidade/.env já existe (mantido)."
else
  cat > .env <<EOF
# Segredos da pilha de observabilidade do SinergIA 2 (gerado por make obs-config). NÃO versionar.
LANGFUSE_PG_SENHA=$(hex 16)
LANGFUSE_SALT=$(hex 16)
LANGFUSE_ENCRYPTION_KEY=$(hex 32)
NEXTAUTH_SECRET=$(hex 32)
CLICKHOUSE_SENHA=$(hex 16)
MINIO_SENHA=$(hex 16)
REDIS_SENHA=$(hex 16)
# Projeto "SinergIA 2" criado automaticamente no Langfuse com estas chaves
LANGFUSE_PUBLIC_KEY=pk-lf-$(uuid)
LANGFUSE_SECRET_KEY=sk-lf-$(uuid)
# Usuário administrador do Langfuse (e-mail fictício, só identifica o login local)
LANGFUSE_ADMIN_EMAIL=admin@sinergia2.local
LANGFUSE_ADMIN_SENHA=$(hex 12)
# Grafana (usuário: admin)
GRAFANA_ADMIN_SENHA=$(hex 12)
# Portas no host (sempre em 127.0.0.1)
LANGFUSE_PORTA=3000
GRAFANA_PORTA=3001
PROMETHEUS_PORTA=9090
PROMETHEUS_RETENCAO=15d
EOF
  echo "criado observabilidade/.env"
fi

if [ -f .env.instrumentacao ]; then
  echo "observabilidade/.env.instrumentacao já existe (mantido)."
else
  pk=$(grep '^LANGFUSE_PUBLIC_KEY=' .env | cut -d= -f2-)
  sk=$(grep '^LANGFUSE_SECRET_KEY=' .env | cut -d= -f2-)
  cat > .env.instrumentacao <<EOF
# Instrumentação do SinergIA 2 — lido pelo A0 e pelos agentes (env_file opcional nas composes). NÃO versionar.
# Desligar: OBS_METRICAS=0 e OBS_LANGFUSE=0 (make obs-desligar) ou apagar este arquivo; depois recriar os contêineres.
OBS_METRICAS=1
OBS_PORTA_METRICAS=9464
OBS_LANGFUSE=1
LANGFUSE_BASE_URL=http://langfuse-web:3000
LANGFUSE_PUBLIC_KEY=${pk}
LANGFUSE_SECRET_KEY=${sk}
LANGFUSE_TRACING_ENVIRONMENT=desenvolvimento
LANGFUSE_SAMPLE_RATE=1.0
OBS_LANGFUSE_TIMEOUT_S=3
OBS_SAL_PSEUDONIMO=$(hex 16)
EOF
  echo "criado observabilidade/.env.instrumentacao"
fi
chmod 600 .env .env.instrumentacao
echo "Pronto. Próximos passos: make obs-up && make obs-ligar"
