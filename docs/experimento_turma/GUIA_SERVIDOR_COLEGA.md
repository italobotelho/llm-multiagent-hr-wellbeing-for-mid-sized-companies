# Guia do Servidor (Linux) — Experimento Presencial com a Turma (Groq Real)

> **Cenário:** você vai subir o servidor completo (`sinergia2`, `sinergia2-agentes` com **Groq real em A0, A1 e A2**, e `sinergia2-obs`) na sua máquina **Linux** conectada ao roteador dedicado da sala, expondo **apenas** `http://<SEU_IP_LAN>:8000` na rede.  
> **Segurança:** nunca suba o sistema sem os overrides `docker-compose.lan.yml` (que prendem `8025`, `1025`, `8080` e `8103` em `127.0.0.1`) e nunca versione arquivos `.env` ou senhas no Git.

---

## BLOCO A — PRÉ-TESTE (Build, `.env` e Subida Segura no Linux)

### 1. Clonar/atualizar o repositório (`main`) e preparar o ambiente

No terminal (`bash`):

```bash
git clone https://github.com/italobotelho/llm-multiagent-hr-wellbeing-for-mid-sized-companies.git sinergia2-turma
cd sinergia2-turma
git checkout main
# Se já tiver o repositório clonado:
# git pull origin main

# Opcional recomendado (para scripts de senha, amostras e resumo fora dos contêineres):
uv sync --all-extras
```

> **Sem `uv` instalado no host?** Os passos de homologação, troca de senhas e extração têm alternativa direta via `docker compose` indicada abaixo.  
> **Pré-requisitos no Linux:** Docker Engine + Docker Compose v2 (`docker compose version`), portas locais livres (`5432`, `8000`, `8025`, `1025`, `8080`, `8103`, `3000`, `3001`, `9090`).

---

### 2. Descobrir o seu IP na rede do roteador

Conecte sua máquina ao Wi-Fi ou cabo do **roteador dedicado da sala** e confira o IPv4 atribuído na hora *(não reutilize IP de outro teste)*:

```bash
ip -4 addr show scope global | grep -oP '(?<=inet\s)\d+(\.\d+){3}'
# ou: hostname -I
```

Anote o IP exibido como `<SEU_IP_LAN>`. A URL que você vai passar para a turma será:
- **`http://<SEU_IP_LAN>:8000`** *(porta recomendada `8000`, já publicada pelo `a0`)*.
- *Se precisar trocar de porta externa* (ex.: `8088`), crie um override local não versionado alterando a porta esquerda do `a0` (`"8088:8000"`), ajuste `A0_URL_PUBLICA=http://<SEU_IP_LAN>:8088` no `.env` e libere a porta `8088` no Firewall (Passo 8).

---

### 3. Preparar `.env`, `agentes_sim/.env` e `observabilidade/.env*` **ANTES** do primeiro `db-init`

> [!IMPORTANT]
> **Regra crítica do `db-init` (`configuracao_inicial.py`):** na carga inicial do banco, o `db-init` só grava `GROQ_API_KEY` em `configuracao.integracao` quando `chave_cifrada IS NULL`. Se você subir o banco sem a chave e colar `GROQ_API_KEY` no `.env` **depois**, precisará salvá-la manualmente em **Admin → Integrações** (`/admin/integracoes`). Colocando a chave no `.env` **antes** do primeiro `docker compose up`, o A0 já nasce com a Groq ativa e cifrada no banco.

Crie as cópias locais dos arquivos de ambiente:

```bash
cp -n .env.example .env
cp -n agentes_sim/.env.example agentes_sim/.env
```

1. **Edite `.env` (raiz)** e preencha/confirme:
   ```env
   GROQ_API_KEY=gsk_SUA_CHAVE_AQUI
   SINERGIA_LLM_FALSO=0
   A0_URL_PUBLICA=http://<SEU_IP_LAN>:8000
   SINERGIA_USD_BRL=5.80
   ```
2. **Edite `agentes_sim/.env`** com **a mesma chave** e ligue explicitamente o LLM real do A1 e os parâmetros seguros do A2:
   ```env
   GROQ_API_KEY=gsk_SUA_CHAVE_AQUI
   A1_MODO_LLM=groq
   RAG_EXIGIR_APROVACAO=1
   RAG_REESCRITA=0
   ```
   *(Se deixar `GROQ_API_KEY` comentado com `#` em `agentes_sim/.env`, a chave do `.env` raiz é repassada ao usar `--env-file .env --env-file agentes_sim/.env`. Nunca deixe `GROQ_API_KEY=` vazio sem `#`.)*
3. **Gere os segredos da observabilidade** (`observabilidade/.env` e `observabilidade/.env.instrumentacao`):
   ```bash
   bash observabilidade/configurar.sh
   # ou: make obs-config
   ```

---

### 4. Build, ingestão/homologação RAG e subida completa (ordem exata)

