# Guia do Servidor do Colega — Experimento Presencial com a Turma (Groq Real)

> **Cenário confirmado:** o servidor completo (`sinergia2`, `sinergia2-agentes` com **Groq real em A0, A1 e A2**, e `sinergia2-obs`) vai rodar na **máquina do colega** ligada ao roteador dedicado, expondo **apenas** `http://<IP_REAL_DO_COLEGA>:8000` na rede da sala.  
> **Nunca** suba este ambiente com portas auxiliares (`8025`, `1025`, `8080`, `8103`) abertas para a LAN nem versione `.env` ou senhas no Git.

---

## BLOCO A — PRÉ-TESTE (Build, `.env` e Subida Segura na Máquina do Colega)

### 1. Clonar/atualizar o repositório (`main`) e preparar o Python local

**PowerShell (Windows — principal):**
```powershell
git clone <URL_DO_REPOSITORIO> sinergia2-turma
Set-Location sinergia2-turma
git checkout main
# Se já clonado antes:
# git pull origin main

# Opcional recomendado (para scripts de senha, amostras e resumo fora dos contêineres):
uv sync --all-extras
```
> **Sem `uv` no host?** Todos os passos abaixo têm alternativa direta via `docker compose exec` / `docker compose run` (marcadas em cada etapa).  
> **Linux:** os mesmos comandos `git`, `uv` e `docker compose` funcionam em `bash`; onde houver sintaxe específica de firewall/IP, a nota Linux aparece ao lado.

---

### 2. Descobrir o IP real do colega na rede do roteador

Conecte a máquina do colega ao Wi-Fi/cabo do **roteador dedicado da sala** e confira o IPv4 real atribuído na hora *(nunca use IP fixo de outro host)*:

```powershell
Get-NetIPAddress -AddressFamily IPv4 |
  Where-Object { $_.InterfaceAlias -notmatch 'Loopback|vEthernet' -and $_.IPAddress -notmatch '^169\.254\.' } |
  Select-Object InterfaceAlias, IPAddress
```
*(No Linux: `ip -4 addr show scope global`.)*

Anote o IP exibido como `<IP_REAL_DO_COLEGA>`. A URL para a turma será:
- **`http://<IP_REAL_DO_COLEGA>:8000`** *(porta recomendada `8000`, já publicada pelo `a0`)*.
- *Se precisar trocar de porta externa* (ex.: `8088`), crie um override local não versionado alterando a porta esquerda do `a0` (`"8088:8000"`), ajuste `A0_URL_PUBLICA=http://<IP_REAL_DO_COLEGA>:8088` no `.env` e troque `8000` pela nova porta no Firewall (Passo 8).

---

### 3. Preparar `.env`, `agentes_sim/.env` e `observabilidade/.env*` **ANTES** do primeiro `db-init`

> [!IMPORTANT]
> **Detalhe crítico do `db-init` (`configuracao_inicial.py`):** na carga inicial do banco, o `db-init` só grava `GROQ_API_KEY` em `configuracao.integracao` quando `chave_cifrada IS NULL`. Se você subir o banco sem a chave e colar `GROQ_API_KEY` no `.env` **depois**, precisará salvá-la também pelo painel em **Admin → Integrações** (`/admin/integracoes`). Colocando a chave no `.env` **antes** do primeiro `docker compose up`, o A0 já nasce com a Groq ativa e cifrada no banco.

Crie e edite os arquivos locais (todos fora do Git):

```powershell
Copy-Item .env.example .env
Copy-Item agentes_sim\.env.example agentes_sim\.env
```

1. **No `.env` (raiz):** preencha/confirme:
   ```env
   GROQ_API_KEY=gsk_SUA_CHAVE_AQUI
   SINERGIA_LLM_FALSO=0
   A0_URL_PUBLICA=http://<IP_REAL_DO_COLEGA>:8000
   SINERGIA_USD_BRL=5.80
   ```
2. **No `agentes_sim/.env`:** preencha/confirme **a mesma chave** e ligue explicitamente o LLM real do A1 e os parâmetros seguros do A2:
   ```env
   GROQ_API_KEY=gsk_SUA_CHAVE_AQUI
   A1_MODO_LLM=groq
   RAG_EXIGIR_APROVACAO=1
   RAG_REESCRITA=0
   ```
   *(Se deixar `GROQ_API_KEY` comentado em `agentes_sim/.env`, sempre passe `--env-file .env --env-file agentes_sim/.env` ao subir os agentes — e nunca deixe `GROQ_API_KEY=` vazio sem `#`, senão ele sobrescreve a chave do `.env` raiz.)*
