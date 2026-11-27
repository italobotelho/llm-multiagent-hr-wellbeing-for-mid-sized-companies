# Comunicação entre A0 e A2-sinergia

O A0 encaminha perguntas de bem-estar ao A2-sinergia por HTTP com JSON no contrato `sinergia/1`. O A2 consulta suas bases, devolve a resposta com fontes na mesma requisição e o A0 publica o resultado na conversa do usuário. O A2 também oferece um console próprio, que chama o motor local e funciona com o A0 desligado.

## Endereços, IPs e portas

Os projetos Compose `sinergia2` e `sinergia2-agentes` compartilham a bridge `sinergia2-rede`. O núcleo cria a rede e o Compose dos agentes a usa como rede externa. Dentro dela, o DNS do Docker resolve nomes de serviços como `a0` e `a2-sinergia`. Na inspeção de 26/11/2026, a sub-rede era `172.20.0.0/16`, com gateway `172.20.0.1`. Os IPs da tabela são um retrato dessa execução. Use os nomes de serviço na configuração para que uma recriação dos contêineres possa trocar seus IPs. [Documentação do Docker sobre redes bridge](https://docs.docker.com/engine/network/drivers/bridge/).

| Componente | Serviço e contêiner observado | IP ou endereço | Porta e alcance |
|---|---|---|---|
| A0 | `a0` em `sinergia2-a0-1` | `172.20.0.8` na bridge | TCP 8000 interno e publicado no host. O A2 usa `http://a0:8000`. O navegador local usa `http://localhost:8000/chat`. |
| API A2 | `a2-sinergia` em `sinergia2-agentes-a2-sinergia-1` | `172.20.0.2` na bridge | Escuta em `0.0.0.0:8102` dentro do contêiner. O A0 chama `http://a2-sinergia:8102`. O Compose declara `expose` e omite `ports`, deixando a API sem publicação no host. |
| Console A2 | `a2-console` em `sinergia2-a2-console-8102` | `127.0.0.1` do host Linux | Usa `network_mode: host` e escuta no loopback em TCP 8102. Abra `http://localhost:8102/atendimento`. O Compose usa 8112 quando não recebe `A2_CONSOLE_PORTA`. Na inspeção, a instância anterior em 8112 também estava aberta. |
| PostgreSQL do A0 | `db` em `sinergia2-db-1` | `172.20.0.6` na bridge | TCP 5432. O A0 usa `db:5432`. O mapeamento do núcleo fica em `127.0.0.1:5432` no host. |

A API e o console podem usar o número 8102 ao mesmo tempo porque a API escuta no espaço de rede do contêiner e o console escuta no loopback do host. Dentro do contêiner do A0, `localhost` aponta para o próprio A0. Em outro computador, aponta para aquele computador. `0.0.0.0` é um endereço de escuta em todas as interfaces do ambiente do processo. O cliente usa um IP ou um nome DNS alcançável. O A2 simulado da instalação anterior está parado e o perfil `retorno-a2` conserva sua definição. [Compose do núcleo](../../docker-compose.yml) · [Compose dos agentes](../../agentes_sim/docker-compose.yml).

## Cadastro, aprovação e sinal de vida

1. O A2 lê `A0_URL` e `CODIGO_REGISTRO` do ambiente do serviço, fornecido pelo Compose a partir de `agentes_sim/.env`. Envia `POST /agentes/registrar` com o código, seu cartão e o endereço anunciado. O cartão identifica `A2`, declara `simulado: false`, transporte `REST`, protocolo `sinergia/1` e ação `a2.responder`. Na configuração local, o endereço anunciado tem esquema `http`, host `a2-sinergia` e porta `8102`.
2. O A0 valida o código, grava o cadastro em `configuracao.agente` no PostgreSQL, cifra o token gerado e responde com a situação `AGUARDANDO_APROVACAO` e o token. O A2 guarda o token em `/app/dados/api_a0.sqlite3`. Um novo cadastro para a identidade A2 substitui o destino e o token anteriores. A aprovação no painel habilita o despacho normal.
3. O A2 envia `POST /agentes/A2/sinal` periodicamente com `Authorization: Bearer <token>`. O corpo informa versão, modo e pendências. O A0 atualiza `ultimo_sinal` e responde com a situação vigente. O intervalo normal deste A2 é de cerca de 60 segundos. Depois de reiniciar, o agente reaproveita o token do SQLite. Se o sinal indicar token rejeitado, o agente descarta o token local e tenta recadastrar quando tem código disponível. [API do A2](../../agentes_sim/agente_sim/modelos/A2-sinergia/src/agente_a2/api_a0.py) · [Cadastro no A0](../../servicos/a0/agentes/cadastro.py) · [Rotas do A0](../../servicos/a0/api/agentes.py).

## Da pergunta ao resultado

```mermaid
sequenceDiagram
    actor U as Usuário
    participant A0 as A0 a0:8000
    participant A2 as API a2-sinergia:8102
    participant RAG as Motor e índice do A2
    A2->>A0: POST /agentes/registrar
    A0-->>A2: Situação e token
    Note over A0: Aprovação no painel
    A2->>A0: POST /agentes/A2/sinal com Bearer
    U->>A0: Pergunta no chat
    A0->>A2: POST /tarefas com Bearer e TAREFA
    A2->>RAG: a2.responder com pergunta e contexto
    RAG-->>A2: Resposta e fontes
    A2-->>A0: HTTP 200 com RESULTADO
    A0-->>U: Mensagem e fontes na conversa
```

O A0 classifica a mensagem e, quando a rota aponta para o A2, monta a ação `a2.responder`. Usa esquema, host, porta e token do cadastro para enviar `POST /tarefas`. A comunicação usa **TCP**, **HTTP** no ambiente local, **JSON** como formato, **Bearer** para autenticar as chamadas e **`sinergia/1`** para definir o significado e a estrutura dos dados. HTTPS pode proteger o mesmo tráfego com TLS em uma instalação remota. O token Bearer só autentica a requisição e precisa de TLS para viajar cifrado fora de um enlace privado controlado.

| Campo | TAREFA do A0 | RESULTADO do A2 |
|---|---|---|
| `protocolo`, `tipo` | `sinergia/1`, `TAREFA` | `sinergia/1`, `RESULTADO` |
| `origem`, `destino`, `acao` | `A0`, `A2`, `a2.responder` | `A2`, `A0`, mesma ação |
| `id_mensagem`, `em_resposta_a` | UUID da tarefa | UUID do resultado e UUID da tarefa em `em_resposta_a` |
| `correlacao` | Identificadores de caso, thread e tarefa quando disponíveis | A mesma correlação |
| Conteúdo | `contexto` com perfil, horário e ID de colaborador quando aplicável. `payload` com pergunta, intenção e outros detalhes do fluxo. | `status`, `saidas` com destinatário, texto e fontes, além de `payload`, `decisao` e `erro` quando aplicáveis. |

O A2 compara o Bearer, valida o envelope e chama o motor. O motor busca nos documentos indexados e monta a resposta fundamentada. Sem chave de LLM, pode responder em modo extrativo usando as bases. A API adapta as fontes ao formato exibido no A0. O A0 valida o envelope retornado e o UUID de correlação, registra o tráfego e publica a saída na conversa. [Grafo da conversa](../../servicos/a0/grafo/conversa.py) · [Cliente de despacho](../../servicos/a0/agentes/cliente.py) · [Contrato completo e exemplos](PROTOCOLO_AGENTES.md).

| Situação | Comportamento |
|---|---|
| HTTP 200 com `OK` ou `PRECISA_HUMANO` | O A0 recebe um resultado de negócio e processa as saídas e o encaminhamento cabível. |
| HTTP 200 com `ERRO` | A requisição HTTP concluiu. A ação falhou no domínio. Lembretes e recomendações devolvem `ACAO_NAO_IMPLEMENTADA`. |
| HTTP 401, 409 ou 422 | Respectivamente, Bearer inválido ou ausente, mesmo UUID com conteúdo diferente, ou envelope ou ação inválida. |
| Timeout ou falha de transporte | O cliente do A0 pode repetir a chamada com o mesmo UUID. O timeout e o número de tentativas ficam no cadastro. |
| Reenvio idêntico | A API mantém resultados persistidos por 24 horas e devolve o resultado gravado quando encontra a mesma tarefa. Resultados marcados como reprocessáveis ficam fora desse cache. |
| Processamento assíncrono | O contrato geral do A0 admite HTTP 202 e callback por `POST /agentes/resultados`. O A2-sinergia responde de forma síncrona e entrega o resultado em HTTP 200. |

O console local atende `POST /api/chat` com token de sessão próprio e chama o motor no mesmo processo. Ele usa o índice e o armazenamento dos volumes Docker. O console valida loopback, Host e origem, e usa `X-A2-Token` para as rotas de API protegidas. O token do console tem finalidade diferente do Bearer que liga A0 e A2. [Console A2](../../agentes_sim/agente_sim/modelos/A2-sinergia/README.md#contêiner-e-chat-próprio).

## A2A, MCP, gRPC e CRM

| Opção | O que resolve | Vantagem e custo para o SinergIA |
|---|---|---|
| **`sinergia/1` em HTTP e JSON** | Despacho entre componentes conhecidos e catálogo de ações de domínio. | Encaixa no cadastro, nos perfis, nos eventos e no tráfego do A0. É fácil de inspecionar. Um cliente externo precisa entender o contrato e as regras do SinergIA. [Protocolo dos agentes](PROTOCOLO_AGENTES.md). |
| **A2A (Agent2Agent)** | Interoperabilidade entre agentes independentes. Define Agent Card, mensagens, tarefas, estados e capacidades como streaming quando anunciado. Tem bindings para JSON-RPC, gRPC e HTTP+JSON. | Permite integrar agentes de ecossistemas diferentes. Exige mapear autenticação, habilidades, estados, correlação, fontes e erros para o domínio local. O cartão em `/cartao` tem função semelhante à do Agent Card e formato próprio. [Especificação A2A](https://a2a-protocol.org/latest/specification/) · [Bindings do A2A](https://a2a-protocol.org/latest/topics/custom-protocol-bindings/). |
| **MCP (Model Context Protocol)** | Permite que um host de IA descubra e use ferramentas, recursos e prompts de servidores MCP. Usa JSON-RPC com transportes como stdio e Streamable HTTP. | Pode expor uma busca nas bases do A2 para outros clientes de IA. Para usá-lo no fluxo A0–A2, seria preciso decidir como preservar cadastro, aprovação, correlação e regras de publicação. [Arquitetura MCP](https://modelcontextprotocol.io/docs/learn/architecture). |
| **gRPC** | Chamadas tipadas de serviço com geração de código, normalmente com Protocol Buffers, e suporte a streaming. | Pode ser útil entre serviços de linguagens diferentes ou com tráfego intenso. Trocar a API atual exige definir tipos, integrar cliente e servidor e adaptar observabilidade e proxies. O ganho de latência deve ser medido porque a busca e a geração também compõem o tempo de resposta. [Introdução ao gRPC](https://grpc.io/docs/what-is-grpc/introduction/). |
| **CRM (Customer Relationship Management)** | Sistema para organizar relacionamentos, interações e processos de atendimento. | Um CRM pode receber um encaminhamento humano aprovado ou fornecer contexto por sua API. A conexão A0–A2 continua usando um contrato de comunicação próprio ou um padrão como A2A. Integrar um CRM exige mapear registros, permissões e quais dados podem circular. [Definição de CRM](https://www.salesforce.com/crm/what-is-crm/). |

Para mover o A2 para outra máquina, manter `sinergia/1` exige somente mudanças de rede, TLS e cadastro. Se surgir uma necessidade de interoperabilidade com agentes externos, um adaptador A2A pode traduzir mensagens e tarefas nas bordas enquanto o A0 continua usando as ações atuais. MCP faz sentido para publicar uma capacidade como ferramenta, por exemplo uma consulta às bases. Um CRM faz sentido quando existe um fluxo de atendimento para integrar.

## A0 e A2 em computadores diferentes

A bridge Docker de cada host é local. Criar uma rede com o mesmo nome nas duas máquinas não faz os aliases Docker atravessarem a LAN. É preciso prover endereços alcançáveis **nos dois sentidos**, com DNS privado ou IPs estáveis em rede roteada ou VPN. O fluxo síncrono exige que o A0 alcance a API do A2. Cadastro e heartbeat exigem que o A2 alcance o A0. [Redes bridge do Docker](https://docs.docker.com/engine/network/drivers/bridge/) · [Manual de conexões do projeto](MANUAL_CONEXOES.md).

### Exemplo com HTTPS em rede privada

| Origem | Destino de exemplo | Tráfego |
|---|---|---|
| A2 na máquina B | `https://a0.interno.example:443` | Cadastro e sinal enviados ao A0. O proxy na máquina A encaminha para o A0 na porta interna 8000. |
| A0 na máquina A | `https://a2.interno.example:443` | Saúde, cartão e tarefas do A2. O proxy na máquina B encaminha para a API na porta interna 8102. |
| Navegador na máquina B | `http://127.0.0.1:8102/atendimento` | Console local independente. Para acesso administrativo da máquina A, um túnel SSH pode encaminhar uma porta local ao loopback de B e manter as proteções do console. |

Na máquina B, reúna a imagem, as bases e os volumes equivalentes aos de índice, cache de embeddings e dados. Para continuidade do cadastro, copie o estado SQLite com o agente parado e conserve a identidade no A0. Os três volumes são montados em `/app/indice_local`, `/app/cache_embeddings` e `/app/dados`. O A2 com índice local e sem repositório PostgreSQL configurado consegue responder perguntas das bases sem abrir a porta 5432 entre as máquinas. Se uma função usar o repositório SQL, trate a conexão ao banco como dependência separada, com conta e privilégios próprios. [Configuração do A2](../../agentes_sim/agente_sim/modelos/A2-sinergia/src/agente_a2/config.py).

Configure `A0_URL=https://a0.interno.example:443`, `A2_HOST_PUBLICO=a2.interno.example`, `A2_PORTA_PUBLICA=443` e `A2_ESQUEMA_PUBLICO=https`. Mantenha o processo da API do A2 em `A2_HOST_API=0.0.0.0` e `A2_PORTA_API=8102` dentro do contêiner. O proxy precisa alcançar essa porta na bridge da máquina B ou por um mapeamento local planejado. Faça o equivalente para o proxy do A0 na máquina A. Os proxies devem encaminhar os métodos, corpos e o cabeçalho `Authorization`. Restrinja o acesso da API à rede privada e aos clientes previstos. Use certificados correspondentes aos nomes DNS e instale a confiança da CA nos clientes de ambos os lados. No A0, mantenha a verificação de certificado habilitada. Se for usar o campo de CA privada do cadastro do A0, o caminho precisa existir **dentro** do contêiner A0. [Cliente de despacho do A0](../../servicos/a0/agentes/cliente.py) · [Configuração da API A2](../../agentes_sim/agente_sim/modelos/A2-sinergia/src/agente_a2/api_a0.py).

No Compose atual, `A2_HOST_PUBLICO` e `A2_PORTA_PUBLICA` estão definidos em `environment`, que tem precedência sobre `env_file`. Para a máquina B, use um Compose próprio ou um arquivo de override. Por exemplo, se B não hospeda o núcleo, o Compose do A2 deve criar sua bridge local ou usar uma rede existente compartilhada com o proxy de B. Este trecho mostra a configuração de publicação do endereço no cadastro e deve ser combinado com essa definição de rede.

```yaml
services:
  a2-sinergia:
    environment:
      A0_URL: https://a0.interno.example:443
      A2_HOST_PUBLICO: a2.interno.example
      A2_PORTA_PUBLICA: "443"
      A2_ESQUEMA_PUBLICO: https
```

As variáveis de endereço anunciado são lidas no cadastro. Se o A2 mudar de máquina com o mesmo token, atualize o esquema, o host e a porta no painel **Agentes** do A0 e alinhe as variáveis do A2 para um cadastro futuro. Se optar por um novo cadastro, drene tarefas, pare a instância anterior, use um código válido para A2 e aprove o novo registro. Execute uma instância da API por identidade. Em caso de retorno, reponha o endereço anterior ou recadastre e aprove a instância de retorno conforme o estado dos tokens. [Procedimento de troca e retorno](GUIA_AGENTES_REAIS.md#troca-do-a2).

## Conferência operacional

Os comandos abaixo consultam metadados de rede e rotas de saúde e cartão. Use o painel **Tráfego entre agentes** para localizar `a2.responder` com destino `A2`, modo `SINCRONO` e estado `RESPONDIDA`. Para investigar uma falha, comece pela origem real da chamada. Execute as sondas a partir do A0 para testar o caminho do despacho, e confira `ultimo_sinal` no painel para verificar o caminho de volta.

```bash
docker compose ps
docker compose -f agentes_sim/docker-compose.yml --profile retorno-a2 ps --all
docker network inspect sinergia2-rede \
  --format '{{range .Containers}}{{println .Name .IPv4Address}}{{end}}'
docker compose exec -T a0 curl -fsS http://a2-sinergia:8102/saude
docker compose exec -T a0 curl -fsS http://a2-sinergia:8102/cartao
curl -fsS -o /dev/null http://localhost:8102/atendimento
```

Em laboratório, valide a topologia remota com um cadastro e um heartbeat em um sentido, e com saúde, cartão e uma pergunta com fontes no outro. Compare o UUID da tarefa com `em_resposta_a` e confira no chat o texto e as fontes registrados no resultado. As sondas locais confirmam alcance e identidade. O tráfego e a mensagem publicada confirmam o percurso completo.
