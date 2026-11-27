# SinergIA 2 — Arquitetura de comunicação e hardware

Versão 1. Configuração do repositório e portas observadas em 27/11/2026. O portal principal fica em **http://localhost:8000**. O painel independente do A1-Sinergia fica em **http://localhost:8101**.

## 1. Host e implantação Docker

O ambiente observado roda em um único host Linux x86-64 com Docker Engine e Docker Compose. O host tem processador Intel Core i7-1355U, 12 CPUs lógicas, 15 GiB de RAM visíveis ao sistema e uma partição NVMe de aproximadamente 456 GiB onde está o checkout. Esses números descrevem o host observado. O repositório não estabelece requisitos mínimos de hardware. Os Compose não configuram GPU nem limites de CPU e RAM por serviço. PostgreSQL, OCR do A1, geração de embeddings do A2, contêineres e builds compartilham os recursos do host.

| Projeto | Serviços | Rede |
| --- | --- | --- |
| `sinergia2` | `a0`, `db`, `db-init`, `mailpit`, `adminer` | Cria e usa a bridge `sinergia2-rede`. |
| `sinergia2-agentes` | `a1-sinergia`, `a2-sinergia`, `agente-a3` | Usa `sinergia2-rede` como rede externa ao projeto. |
| `sinergia2-agentes`, perfil `console-a1` | `a1-console` | Usa a bridge padrão do projeto e publica a porta no loopback do host. |
| `sinergia2-agentes`, perfil `console-a2` | `a2-console` | Usa `network_mode: host` no Linux. O processo escuta diretamente no loopback. |

Na bridge compartilhada, o DNS do Docker resolve nomes como `a0`, `db`, `a1-sinergia` e `mailpit`. `localhost` dentro de um contêiner identifica o próprio contêiner. Uma porta interna declarada por `expose` fica acessível pela rede Docker. A publicação em `ports` vincula uma porta do host à porta interna. Os consoles podem usar o mesmo número das APIs integradas porque operam em endereços ou espaços de rede distintos.

`db-init` aguarda o PostgreSQL, aplica migrações e permissões e prepara a carga fictícia quando necessário. O A0 aguarda o banco saudável, a inicialização concluída e o Mailpit saudável. O serviço `db-init` termina após executar essas tarefas.

Fontes [Compose do núcleo](docker-compose.yml) · [Compose dos agentes](agentes_sim/docker-compose.yml) · [Makefile](Makefile).

## 2. Mapa de portas e servidores

Todas as conexões da tabela usam TCP. Endereços como `a0:8000` são nomes internos da rede Docker.

| Serviço | Endereço interno ou escuta | Acesso pelo host | Protocolo e finalidade |
| --- | --- | --- | --- |
| A0 | `a0:8000` | `http://localhost:8000`, porta publicada nas interfaces do host | HTTP. Portal, administração, API dos agentes e download autorizado de anexos. Uvicorn serve o FastAPI. |
| PostgreSQL do núcleo | `db:5432` | `127.0.0.1:5432` | Protocolo PostgreSQL. Persistência do núcleo e do A1 integrado. |
| A1-Sinergia integrado | `a1-sinergia:8101` | Via A0 | HTTP/REST com JSON. Uvicorn e FastAPI. |
| Painel próprio do A1 | `a1-console:8101` na bridge do projeto | `http://localhost:8101`, vinculado a `127.0.0.1` | HTTP e WebSocket do Streamlit. Conversa e avaliação de arquivos com repositório em memória por padrão. |
| A2-Sinergia integrado | `a2-sinergia:8102` | Via A0 | HTTP/REST com JSON. API do agente com consulta à base de conhecimento. |
| Console próprio do A2 | Escuta no loopback do host | `http://127.0.0.1:8112` por padrão, configurável por `A2_CONSOLE_PORTA` | HTTP. Interface local servida por Uvicorn e FastAPI. |
| A3 simulado | `agente-a3:8103` | `http://localhost:8103`, porta publicada nas interfaces do host | HTTP/REST com JSON para o A0 e interface HTML do simulador. |
| Mailpit, SMTP | `mailpit:1025` | TCP `1025`, publicado nas interfaces do host | SMTP de desenvolvimento. O A0 entrega mensagens ao coletor. |
| Mailpit, interface | `mailpit:8025` | `http://localhost:8025`, porta publicada nas interfaces do host | HTTP. Visualização das mensagens capturadas. |
| Adminer | `adminer:8080` | `http://localhost:8080`, porta publicada nas interfaces do host | HTTP na interface web e protocolo PostgreSQL na ligação com `db:5432`. |