3. **Observabilidade (`observabilidade/.env` e `observabilidade/.env.instrumentacao`):** gere os segredos locais sem depender de `bash` executando exatamente este comando no PowerShell:

```powershell
python -c "import secrets, uuid; from pathlib import Path
h=lambda n: secrets.token_hex(n); u=lambda: str(uuid.uuid4())
pk, sk = 'pk-lf-'+u(), 'sk-lf-'+u()
d = Path('observabilidade')
if not (d/'.env').exists():
    (d/'.env').write_text('\n'.join([
        f'LANGFUSE_PG_SENHA={h(16)}', f'LANGFUSE_SALT={h(16)}',
        f'LANGFUSE_ENCRYPTION_KEY={h(32)}', f'NEXTAUTH_SECRET={h(32)}',
        f'CLICKHOUSE_SENHA={h(16)}', f'MINIO_SENHA={h(16)}', f'REDIS_SENHA={h(16)}',
        f'LANGFUSE_PUBLIC_KEY={pk}', f'LANGFUSE_SECRET_KEY={sk}',
        'LANGFUSE_ADMIN_EMAIL=admin@sinergia2.local',
        f'LANGFUSE_ADMIN_SENHA={h(12)}', f'GRAFANA_ADMIN_SENHA={h(12)}',
        'LANGFUSE_PORTA=3000', 'GRAFANA_PORTA=3001', 'PROMETHEUS_PORTA=9090', 'PROMETHEUS_RETENCAO=15d'
    ])+'\n', encoding='utf-8')
if not (d/'.env.instrumentacao').exists():
    (d/'.env.instrumentacao').write_text('\n'.join([
        'OBS_METRICAS=1', 'OBS_PORTA_METRICAS=9464', 'OBS_LANGFUSE=1',
        'LANGFUSE_BASE_URL=http://langfuse-web:3000',
        f'LANGFUSE_PUBLIC_KEY={pk}', f'LANGFUSE_SECRET_KEY={sk}',
        'LANGFUSE_TRACING_ENVIRONMENT=experimento-turma', 'LANGFUSE_SAMPLE_RATE=1.0',
        'OBS_LANGFUSE_TIMEOUT_S=3', f'OBS_SAL_PSEUDONIMO={h(16)}'
    ])+'\n', encoding='utf-8')
print('observabilidade/.env e .env.instrumentacao prontos')"
```
*(Em Linux/macOS ou se tiver `make`: `make obs-config` também gera os mesmos arquivos.)*

---

### 4. Build, ingestão/homologação RAG e subida completa (ordem exata)

1. **Subir o núcleo (`db`, `db-init`, `a0`, `mailpit`, `adminer`) com override LAN:**
   ```powershell
   docker compose -f docker-compose.yml -f docker-compose.lan.yml up -d --build
   ```
2. **Aguardar `db-init` concluir (`Exited (0)`) e `a0` ficar `healthy`:**
   ```powershell
   docker compose -f docker-compose.yml -f docker-compose.lan.yml ps -a
   ```
3. **Gerar o índice RAG do A2 e homologar as 4 bases mantendo `RAG_EXIGIR_APROVACAO=1`:**
   ```powershell
   docker compose --env-file .env --env-file agentes_sim/.env -f agentes_sim/docker-compose.yml run --rm --build --no-deps a2-console python -m agente_a2 ingerir

   # Homologar as 4 bases no volume a2_indice sem desligar RAG_EXIGIR_APROVACAO=1:
   Get-Content scripts\homologar_bases_a2.py -Raw |
     docker compose --env-file .env --env-file agentes_sim/.env -f agentes_sim/docker-compose.yml run --rm --no-deps -T a2-sinergia python - --indice /app/indice_local/indice.json --confirmar --responsavel "RH Turma"
   ```
   *(Linux: `cat scripts/homologar_bases_a2.py | docker compose ... -T a2-sinergia python - --indice /app/indice_local/indice.json --confirmar --responsavel "RH Turma"`.)*