1. **Subir o núcleo (`db`, `db-init`, `a0`, `mailpit`, `adminer`) com override LAN:**
   ```bash
   docker compose -f docker-compose.yml -f docker-compose.lan.yml up -d --build
   ```
2. **Aguardar `db-init` concluir (`Exited (0)`) e `a0` ficar `healthy`:**
   ```bash
   docker compose -f docker-compose.yml -f docker-compose.lan.yml ps -a
   # Para acompanhar o db-init: docker compose logs -f db-init
   ```
3. **Gerar o índice RAG do A2 e homologar as 4 bases mantendo `RAG_EXIGIR_APROVACAO=1`:**
   ```bash
   docker compose --env-file .env --env-file agentes_sim/.env -f agentes_sim/docker-compose.yml run --rm --build --no-deps a2-console python -m agente_a2 ingerir

   cat scripts/homologar_bases_a2.py | \
     docker compose --env-file .env --env-file agentes_sim/.env -f agentes_sim/docker-compose.yml run --rm --no-deps -T a2-sinergia python - --indice /app/indice_local/indice.json --confirmar --responsavel "RH Turma"
   ```
4. **Subir os agentes (`a1-sinergia`, `a2-sinergia`, `agente-a3`) com o override LAN:**
   ```bash
   docker compose --env-file .env --env-file agentes_sim/.env -f agentes_sim/docker-compose.yml -f agentes_sim/docker-compose.lan.yml up -d --build
   ```
5. **Subir a observabilidade (`Langfuse`, `Grafana`, `Prometheus`, `cAdvisor`):**
   ```bash
   docker compose --env-file observabilidade/.env -f observabilidade/docker-compose.yml up -d
   ```
   *(Se você gerou `observabilidade/.env.instrumentacao` depois de já ter subido o núcleo ou os agentes, recrie os contêineres consumidores com `docker compose -f docker-compose.yml -f docker-compose.lan.yml up -d --no-deps --force-recreate a0` e o mesmo para `a1-sinergia a2-sinergia agente-a3`.)*

---

### 5. Aprovar agentes e confirmar Groq real no painel Admin

1. No navegador da sua máquina, acesse **`http://localhost:8000`** e entre como **`admin`** (senha inicial `1234` antes da troca no Passo 6).
2. Vá em **Admin → Agentes** e clique em **Aprovar** + **Testar conexão** para **`A1`**, **`A2`** e **`A3`**.
3. Vá em **Admin → Integrações** → clique em **Testar conexão** na Groq e confirme que retorna **`ok`** com os modelos ativos *(não pode aparecer "modo falso")*. Se já existia banco antigo sem chave, cole sua `GROQ_API_KEY` aqui e clique em **Salvar**.

---

### 6. Trocar as senhas privilegiadas (`admin`, `rh`, `tst`, `auditor`, `gestor*`)

Antes de liberar a porta `8000` na rede, troque a senha padrão `1234` de todas as contas privilegiadas (sem projetar o terminal na tela):

```bash
# Conferência prévia sem alterar o banco:
DB_HOST=127.0.0.1 uv run --locked --extra app python scripts/trocar_senhas_privilegiadas.py --dry-run

# Troca interativa:
DB_HOST=127.0.0.1 uv run --locked --extra app python scripts/trocar_senhas_privilegiadas.py
```

*(Sem `uv` no host: `cat scripts/trocar_senhas_privilegiadas.py | docker compose exec -T a0 uv run --no-sync python -`.)*

---

### 7. Conferir isolamento de portas (`0.0.0.0` vs `127.0.0.1`)

```bash
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
ss -ltnp | grep -E ':(5432|8000|8025|1025|8080|8101|8102|8103|3000|3001|9090)\b'
```

Confirme que **apenas `:8000` (`a0`)** aparece em `0.0.0.0` / `*`; todas as demais (`5432`, `8025`, `1025`, `8080`, `8103`, `3000`, `3001`, `9090`) devem estar presas em `127.0.0.1` ou sem publicação no host.

---

### 8. Abrir o Firewall na porta TCP `8000` e testar de outro dispositivo

Libere entrada na rede do roteador apenas para a porta `8000`:

```bash
# Ubuntu/Debian (ufw) — ajuste a sub-rede conforme o roteador (ex.: 192.168.0.0/16 ou 10.0.0.0/8):
sudo ufw allow proto tcp from 192.168.0.0/16 to any port 8000 comment "SinergIA2 A0 LAN"
sudo ufw status numbered
```
*(Se usar Fedora/RHEL com `firewalld`: `sudo firewall-cmd --add-port=8000/tcp`.)*

Teste de um **celular ou outro notebook** conectado ao mesmo Wi-Fi do roteador:

```bash
curl -fsS "http://<SEU_IP_LAN>:8000/saude"
```
Deve retornar `{"ok":true,"servico":"a0","banco":"ok"}`.

