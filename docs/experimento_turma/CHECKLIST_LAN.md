# Checklist de Segurança e Publicação na LAN (Roteador Dedicado — Referência Windows)

> **Servidor Linux na sala:** use o guia canônico [GUIA_SERVIDOR_COLEGA.md](GUIA_SERVIDOR_COLEGA.md) (`bash`, `ufw`, `ss`). Este arquivo mantém os comandos equivalentes para host **Windows PowerShell**.

Objetivo: expor **exclusivamente** a porta `8000` (Orquestrador A0) na rede Wi-Fi/LAN da turma em **Groq real (A0, A1 e A2)**, mantendo PostgreSQL, Mailpit, Adminer, A3, Langfuse, Grafana e Prometheus presos em `127.0.0.1`.

## 1. Preparação das portas no Compose (`!override`) e repasse de `GROQ_API_KEY`

Sempre suba passando `--env-file .env --env-file agentes_sim/.env` para os agentes e usando os arquivos `-f ...lan.yml`:

```powershell
# Núcleo (mantém só 8000 em 0.0.0.0; 8025, 1025, 8080 e 5432 em 127.0.0.1)
docker compose -f docker-compose.yml -f docker-compose.lan.yml up -d --build

# Agentes (repassa GROQ_API_KEY a A1/A2 e prende 8101, 8102 e 8103 em 127.0.0.1)
docker compose --env-file .env --env-file agentes_sim/.env -f agentes_sim/docker-compose.yml -f agentes_sim/docker-compose.lan.yml up -d --build
```

Verificação obrigatória antes de abrir a sala:

```powershell
docker compose -f docker-compose.yml -f docker-compose.lan.yml config
docker compose --env-file .env --env-file agentes_sim/.env -f agentes_sim/docker-compose.yml -f agentes_sim/docker-compose.lan.yml config
```

## 2. Configuração de `.env` antes do primeiro `db-init` (não versionar)

Descubra o IP real do host conectado ao roteador dedicado (`Get-NetIPAddress -AddressFamily IPv4` ou `ipconfig`) — nunca fixe IP de outra máquina — e ajuste **antes** da primeira subida do `db-init`:

- **`.env` raiz:**
  - `A0_URL_PUBLICA=http://<IP_REAL_DO_COLEGA>:8000`
  - `GROQ_API_KEY=<chave>`
  - `SINERGIA_LLM_FALSO=0`
  - *(Nota: `configuracao_inicial.py` só grava `GROQ_API_KEY` em `configuracao.integracao` se `chave_cifrada IS NULL`. Se a chave for inserida depois do primeiro `db-init`, salve/teste também em **Admin → Integrações**.)*
- **`agentes_sim/.env`:**
  - `GROQ_API_KEY=<mesma_chave>` *(ou deixe comentado ao usar `--env-file .env --env-file agentes_sim/.env`; nunca deixe vazio sem `#`)*
  - `A1_MODO_LLM=groq` *(sem esta variável, o padrão do A1 é `mock`)*
  - `RAG_EXIGIR_APROVACAO=1`
  - `RAG_REESCRITA=0`
- Homologue as 4 bases PDF do A2 mantendo `RAG_EXIGIR_APROVACAO=1` (ver passo A.4 de `GUIA_SERVIDOR_COLEGA.md`).

## 3. Rotação de senhas privilegiadas antes da aula

Troque a senha padrão `1234` de `admin`, `rh`, `tst`, `auditor` e `gestor*` no servidor da aula antes de abrir o firewall:

```powershell
uv run --locked --extra app python scripts/trocar_senhas_privilegiadas.py --dry-run
$env:DB_HOST = "127.0.0.1"
uv run --locked --extra app python scripts/trocar_senhas_privilegiadas.py
```

## 4. Firewall do Windows (somente perfil Privado, porta TCP 8000)

Execute em PowerShell Administrador **somente após conferir portas e senhas**, garantindo que a rede do roteador esteja no perfil **Privada**:

```powershell
New-NetFirewallRule -DisplayName "SinergIA2 A0 LAN (8000)" `
  -Direction Inbound -Protocol TCP -LocalPort 8000 `
  -Action Allow -Profile Private

# Remover imediatamente ao término da aula:
# Remove-NetFirewallRule -DisplayName "SinergIA2 A0 LAN (8000)"
```

## 5. Lista limpa de matrículas (filtrando férias e afastamento via SQL)

Nunca reutilize listas fixas que possam incluir colaboradores em férias ou afastamento na data de referência (`public.hoje_sistema()`) — por exemplo, `10143`, `10153`, `10166`, `10173`, `10183` e `10189` precisam ser filtradas diretamente contra `cadastro.ferias` e `afastamento.atestado`. Rode a consulta somente leitura direto no banco do servidor da aula:

```powershell
docker compose exec -T db psql -U admin -d sinergia -c "
BEGIN READ ONLY;
SELECT u.login,
       col.id_colaborador,
       to_char(col.jornada_inicio, 'HH24:MI') || '-' || to_char(col.jornada_fim, 'HH24:MI') AS turno,
       (u.aceitou_privacidade_em IS NULL) AS priv_pendente
FROM cadastro.usuario u
JOIN cadastro.colaborador col ON col.id_colaborador = u.id_colaborador
WHERE u.perfil = 'COLABORADOR'
  AND u.ativo = true
  AND col.situacao = 'ATIVO'
  AND col.id_colaborador BETWEEN 141 AND 400
  AND col.email IS NOT NULL
  AND NOT EXISTS (
      SELECT 1 FROM cadastro.ferias f
      WHERE f.id_colaborador = col.id_colaborador
        AND f.situacao <> 'CANCELADA'
        AND public.hoje_sistema() BETWEEN f.inicio AND f.fim
  )
  AND NOT EXISTS (
      SELECT 1 FROM afastamento.atestado a
      WHERE a.id_colaborador = col.id_colaborador
        AND a.situacao_validacao <> 'REJEITADO'
        AND public.hoje_sistema() BETWEEN a.inicio AND a.fim
  )
ORDER BY col.id_colaborador
LIMIT 80;
ROLLBACK;"
```
