# Arquitetura geral

O A0 reúne o portal, a API REST, o grafo da conversa, a máquina de estados e a entrega de mensagens. PostgreSQL é o ponto de persistência compartilhado pelo núcleo. Cada simulador tem armazenamento próprio em SQLite e troca envelopes HTTP com o A0. Revisão de código estudada: `1e7a9b6`.

## Componentes e limites

```mermaid
flowchart LR
  P["Funcionário · RH · gestor · TST · auditor · administrador"]
  P -->|"HTML e parciais HTMX"| W["FastAPI e Jinja2"]
  subgraph A0["Processo A0"]
    W --> G["LangGraph do funcionário"]
    W --> C["Formulário e casos"]
    W --> R["Chat de dados do RH"]
    G --> D["Cliente HTTP dos agentes"]
    C --> D
    R --> D
    J["APScheduler"] --> D
    J --> E["Fila de entregas"]
    D --> C
    C --> E
    G --> L["Cliente LLM"]
    R --> L
  end
  D <-->|"sinergia/1"| A["A1 · A2 · A3"]
  A --> SQ[("SQLite por agente")]
  A0 --> PG[("PostgreSQL")]
  E -->|"SMTP"| M["Mailpit"]
  L -->|"Quando configurado"| X["Groq"]
  AD["Adminer"] -->|"SQL com papel informado pelo operador"| PG
```

O navegador recebe HTML renderizado no servidor. No chat, a página busca novas mensagens em `GET /chat/novas`. Os arquivos HTMX e Chart.js são servidos localmente, e os estilos Tailwind são compilados no build. O grafo é o motor da conversa do funcionário. O formulário de ausência e o chat do RH entram por serviços próprios e compartilham peças do A0, como o cliente de agentes.

Fontes: `servicos/a0/web/visual.py` (`pagina`), `servicos/a0/web/funcionario.py` (`chat_novas`, linhas 86–97, `chat_mensagem`, 99–129, e `registrar_ausencia`, 153–201), `servicos/a0/chat_rh/servico.py` (`responder`, 128–147), [frontend existente](../FRONTEND.md).

## Contêineres, rede e portas

```mermaid
flowchart TB
  H["Host Ubuntu"]
  subgraph N["sinergia2-rede · bridge"]
    subgraph P["Compose sinergia2"]
      DB["db:5432"]
      INIT["db-init · execução única"]
      A0["a0:8000"]
      MP["mailpit:1025 SMTP · :8025 web"]
      AD["adminer:8080"]
      DB -->|"healthy"| INIT
      INIT -->|"saída 0"| A0
      DB -->|"healthy"| A0
      MP -->|"healthy"| A0
      AD --> DB
    end
    subgraph S["Compose sinergia2-agentes"]
      A1["agente-a1:8101"]
      A2["agente-a2:8102"]
      A3["agente-a3:8103"]
    end
    A0 <--> A1
    A0 <--> A2
    A0 <--> A3
  end
  H -->|"127.0.0.1:5432"| DB
  H -->|"8000"| A0
  H -->|"1025 e 8025"| MP
  H -->|"8080"| AD
  H -->|"8101"| A1
  H -->|"8102"| A2
  H -->|"8103"| A3
```

Os números nas caixas são portas internas. Os números nos enlaces com o host são portas publicadas. Na inspeção, PostgreSQL estava restrito a `127.0.0.1:5432` e as demais portas publicadas escutavam nas interfaces IPv4 e IPv6. O alcance pela LAN depende também do firewall. A rede observada era `172.20.0.0/16`, com gateway `172.20.0.1`. Use os nomes de serviço no Docker. O endereço IP de cada contêiner pode mudar após recriação.

O núcleo declara a bridge `sinergia2-rede`. O Compose em `agentes_sim/` adere a essa rede como externa. Por isso, da perspectiva do A0, `agente-a1:8101` identifica o simulador na rede Docker. Do Ubuntu, `localhost:8101` identifica a porta publicada. Dentro de um contêiner, `localhost` identifica o próprio contêiner.