---

### 9. Extrair a **lista limpa de matrículas** do banco

Para a aula, não distribua cópias compartilhadas dos documentos genéricos produzidos pelo script offline. Cada participante entra com sua matrícula fictícia e baixa sua própria amostra em `http://<SEU_IP_LAN>:8000/amostras-teste`; o A0 gera o documento a partir do cadastro fictício da sessão, sem gravar o arquivo.

Extraia direto do seu banco apenas matrículas ativas fora de férias e sem afastamento em `public.hoje_sistema()`:

```bash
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

Distribua para a turma **uma matrícula exclusiva por pessoa** (da lista já validada em `docs/experimento_turma/MATRICULAS_TURMA.json` / fichas impressas ou da consulta acima, senha padrão `1234`), junto com o endereço do sistema `http://<SEU_IP_LAN>:8000` e o roteiro `docs/experimento_turma/ROTEIRO_TURMA.md`. O participante entra pelo sistema e abre `"Gerar atestado de teste"` (`/amostras-teste`) autenticado. O único QR dos dois slides leva ao formulário oficial.

---

## BLOCO B — DURANTE O TESTE

1. **Anote os horários exatos** de início e fim no fuso `America/Sao_Paulo` (ex.: `2026-12-11T16:40:00-03:00` até `2026-12-11T17:15:00-03:00`).
2. Se houver mais de 15 participantes, libere em **ondas cadenciadas** a cada 5 minutos para não saturar os `8.000 TPM` da chave gratuita Groq. Em caso de `429` pontual, a cascata (`120b ↔ 20b → qwen/qwen3.8-27b` → extrativo/HITL) absorve o salto automaticamente.
3. Reforce para todos: **usar apenas as matrículas fictícias e os 2 atestados sintéticos**, percorrendo as 6 etapas (incluindo o formulário curto da Etapa 6 ao final).
4. Acompanhe no seu navegador (`localhost` apenas):
   - **Tráfego do A0:** `http://localhost:8000/admin/trafego` e `/admin/saude`
   - **Grafana:** `http://localhost:3001`
   - **Langfuse:** `http://localhost:3000` *(usuário e senhas em `observabilidade/.env`)*

---

## BLOCO C — PÓS-TESTE (Coleta e Encerramento no Linux)

1. **Feche imediatamente o acesso LAN e o Firewall:**
   ```bash
   # ufw:
   sudo ufw delete allow proto tcp from 192.168.0.0/16 to any port 8000
   # ou firewalld:
   # sudo firewall-cmd --remove-port=8000/tcp
   ```
   Volte `A0_URL_PUBLICA=http://localhost:8000` no `.env` (só derrube os contêineres após rodar o Passo 2 abaixo, e **não** use `-v` para não apagar os dados do experimento).

2. **Extraia os registros do A2, salve o CSV da Etapa 6 e gere o consolidado:**
   Salve o CSV exportado do formulário da Etapa 6 em `scratch/pesquisa_etapa6.csv` e execute (substituindo os horários anotados no Bloco B):
   ```bash
   mkdir -p scratch
   docker cp sinergia2-agentes-a2-sinergia-1:/app/dados/interacoes.db scratch/a2_interacoes_aula.db

   DB_HOST=127.0.0.1 POSTGRES_USER=admin POSTGRES_PASSWORD=1234 DB_NOME=sinergia \
     uv run --locked --extra app python scripts/resumo_experimento_turma.py \
       --inicio "2026-12-11T16:40:00-03:00" \
       --fim "2026-12-11T17:30:00-03:00" \
       --a2-sqlite scratch/a2_interacoes_aula.db \
       --csv-pesquisa scratch/pesquisa_etapa6.csv \
       --ragas-saida scratch/ragas.jsonl \
       --resumo-json scratch/resumo_aula.json \
       --resumo-md scratch/resumo_aula.md
   ```
   *(Sem `uv` no host: copie `scratch/a2_interacoes_aula.db` e `scratch/pesquisa_etapa6.csv` para `/app/scratch/` ou monte `-v "$(pwd)":/work` dentro da rede `sinergia2-rede` com `DB_HOST=db`.)*

3. **Avaliação RAGAS offline (opcional) e fechamento:**
   - Se houver cota Groq restante após a aula, avalie `scratch/ragas.jsonl` (*Faithfulness*, *Answer Relevancy*, *Context Recall*) em execução offline separada sem impactar usuários.
   - Para consolidar no relatório final (`v4.3`), utilize **somente** estes arquivos de saída:
     - `scratch/resumo_aula.json`
     - `scratch/resumo_aula.md`
     - `scratch/ragas.jsonl`
     - `scratch/pesquisa_etapa6.csv`
   - **Nunca** compartilhe ou versione `.env`, `agentes_sim/.env`, `observabilidade/.env`, senhas rotacionadas ou dump bruto do banco.
