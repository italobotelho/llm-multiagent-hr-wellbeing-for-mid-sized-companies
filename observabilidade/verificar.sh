#!/usr/bin/env bash
# SinergIA 2 — verificação rápida da observabilidade (make obs-verificar). Só leitura: não grava nada.
# Confere: saúde do Langfuse, Grafana e Prometheus; alvos coletados; conectividade entre contêineres;
# que /metrics NÃO está publicado no host.
set -uo pipefail
ok() { printf '  \033[32mok\033[0m  %s\n' "$1"; }
falha() { printf '  \033[31mFALHA\033[0m %s\n' "$1"; FALHAS=$((FALHAS + 1)); }
FALHAS=0
LF=${LANGFUSE_PORTA:-3000}; GF=${GRAFANA_PORTA:-3001}; PR=${PROMETHEUS_PORTA:-9090}

echo "Interfaces (host, 127.0.0.1):"
curl -fsS --max-time 5 "http://127.0.0.1:$LF/api/public/health" >/dev/null && ok "Langfuse   http://localhost:$LF" || falha "Langfuse em :$LF"
curl -fsS --max-time 5 "http://127.0.0.1:$GF/api/health" >/dev/null && ok "Grafana    http://localhost:$GF" || falha "Grafana em :$GF"
curl -fsS --max-time 5 "http://127.0.0.1:$PR/-/ready" >/dev/null && ok "Prometheus http://localhost:$PR" || falha "Prometheus em :$PR"

echo "Alvos do Prometheus (job: saúde):"
curl -fsS --max-time 5 "http://127.0.0.1:$PR/api/v1/targets?state=active" 2>/dev/null | python3 -c '
import json, sys
for t in sorted(json.load(sys.stdin)["data"]["activeTargets"], key=lambda t: t["labels"]["job"]):
    erro = (" — " + t["lastError"]) if t.get("lastError") else ""
    saude, job, url = t["health"], t["labels"]["job"], t["scrapeUrl"]
    print(f"  {saude:7} {job:14} {url}{erro}")
' || falha "não consegui listar os alvos"

echo "Conectividade entre contêineres:"
for alvo in a0:9464 a1-sinergia:9464 a2-sinergia:9464 agente-a3:9464; do
  docker exec sinergia2-obs-prometheus-1 wget -q -O /dev/null -T 3 "http://$alvo/metrics" 2>/dev/null \
    && ok "prometheus → $alvo/metrics" || falha "prometheus → $alvo/metrics"
done
docker exec sinergia2-a0-1 curl -fsS --max-time 3 http://langfuse-web:3000/api/public/health >/dev/null 2>&1 \
  && ok "a0 → langfuse-web:3000 (envio de traces)" || falha "a0 → langfuse-web:3000"
docker exec sinergia2-agentes-a2-sinergia-1 python -c "import urllib.request;urllib.request.urlopen('http://langfuse-web:3000/api/public/health',timeout=3)" 2>/dev/null \
  && ok "a2-sinergia → langfuse-web:3000" || falha "a2-sinergia → langfuse-web:3000"

echo "Exposição:"
if curl -s --max-time 2 -o /dev/null "http://127.0.0.1:9464/metrics"; then falha "/metrics (9464) acessível no host"; else ok "/metrics (9464) não publicado no host"; fi

[ "$FALHAS" -eq 0 ] && echo "Tudo certo." || { echo "$FALHAS verificação(ões) falharam."; exit 1; }
