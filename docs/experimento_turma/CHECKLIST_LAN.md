# Checklist de Segurança e Publicação na LAN (Roteador Dedicado)

Objetivo: expor **exclusivamente** a porta `8000` (Orquestrador A0) na rede Wi-Fi/LAN da turma (`~50` participantes), mantendo banco de dados, Mailpit, Adminer, A3, Langfuse, Grafana e Prometheus presos em `127.0.0.1`.

## 1. Preparação das portas no Compose (`!override`)

Sempre suba os serviços usando os arquivos `-f ...lan.yml` em conjunto:

```powershell
# Núcleo (mantém só 8000 em 0.0.0.0; 8025, 1025, 8080 e 5432 em 127.0.0.1)
docker compose -f docker-compose.yml -f docker-compose.lan.yml up -d

# Agentes (prende 8101, 8102 e 8103 em 127.0.0.1)
docker compose -f agentes_sim/docker-compose.yml -f agentes_sim/docker-compose.lan.yml up -d
```

Verificação obrigatória antes de abrir a sala (confirma que **só `8000`** está fora de `127.0.0.1`):

```powershell
docker compose -f docker-compose.yml -f docker-compose.lan.yml config
docker compose -f agentes_sim/docker-compose.yml -f agentes_sim/docker-compose.lan.yml config
```

## 2. Configuração do `.env` local (sem versionar)

Descubra o IP da interface conectada ao roteador dedicado (`ipconfig`) e ajuste no `.env` raiz (nunca versione `.env`):

- `A0_URL_PUBLICA=http://<IP_LAN>:8000`
- `RAG_EXIGIR_APROVACAO=1`
- `RAG_REESCRITA=0`
- Certifique-se de que as 4 bases PDF do A2 foram homologadas com `uv run python scripts/homologar_bases_a2.py`.
- Observação sobre cookie de sessão: em HTTP LAN (`http://<IP_LAN>:8000`), `servicos/a0/autenticacao/rotas.py` (`_cookie_seguro`) só ativa `Secure` quando o esquema é HTTPS; evite configurar proxy HTTPS sem TLS real.

## 3. Rotação de senhas privilegiadas antes da aula

Troque a senha padrão `1234` de `admin`, `rh`, `tst`, `auditor` e `gestor*` antes de ligar o roteador:

```powershell
# 1. Conferência sem escrita
uv run python scripts/trocar_senhas_privilegiadas.py --dry-run

# 2. Rotação interativa (não grava segredo no histórico do PowerShell)
uv run python scripts/trocar_senhas_privilegiadas.py
```

## 4. Firewall do Windows (somente perfil Privado, porta TCP 8000)

Execute em PowerShell com permissão de Administrador **somente após autorização** e garanta que a rede do roteador dedicado esteja marcada como **Privada** (não Pública):

```powershell
# Criar regra restrita à porta 8000 no perfil Private
New-NetFirewallRule -DisplayName "SinergIA2 A0 LAN (8000)" `
  -Direction Inbound -Protocol TCP -LocalPort 8000 `
  -Action Allow -Profile Private

# Para remover ao término da aula:
# Remove-NetFirewallRule -DisplayName "SinergIA2 A0 LAN (8000)"
```

## 5. Faixa segura de matrículas dos colegas

Distribua exclusivamente matrículas da faixa **`10141` a `10400`** (IDs `1`–`140` são reservados para casos plantados, demonstrações e suítes de teste em `docs/BANCO.md`). Lista recomendada para o horário **16h30–19h00** em 3 ondas cadenciadas de ~17 participantes (senhas padrão de dev `1234` apenas para esses logins de colaborador):

- Consulte e imprima os logins disponíveis diretamente em sessão somente leitura antes da sessão para validar email confirmado e aceite de privacidade inicial.