4. **Subir os agentes (`a1-sinergia`, `a2-sinergia`, `agente-a3`) com o override LAN:**
   ```powershell
   docker compose --env-file .env --env-file agentes_sim/.env -f agentes_sim/docker-compose.yml -f agentes_sim/docker-compose.lan.yml up -d --build
   ```
5. **Subir a observabilidade (`Langfuse`, `Grafana`, `Prometheus`, `cAdvisor`):**
   ```powershell
   docker compose --env-file observabilidade/.env -f observabilidade/docker-compose.yml up -d
   ```
   *(Se você gerou `observabilidade/.env.instrumentacao` depois de já ter subido o núcleo/agentes, recrie apenas os contêineres consumidores com `up -d --no-deps --force-recreate a0` e `a1-sinergia a2-sinergia agente-a3`.)*

---

### 5. Aprovar agentes e confirmar Groq real no painel Admin

1. Acesse **`http://localhost:8000`** no navegador do servidor e entre como **`admin`** (`1234` antes da troca no passo 6).
2. Vá em **Admin → Agentes** e confirme/aprove **`A1`**, **`A2`** e **`A3`**, clicando em **Testar conexão** em cada um.
3. Vá em **Admin → Integrações** → clique em **Testar conexão** na Groq e confirme que retorna **`ok`** com os modelos ativos **e não** *"modo falso"*. *(Se já havia banco antigo sem chave, cole `GROQ_API_KEY` aqui e clique em Salvar.)*

---

### 6. Rotacionar senhas privilegiadas (`admin`, `rh`, `tst`, `auditor`, `gestor*`)

Antes de abrir o Firewall para a turma, troque a senha padrão `1234` de todas as contas privilegiadas (digite no terminal sem projetar na tela e guarde fora do Git):

```powershell
# Conferência prévia sem alterar o banco:
uv run --locked --extra app python scripts/trocar_senhas_privilegiadas.py --dry-run

# Rotação interativa (com DB publicado em 127.0.0.1:5432):
$env:DB_HOST = "127.0.0.1"
uv run --locked --extra app python scripts/trocar_senhas_privilegiadas.py
```
*(Sem `uv` no host: `Get-Content scripts\trocar_senhas_privilegiadas.py -Raw | docker compose exec -T a0 uv run --no-sync python -`.)*

---

### 7. Conferir isolamento de portas (`0.0.0.0` vs `127.0.0.1`)

```powershell
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -in 5432,8000,8025,1025,8080,8101,8102,8103,3000,3001,9090 } | Sort-Object LocalPort | Format-Table LocalAddress,LocalPort
```
Confirme que **apenas `:8000` (`a0`)** está em `0.0.0.0` / `::`; todas as demais (`5432`, `8025`, `1025`, `8080`, `8103`, `3000`, `3001`, `9090`) devem aparecer em `127.0.0.1` ou sem publicação no host.

---

### 8. Abrir Firewall na porta TCP `8000` e testar de um dispositivo na LAN

Garanta que o perfil da rede Wi-Fi do roteador esteja como **Privada** (*Configurações → Rede e Internet*) e abra um **PowerShell como Administrador**:

```powershell
New-NetFirewallRule -DisplayName "SinergIA2 A0 LAN (8000)" `
  -Direction Inbound -Protocol TCP -LocalPort 8000 `
  -Action Allow -Profile Private
```
*(Linux `ufw`: `sudo ufw allow proto tcp from 192.168.0.0/16 to any port 8000` ajustado à sub-rede do roteador.)*

Teste de um **celular ou outro notebook** conectado ao mesmo Wi-Fi do roteador:
- Acesse `http://<IP_REAL_DO_COLEGA>:8000/saude` → deve retornar `{"status": "ok", ...}` (HTTP `200`).

---

### 9. Gerar atestados sintéticos e extrair a **lista limpa de matrículas** do banco local

```powershell
# Gera atestado_turma_legivel.(png|pdf) e atestado_turma_ilegivel_divergente.(png|pdf) em scratch/amostras_turma/
uv run --locked --extra app python scripts/gerar_atestados_sinteticos_turma.py --saida-dir scratch/amostras_turma
```