Na configuração observada, havia também uma instância local do console A2 em `127.0.0.1:8102`, além da porta padrão `8112`. Essa escuta do host pertence ao console. O A0 usa a API integrada em `a2-sinergia:8102` na bridge. Havia ainda um PostgreSQL separado na porta `5434`, fora dos Compose do núcleo e dos agentes. O Mailpit declara `1110/tcp` na imagem. A porta está sem publicação no host e o fluxo de e-mail do A0 usa SMTP em `1025`.

Os perfis de retorno `retorno-a1` e `retorno-a2` publicam os simuladores nas portas `8101` e `8102` do host. Para usá-los, a porta correspondente precisa estar livre. A troca também exige coordenar o cadastro no A0, pois cada identidade lógica tem um destino por vez.

Fontes [Compose do núcleo](docker-compose.yml) · [Compose dos agentes](agentes_sim/docker-compose.yml) · [imagem do A0](docker/app.Dockerfile) · [imagem do A1 e do painel](agentes_sim/agente_sim/modelos/A1-sinergia/Dockerfile.integracao) · [servidor do console A2](agentes_sim/agente_sim/modelos/A2-sinergia/src/agente_a2/web/app.py).

## 3. Topologia e caminhos de comunicação

```mermaid
flowchart LR
    Portal["Navegador do portal"] -->|"HTTP TCP 8000"| A0["A0 · a0:8000"]
    Local["Navegador no host"] -->|"HTTP e WebSocket TCP 8101"| P1["Painel A1 · memória própria"]
    Local -->|"HTTP TCP 8112"| P2["Console A2 · loopback"]
    subgraph Bridge["Bridge Docker sinergia2-rede"]
      A0 <-->|"REST JSON"| A1["A1 · a1-sinergia:8101"]
      A0 <-->|"REST JSON"| A2["A2 · a2-sinergia:8102"]
      A0 <-->|"REST JSON"| A3["A3 · agente-a3:8103"]
      A0 -->|"PostgreSQL"| DB["db:5432"]
      A1 -->|"PostgreSQL"| DB
      A0 -->|"SMTP"| MP["mailpit:1025"]
      AD["Adminer"] -->|"PostgreSQL"| DB
    end
```

### Navegador, portal e administração

O A0 serve páginas HTML com FastAPI, Jinja2 e HTMX. O navegador usa HTTP para login, navegação, formulários e envio de arquivos. O chat do portal e o painel de tráfego consultam atualizações por HTTP periódico com HTMX. O portal usa cookie de sessão, autorização por perfil e proteção CSRF nas operações aplicáveis. As páginas administrativas de agentes usam o mesmo servidor web.

O painel Streamlit do A1 é uma aplicação local separada. O modo padrão chama o A1 dentro do processo e mantém o repositório de teste em memória. A API autônoma FastAPI do A1 usa `GET /health` e `POST /executar` quando executada separadamente. O processo Streamlit na porta `8101` serve o painel. Já o serviço de integração do A1 oferece `GET /saude`, `GET /cartao` e `POST /tarefas` na bridge.

Fontes [servidor e rotas do A0](servicos/a0/principal.py) · [autenticação do portal](servicos/a0/autenticacao/) · [atualização do chat](servicos/a0/templates/parciais/chat_sentinela.html) · [A1 autônomo e integrado](agentes_sim/agente_sim/modelos/A1-sinergia/README.md).

### Protocolo A0 ↔ agentes

1. O agente envia `POST /agentes/registrar` ao A0 com código de registro, cartão e endereço alcançável. O A0 devolve o token do agente e o cadastro segue para aprovação administrativa.
2. O agente envia `POST /agentes/{agente}/sinal` com Bearer. O A0 consulta `GET /saude` e `GET /cartao` no teste de conexão.
3. O A0 classifica a intenção, escolhe uma ação do catálogo e envia `POST /tarefas` com Bearer e JSON no envelope `sinergia/1`. A1 atende atestados, A2 atende os assuntos de orientação e A3 executa tarefas de acompanhamento e alertas.
4. Na resposta síncrona, o agente devolve HTTP 200 com um `RESULTADO` correlacionado pelo UUID em `em_resposta_a`. O protocolo também admite HTTP 202 e, depois, `POST /agentes/resultados` com Bearer no A0. O A3 simulado pode usar esse caminho em modo manual. O A0 distingue falha HTTP de um resultado recebido com `status=ERRO`.

