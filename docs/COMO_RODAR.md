# Como rodar o SinergIA 2

Passo a passo para quem nunca usou Docker. Copie e cole os comandos no terminal.

> ⚠️ Só desenvolvimento: todas as senhas são `1234` e todos os dados são fictícios.

## 1. Pré-requisitos

- Ubuntu (ou outro Linux) com **Docker Engine** e o plugin **compose** (`docker compose version` precisa responder).
- `make` e `git` (`sudo apt install make git`).
- 4 GB de RAM livres e as portas 5432, 8000, 8025, 1025, 8080, 8101 e 8103 livres. O console local do A2 usa 8112 por padrão.
- Para rodar os testes no computador: [uv](https://docs.astral.sh/uv/) (`curl -LsSf https://astral.sh/uv/install.sh | sh`).

## 2. Preparar o `.env`

```bash
cd <pasta-do-repositorio>
cp -n .env.example .env
cp -n agentes_sim/.env.example agentes_sim/.env
# opcional: colar GROQ_API_KEY=gsk_... no .env (sem chave, o LLM fica em modo falso: regras e menu)
# opcional: ajustar SINERGIA_USD_BRL=5.80 no .env para estimativa de custo LLM
# RAG_EXIGIR_APROVACAO=1 é o padrão seguro em agentes_sim/.env; para homologar as 4 bases PDF antes da demo sem desligar a flag, veja o passo 4.1 abaixo.
```

## 3. Subir o núcleo (banco, carga dos dados, A0, Mailpit, Adminer)

```bash
make up            # = docker compose up -d --build
make logs-init     # = docker compose logs -f db-init   (espere "carga concluída"; Ctrl+C para sair)
make status        # = docker compose ps                 (tudo "healthy"; o db-init aparece como "exited (0)")
```

A primeira vez demora alguns minutos (baixa as imagens e compila o CSS).

## 4. Subir os agentes

```bash
make a2-indice     # prepare o índice na primeira instalação
# opcional (demo local): registrar homologação formal das 4 bases PDF mantendo RAG_EXIGIR_APROVACAO=1
# Em produção, exige revisão prévia de conteúdo por revisor humano identificado (RH/TST/jurídico):
uv run python scripts/homologar_bases_a2.py --confirmar --responsavel "RH Demo"
make agentes       # A1-Sinergia, A2-Sinergia e A3 simulado
```

A imagem padrão do A2 (`Dockerfile.integracao` / `Dockerfile` com `A2_PRECARREGAR_EMBEDDINGS=1` para demonstração imediata sem *timeout* de *cold start*) pesa **~3,07 GB** por já embutir o modelo `paraphrase-multilingual-MiniLM-L12-v2`. O modelo é carregado no `lifespan` de inicialização antes de a porta HTTP aceitar tráfego — portanto, durante esse aquecimento o healthcheck do Docker aguarda até o servidor abrir e `/saude` responder HTTP `200`. Caso prefira reduzir a imagem para **~2,14 GB** e baixar os pesos apenas na primeira inicialização (persistidos no volume `a2_embeddings`), faça o build com:

```bash
docker compose --env-file .env --env-file agentes_sim/.env -f agentes_sim/docker-compose.yml build --build-arg A2_PRECARREGAR_EMBEDDINGS=0 a2-sinergia
```

Quanto à ordem de subida entre os projetos Compose: `docker-compose.yml` garante `a0` após `db` (`service_healthy`), `db-init` (`service_completed_successfully`) e `mailpit` (`service_healthy`); em seguida suba `make a2-indice` e `make agentes` (em que `a2-sinergia` usa `start_period: 120s`, `retries: 20` para o warm-up dos embeddings no `lifespan`); e, opcionalmente, `make obs-up` (com `grafana` após `prometheus` `service_healthy`). Para homologar as 4 bases diretamente no volume `a2_indice` dentro do Compose mantendo `RAG_EXIGIR_APROVACAO=1` (lembrando que em produção requer revisor humano identificado), execute:

```bash
docker compose --env-file .env --env-file agentes_sim/.env -f agentes_sim/docker-compose.yml run --rm --no-deps -v "$PWD/scripts:/scripts:ro" a2-console python /scripts/homologar_bases_a2.py --indice /app/indice_local/indice.json --responsavel "RH Demo" --confirmar
```

Os agentes se cadastram no A0 com o código de `agentes_sim/.env`. A primeira
ingestão pode baixar o modelo de embeddings (caso `A2_PRECARREGAR_EMBEDDINGS=0`). Para uma instalação que já usa
o A2 simulado, siga a [sequência de troca](estudo/GUIA_AGENTES_REAIS.md#troca-do-a2).

O A1-Sinergia usa as migrações `0008_a1_integracao.sql` e `0009_a1_vinculos_historicos.sql` (e `0011_comentario_resultado_a1.sql`) do banco do núcleo. Em
uma atualização, confirme que as migrações estão aplicadas antes de iniciar o
novo A1. O comando `make agentes` constrói a imagem e para o A1 simulado
antes de subir os agentes. Faça a troca depois de verificar se os casos pendentes do
simulador têm vínculo com o registro correspondente. O painel exigirá aprovação do novo cadastro de A1.

## 5. Aprovar os agentes

1. Abra <http://localhost:8000> e entre com **admin / 1234**.
2. Menu **Agentes**: clique em **Aprovar** no A1, no A2 e no A3.
3. Clique em **Testar conexão** em cada um (deve aparecer "Conexão ok").

## 6. Abrir os consoles dos agentes

- Para usar o A1-Sinergia diretamente, execute `make a1-console` e abra <http://localhost:8101>. O painel usa memória própria e dados de teste. Os testes da integração com o A0 ficam na página **Agentes**. O A3 simulado tem console em <http://localhost:8103>.
- A2 em <http://127.0.0.1:8112> após `make a2-console` no host Linux. Abra **Atendimento**. O console roda mesmo com o A0 desligado.

## 7. Primeiro teste

Siga o **roteiro 1** de [ROTEIRO_DE_TESTE.md](ROTEIRO_DE_TESTE.md): o funcionário `10002` registra uma ausência pelo
formulário. Acompanhe em **Tráfego entre agentes** (admin) e no Mailpit (<http://localhost:8025>).

## 8. Parar, reiniciar, começar do zero

```bash
make down            # para tudo (núcleo e agentes), mantém os dados
make up && make agentes   # sobe de novo
make reset           # para tudo e APAGA os volumes (banco, anexos, histórico dos agentes)
make restaurar-demo  # faz backup e recria os dados fictícios (mantém agentes aprovados e configurações)
```

Depois de `make reset`, os agentes precisam ser aprovados de novo (passo 5).

## 9. Problemas comuns

| Sintoma | O que fazer |
|---|---|
| `port is already allocated` | Outra coisa usa a porta. Veja com `sudo ss -ltnp \| grep 8000` e pare o programa (ou o SinergIA antigo: `docker stop $(docker ps -q --filter label=com.docker.compose.project=sinergia)`). |
| `db-init` falhou | `make logs-init` mostra o erro. Depois de corrigir: `make reset && make up`. |
| Agente "sem contato com o A0" | A rede `sinergia2-rede` só existe com o núcleo no ar: rode `make up` antes de `make agentes`. |
| Agente "aguardando aprovação" | Aprove no painel **Agentes** (admin). |
| "assistente indisponível" / menu em vez do LLM | Falta `GROQ_API_KEY` (modo falso) ou a chave/cota acabou. Configure em **Integrações** e clique **Testar conexão**. |
| E-mail não chega | Os e-mails ficam no Mailpit: <http://localhost:8025>. O funcionário precisa ter "painel e e-mail" em Meus dados. |
| Tarefa parada em "aguardando o A1…" | O agente está em **modo manual**: responda no console dele. |

## 10. Alvos do Makefile

| Alvo | Comando equivalente | Para quê |
|---|---|---|
| `make up` | `docker compose up -d --build` | Sobe o núcleo |
| `make agentes` | Compose dos agentes, com configuração do núcleo e dos agentes | Sobe A1-Sinergia, A2-Sinergia e A3 |
| `make a2-indice` | `docker compose -f agentes_sim/docker-compose.yml run --rm --build --no-deps a2-console python -m agente_a2 ingerir` | Prepara o índice local do A2 |
| `make a2-console` | `docker compose -f agentes_sim/docker-compose.yml run --rm --no-deps a2-console` | Abre o atendimento local do A2 |
| `make tudo` | `make up agentes` | Os dois |
| `make down` | `docker compose -f agentes_sim/docker-compose.yml --profile retorno-a1 --profile console-a1 --profile retorno-a2 --profile console-a2 down; docker compose down` | Para tudo |
| `make reset` | idem com `-v` | Para e apaga os volumes |
| `make status` | `docker compose ps` (núcleo e agentes) | Situação dos contêineres |
| `make logs` / `logs-init` / `logs-a0` | `docker compose logs -f [serviço]` | Logs |
| `make restaurar-demo` | `docker compose run --rm db-init python -m db_init.restaurar` | Backup + dados fictícios novos |
| `make contratos` | `uv run python -m sinergia_contratos.exportar` | JSON Schema em `docs/contratos/` |
| `make css` | `tailwindcss -i … -o …` | Compila o CSS fora do contêiner |
| `make lint` | `uv run ruff check .` | Lint e verificação de estilo (`ruff format --check .` no CI) |
| `make teste` | lint + todos abaixo | Tudo (núcleo e agentes no ar) |
| `make teste-unit` | `uv run pytest testes/unitarios` | Regras, roteamento, contrato, LLM simulado |
| `make teste-banco` | `uv run pytest testes/banco` | Papéis, triggers, grupo mínimo |
| `make teste-dados` | `uv run pytest testes/dados` | Contagens e padrões plantados |
| `make teste-agentes` | `uv run pytest testes/agentes` | Agente simulado |
| `make teste-integracao` | `uv run pytest testes/integracao` | A0 + agentes, permissões, painéis, chat do RH |
| `make teste-e2e` | `uv run pytest testes/e2e` | Roteiros 1–9 |
| `make teste-tela` | — | Opcional; não incluído (ver DECISOES) |
| `make obs-up` / `obs-down` / `obs-status` / `obs-logs` | Compose de `observabilidade/` | Sobe/para **só** a observabilidade (Langfuse, Prometheus, Grafana, cAdvisor) |
| `make obs-ligar` / `obs-desligar` | edita `observabilidade/.env.instrumentacao` e recria A0/agentes | Liga/desliga métricas e traces |
| `make tudo-obs` | `make up agentes obs-up obs-ligar` | Sistema completo com observabilidade |
| `make obs-verificar` / `teste-obs` | `observabilidade/verificar.sh` / pytest | Confere a observabilidade (guia: `tools-agent-ops.md`) |

## Endereços

| O quê | Endereço | Acesso |
|---|---|---|
| SinergIA | <http://localhost:8000> | admin, rh, gestor, tst, auditor ou matrícula (ex.: 10002) — senha `1234` |
| Consoles dos agentes | <http://127.0.0.1:8112>, <http://localhost:8103> | A2 local e A3 simulado. Teste o A1 pelo painel administrativo do A0. |
| Mailpit | <http://localhost:8025> | — |
| Adminer | <http://localhost:8080> | servidor `db`, usuário `admin`, senha `1234`, banco `sinergia` |
| API do A0 | <http://localhost:8000/docs> | — |
| Langfuse (opcional) | <http://localhost:3000> | `admin@sinergia2.local` + senha em `observabilidade/.env` |
| Grafana (opcional) | <http://localhost:3001> | `admin` + senha em `observabilidade/.env` |
| Prometheus (opcional) | <http://localhost:9090> | — |

## Modo LAN (teste presencial com a turma em roteador dedicado)

Para expor **apenas** o A0 (`:8000`) na rede local, mantenha `RAG_REESCRITA=0` (evita chamadas extras de reescrita e preserva a cota de `8.000 TPM` na Groq), rotacione as senhas privilegiadas e suba com os arquivos `-f ...lan.yml`:

```powershell
# 1. Rotacionar senhas de admin, rh, tst, auditor e gestor*
uv run python scripts/trocar_senhas_privilegiadas.py

# 2. Subir núcleo e agentes prendendo portas auxiliares em 127.0.0.1
docker compose -f docker-compose.yml -f docker-compose.lan.yml up -d
docker compose -f agentes_sim/docker-compose.yml -f agentes_sim/docker-compose.lan.yml up -d
```

Consulte [CHECKLIST_LAN.md](experimento_turma/CHECKLIST_LAN.md) e [ROTEIRO_TURMA.md](experimento_turma/ROTEIRO_TURMA.md) para o roteiro das 6 interações em sala, geração das amostras sintéticas (`scripts/gerar_atestados_sinteticos_turma.py`) e consolidação de médias + exportação RAGAS offline (`scripts/resumo_experimento_turma.py`).