Extrair **direto do banco do colega** apenas matrículas ativas fora de férias e sem atestado/afastamento em `public.hoje_sistema()` *(nunca fixe cegamente listas antigas; matrículas como `10143`, `10153`, `10166`, `10173`, `10183` e `10189` podem estar de férias ou afastamento na janela do sistema)*:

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
Distribua aos colegas **uma matrícula exclusiva por pessoa** extraída dessa saída (senha dev padrão `1234`) junto com `docs/experimento_turma/ROTEIRO_TURMA.md` e os arquivos de `scratch/amostras_turma/`.

---

## BLOCO B — DURANTE O TESTE

1. **Anote os horários exatos** de início e fim no fuso `America/Sao_Paulo` (ex.: `2026-12-11T16:40:00-03:00` até `2026-12-11T17:15:00-03:00`).
2. Se houver mais de 15 participantes, libere em **3 ondas cadenciadas** a cada 5 minutos para não saturar os `8.000 TPM` da chave gratuita Groq. Caso ocorra `429` momentâneo, a cascata (`120b ↔ 20b → qwen/qwen3.8-27b` → extrativo/HITL) absorve o salto automaticamente.
3. Reforce no quadro: **usar somente as matrículas fictícias e os 2 atestados sintéticos**, seguindo as 6 etapas (incluindo o formulário curto da Etapa 6 ao final).
4. Acompanhe em tempo real no notebook servidor (`localhost` apenas):
   - **Tráfego do A0:** `http://localhost:8000/admin/trafego` e `/admin/saude`
   - **Grafana:** `http://localhost:3001` (painéis de tarefas, latência e fallback)
   - **Langfuse:** `http://localhost:3000` (traces mascarados de A0/A1/A2 sem PII)

---

## BLOCO C — PÓS-TESTE (Coleta e Encerramento na Máquina do Colega)

1. **Fechar imediatamente o acesso LAN e o Firewall:**
   ```powershell
   # PowerShell Admin:
   Remove-NetFirewallRule -DisplayName "SinergIA2 A0 LAN (8000)"
   ```
   Volte `A0_URL_PUBLICA=http://localhost:8000` no `.env` (ou derrube as pilhas sem `-v` se quiser encerrar o servidor: `docker compose ... down` em cada compose, preservando dados para extração caso ainda vá rodar o passo 2 antes).

2. **Extrair os registros do A2, exportar o CSV da Etapa 6 e gerar o consolidado:**
   Salve o CSV das respostas da Etapa 6 em `scratch\pesquisa_etapa6.csv` e rode na máquina do colega (substituindo `INICIO` e `FIM` anotados no Bloco B):
   ```powershell
   New-Item -ItemType Directory -Force -Path scratch | Out-Null
   docker cp sinergia2-agentes-a2-sinergia-1:/app/dados/interacoes.db scratch\a2_interacoes_aula.db

   $env:DB_HOST = "127.0.0.1"
   $env:POSTGRES_USER = "admin"
   $env:POSTGRES_PASSWORD = "1234"
   $env:DB_NOME = "sinergia"

   uv run --locked --extra app python scripts/resumo_experimento_turma.py `
     --inicio "2026-12-11T16:40:00-03:00" `
     --fim "2026-12-11T17:30:00-03:00" `
     --a2-sqlite scratch\a2_interacoes_aula.db `
     --csv-pesquisa scratch\pesquisa_etapa6.csv `
     --ragas-saida scratch\ragas.jsonl `
     --resumo-json scratch\resumo_aula.json `
     --resumo-md scratch\resumo_aula.md
   ```
   *(Se o colega não tiver `uv`, garanta que a porta `5432` esteja no host ou execute um contêiner temporário na rede `sinergia2-rede` montando `-v ${PWD}:/work`.)*

3. **Avaliação RAGAS offline (opcional) e envio:**
   - Se houver cota Groq restante após a aula, é possível avaliar `scratch\ragas.jsonl` (*Faithfulness*, *Answer Relevancy*, *Context Recall*) em script offline separado sem impactar usuários.
   - Envie para consolidação no relatório final **somente**:
     - `scratch/resumo_aula.json`
     - `scratch/resumo_aula.md`
     - `scratch/ragas.jsonl`
     - `scratch/pesquisa_etapa6.csv`
   - **Nunca** envie `.env`, `agentes_sim/.env`, `observabilidade/.env`, senhas rotacionadas ou banco bruto.