Fontes: `docker-compose.yml:13–90` e `agentes_sim/docker-compose.yml:5–40`. A sub-rede e os vínculos de porta acima são observações da Fase 0.

### Como cada processo começa

| Processo | Comando ou mecanismo | O que ocorre |
|---|---|---|
| PostgreSQL | Entrypoint da imagem `postgres:16` | Carrega o diretório persistente e passa a responder ao healthcheck com `pg_isready`. |
| `db-init` | `python -m db_init` | Prepara papéis, executa migrações, reaplica permissões e prepara os dados de demonstração. Encerra ao concluir. |
| A0 | `uvicorn a0.principal:app --host 0.0.0.0 --port 8000 --proxy-headers` | FastAPI registra rotas e arquivos estáticos. No lifespan, carrega a configuração, inicializa o grafo com um pool PostgreSQL e inicia o agendador se habilitado. |
| A1, A2 e A3 | `uvicorn agente_sim.servidor:app --host 0.0.0.0 --port ${PORTA}` | Cada instância seleciona a identidade por `AGENTE`. O lifespan inicia o laço de cadastro e sinal de vida. |
| Mailpit e Adminer | Processos das imagens declaradas | Mailpit recebe SMTP e exibe as mensagens capturadas. Adminer fornece uma interface web para conexão ao banco. |

Os Dockerfiles usam Python 3.12, instalam dependências com `uv sync --frozen` e transferem o CSS compilado para a imagem final. Cada imagem instala o extra correspondente do `pyproject.toml`. O build do A0 copia o repositório, e o dos simuladores copia o subconjunto que usam, incluindo ativos do frontend.

Fontes: `docker/app.Dockerfile:3–27`, `docker/agente_sim.Dockerfile:2–30`, `servicos/db_init/__main__.py` (`main`, a partir da linha 45), `servicos/a0/principal.py` (`ciclo`, 36–51), `servicos/a0/grafo/conversa.py` (`iniciar`, 360–372), `agentes_sim/agente_sim/servidor.py` (`laco_cadastro` e `ciclo`, 92–132).

### Volumes persistentes

```mermaid
flowchart LR
  DB["db"] ---|" /var/lib/postgresql/data "| D[("pg_dados")]
  A["a0"] ---|" /dados/arquivos "| F[("arquivos")]
  I["db-init"] ---|" /dados/arquivos "| F
  A ---|" /dados/backups "| B[("backups")]
  I ---|" /dados/backups "| B
  S["A1 · A2 · A3"] ---|" /dados "| V[("agentes_sim_dados")]
```

Os nomes acima são as chaves do Compose. No host, o Compose aplica os prefixos `sinergia2_` e `sinergia2-agentes_`. Os simuladores compartilham o volume de montagem e selecionam o banco local pela identidade. No núcleo, os metadados de anexos ficam no PostgreSQL e os bytes no volume de arquivos. O histórico de migrações e os checkpoints ficam no volume PostgreSQL.

Fontes: `docker-compose.yml:22–38,50,83–86`, `agentes_sim/docker-compose.yml:5–11,34–35`, `agentes_sim/agente_sim/armazem.py` (`Armazem`, a partir da linha 24), `servicos/a0/arquivos.py` (`salvar` e `servir`, a partir das linhas 23 e 43).

## Comunicação síncrona e assíncrona

```mermaid
sequenceDiagram
  participant N as Navegador
  participant O as A0
  participant P as PostgreSQL
  participant A as Agente
  N->>O: POST de chat ou formulário
  O->>P: Registra conversa ou caso e TAREFA
  O->>A: POST /tarefas
  alt RESULTADO síncrono
    A-->>O: HTTP 200 e RESULTADO
    O->>P: Registra e aplica o resultado
    O-->>N: Resposta da rota
  else Aceitação assíncrona
    A-->>O: HTTP 202
    O->>P: Grava espera e checkpoint quando o grafo se interrompe
    O-->>N: Confirma recebimento
    A->>O: POST /agentes/resultados
    O->>P: Correlaciona e aplica ou retoma a conversa
    N->>O: Consulta atualizações ou abre o painel
    O-->>N: Novas mensagens ou avisos
  end
```