Os agentes se comunicam pelo A0 nos fluxos do sistema. Por exemplo, um evento de atestado recebido do A1 pode gerar outra tarefa, agora do A0 para o A3. O monitor administrativo mostra os despachos e resultados. Uma tarefa marcada como teste pelo painel fica no tráfego e segue o modo de teste do agente.

Fontes [protocolo detalhado](docs/estudo/PROTOCOLO_AGENTES.md) · [cliente REST do A0](servicos/a0/agentes/cliente.py) · [rotas dos agentes](servicos/a0/api/agentes.py) · [reações a eventos](servicos/a0/casos/eventos.py).

### Anexos e registros de atestado

O navegador envia o original ao A0 em multipart. O A0 guarda os bytes no volume de arquivos, registra os metadados no PostgreSQL e vincula o arquivo ao caso. A tarefa para o A1 traz MIME, SHA-256 e uma URL interna temporária assinada. O A1 faz um GET ao A0, verifica o tamanho e o hash, roda OCR sobre a cópia temporária e a remove ao concluir. O prazo padrão do link é 15 minutos.

O A1 integrado grava os registros de atestado em `afastamento` com o papel `a1_recepcao`. O A0 aplica a resposta ao caso e à fila. O RH abre o original pelo portal do A0, com autorização e auditoria. A decisão do RH e a baixa física voltam ao A1 pelo mesmo protocolo e referenciam o atestado vinculado.

Fontes [armazenamento de arquivos](servicos/a0/arquivos.py) · [download assinado](servicos/a0/api/agentes.py) · [fila e acesso do RH](servicos/a0/web/rh_fila.py) · [migração do A1](db/migracoes/0008_a1_integracao.sql).

### Banco, armazenamento, e-mail e serviços opcionais

| Componente | Fluxo ou persistência |
| --- | --- |
| PostgreSQL | A0, A1 integrado, inicialização e Adminer usam conexões SQL por TCP. O núcleo guarda casos, tráfego, cadastro e demais registros. O volume `pg_dados` guarda os dados do servidor. |
| Volumes do A0 | `arquivos` mantém os originais. `backups` é o destino configurado para backups do núcleo. |
| Estado dos agentes | `a1_cadastro` preserva o cadastro do A1. O A2 usa volumes próprios para estado local, índice e cache de embeddings. O A3 simulado usa o volume `agentes_sim_dados`. |
| E-mail | O A0 abre uma conexão SMTP com o host e a porta configurados. No ambiente padrão, Mailpit captura as mensagens e as exibe na interface web. |
| Serviços externos opcionais | A0 e A2 podem acionar Groq por HTTPS se configurados. Download de modelos de embeddings e dependências também pode precisar de HTTPS durante a preparação do ambiente. O A1 integrado usa OCR e interpretação local por padrão. O A1 standalone tem opções próprias para LLM e consulta de CID. |
| RAG do A2 | O modo local consulta o índice e os arquivos disponíveis no próprio serviço. A configuração opcional de `pgvector` usa uma conexão PostgreSQL ao destino configurado pelo A2. |

O Compose padrão serve HTTP diretamente e não inclui proxy reverso nem terminação HTTPS. O cadastro de agentes no A0 admite HTTPS com opções de verificação de certificado. Uma porta publicada em todas as interfaces pode ser alcançada pela LAN se o firewall e o roteamento permitirem. As publicações em `127.0.0.1` são de acesso local. Bearer e links assinados controlam acesso no nível da aplicação. HTTPS protege o transporte quando configurado.

Fontes [envio SMTP](servicos/a0/entrega/email.py) · [configuração comum](pacotes/sinergia_comum/config.py) · [A2 e RAG](agentes_sim/agente_sim/modelos/A2-sinergia/README.md) · [A1 autônomo](agentes_sim/agente_sim/modelos/A1-sinergia/README.md).

## 4. Conferir a instalação

Da raiz do repositório, estes comandos consultam o estado e os endereços públicos sem alterar os serviços.

```bash
make status
docker ps --format '{{.Names}} {{.Status}} {{.Ports}}'
docker network ls --filter name=sinergia2
curl -fsS http://127.0.0.1:8000/saude
curl -fsS http://127.0.0.1:8101/_stcore/health
```

Use a tela **Administração → Agentes** no portal para testar as conexões internas do A0 com os agentes. Para obter o painel local do A1 quando ele estiver parado, use `make a1-console`. O procedimento de instalação e os perfis do Compose estão no [guia de execução](docs/COMO_RODAR.md). O [guia de desenvolvimento](docs/estudo/GUIA_DESENVOLVIMENTO.md) descreve o laboratório separado do ambiente ativo.