O A0 usa HTTP síncrono para o despacho. O `202` indica aceitação e deixa o processamento posterior para o callback. A correlação usa o identificador da TAREFA. No chat, o A0 usa também o `thread_id` da conversa para retomar o LangGraph. A aplicação de um resultado pode gerar novos despachos e envio SMTP, executados em segundo plano conforme o caminho. O APScheduler cuida, entre outras funções, de entregas pendentes e tarefas vencidas.

Fontes: `servicos/a0/agentes/cliente.py` (`despachar`, 59–122), `servicos/a0/agentes/resultados.py` (`receber`, 26–57), `servicos/a0/grafo/conversa.py` (`aguardar_resultado`, 246–257, e `retomar_se_esperando`, 414–419), `servicos/a0/casos/processador.py` (`aplicar`, 113–164), `servicos/a0/agendador/jobs.py` (`job_entregas` e `job_assincronas`, 20–28).

### LLM e SMTP

Groq entra pelo cliente central `llm.py` para classificação de assunto, interpretação de perguntas do RH e decisões de exceção previstas. Sem chave, ou quando configurado para modo falso, o cliente retorna o controle para o fluxo de fallback. Uma falha do provedor tem tratamento próprio. Mailpit recebe o SMTP gerado pelo A0 e permite inspecionar os e-mails de demonstração no navegador.

Fontes: `servicos/a0/llm.py` (`estado`, 68–76, `_chamar`, 86–112, e classificadores, 115–140), `servicos/a0/entrega/email.py` (`config_smtp` e `enviar`, 14–31), `servicos/a0/entrega/servico.py` (`enfileirar`, 72–109, e `enviar_email`, a partir de 144).

## Topologia proposta para agentes reais

```mermaid
flowchart LR
  subgraph H["Host do núcleo"]
    A0["A0 · API e portal"]
    PG[("PostgreSQL · papéis por serviço")]
    A0 --> PG
  end
  subgraph LAN["Hosts dos agentes"]
    A1["Host A1 · recepção e validação"]
    A2["Host A2 · orientação e bem-estar"]
    A3["Host A3 · acompanhamento e alertas"]
  end
  A0 <-->|"HTTPS · tarefas, resultados e cadastro"| A1
  A0 <-->|"HTTPS · tarefas, resultados e cadastro"| A2
  A0 <-->|"HTTPS · tarefas, resultados e cadastro"| A3
  A1 -. "SQL/TLS · a1_recepcao" .-> PG
  A2 -. "SQL/TLS · a2_bem_estar" .-> PG
  A3 -. "SQL/TLS · a3_apoio" .-> PG
```

O A0 já registra host, porta, esquema e opções de verificação de certificado. Na topologia proposta, cada agente anuncia um endereço alcançável pelo A0, usa uma URL do A0 alcançável para sinal e callback e, se precisar gravar no banco, usa o próprio papel. Use acesso restrito aos hosts autorizados e valide o certificado do PostgreSQL. O vínculo atual com o loopback exige planejamento separado antes de permitir conexão SQL pela LAN. Os Dockerfiles atuais baixam o Tailwind para Linux x64. Um real em Raspberry Pi pode ser empacotado separadamente, com dependências compatíveis com a arquitetura dele.

Fontes: `servicos/a0/agentes/cadastro.py` (`editar`, linha 111, e `url_base`, linha 135), `servicos/a0/agentes/cliente.py` (`despachar`, 59–122), `db/migracoes/0005_configuracao.sql:26–52`, `db/permissoes.sql:44–61`, [orientações de arquitetura existentes](../ARQUITETURA.md).
