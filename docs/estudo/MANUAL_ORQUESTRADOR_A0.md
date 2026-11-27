# Manual do orquestrador A0

Referência de código: `1e7a9b6`. Este manual acompanha o processamento de ponta a ponta. Use o [mapa de funções](MAPA_FUNCOES.md) para localizar símbolos e o [dicionário do banco](DICIONARIO_BANCO.md) para conferir colunas, chaves e permissões.

## 1. Inicialização

1. O Compose inicia o A0 depois que PostgreSQL e Mailpit passam pelos healthchecks e `db-init` termina com sucesso. A imagem inicia `uvicorn a0.principal:app --host 0.0.0.0 --port 8000 --proxy-headers`.
2. `principal.py` cria a aplicação FastAPI, monta `/static`, adiciona o middleware de sessão e os tratadores de exceção. Registra a API de agentes, as rotas de login e os roteadores web devolvidos por `rotas_registradas()`. `GET /saude` executa `SELECT 1` e indica erro de banco com HTTP 503.
3. O lifespan `ciclo` lê a configuração, inicializa o LangGraph e, se `AGENDADOR_ATIVO` estiver habilitado, inicia o APScheduler. No encerramento, para o agendador e fecha o pool do grafo.
4. Há duas formas de acesso ao PostgreSQL no processo. O SQL de negócio usa SQLAlchemy Core e o engine por papel `a0_orquestrador`. O checkpoint usa psycopg e `PostgresSaver`, com pool próprio e `search_path=langgraph`.

Referências: `docker-compose.yml:42–57`, `docker/app.Dockerfile:27`, `servicos/a0/principal.py` (`ciclo`, 36–51, `Sessao.dispatch`, 59–72, `saude`, 112–119, registro de rotas, 122–125), `servicos/a0/web/__init__.py` (`rotas_registradas`, a partir de 8), `pacotes/sinergia_comum/config.py` (`Config`, 18–53, `carregar`, a partir de 57), `servicos/a0/bd.py` (`engine`, 16–18), `servicos/a0/grafo/conversa.py` (`iniciar` e `encerrar`, 360–377).

## 2. Entrada e roteamento

### Sessão, anexos e dados de entrada

O middleware lê o cookie de sessão nas rotas web. O banco mantém o hash do identificador, expiração e vínculo com usuário ativo. `exigir` confere o perfil e, quando aplicável, conclui a entrada apenas após troca de senha e aviso de privacidade. Nos POSTs web protegidos, a dependência `csrf` confere token de formulário ou cabeçalho. Os endpoints de agentes têm validação própria de código ou Bearer.

`POST /chat/mensagem` lê o formulário, limita o texto a 2.000 caracteres, interpreta botão e campos de confirmação e, se houver anexo, o entrega a `arquivos.salvar`. A função aceita o tipo MIME informado para JPG, PNG, WEBP ou PDF, verifica tamanho e conteúdo vazio, grava bytes em caminho gerado no volume e cadastra SHA-256 e metadados em `orquestracao.arquivo`. O fluxo mostrado usa o MIME declarado na requisição. Os links de download para agentes têm assinatura e validade de 15 minutos.

O nó `proteger` mascara padrões de CPF e senha no texto processado, e `mensagens.publicar` também aplica a proteção ao conteúdo antes do INSERT. A chamada ao LLM reaplica a proteção à mensagem de usuário enviada ao provedor. O estado do grafo inclui `entrada`, recebida antes de `proteger`, além de campos estruturados. O mascaramento do conteúdo da mensagem não implica que todos os campos de entrada e checkpoint tenham sido mascarados.

Referências: `servicos/a0/autenticacao/sessao.py` (`criar`, 17–24, `carregar`, 27–43), `servicos/a0/autenticacao/permissoes.py` (`exigir` e `csrf`, 34–62), `servicos/a0/web/funcionario.py` (`chat_mensagem`, 99–128), `servicos/a0/arquivos.py` (`salvar`, 23–40), `servicos/a0/api/agentes.py` (`link_arquivo` e `baixar_arquivo`, 59–74), `servicos/a0/grafo/conversa.py` (`proteger`, 71–82, `conversar`, 393–401), `servicos/a0/grafo/mensagens.py` (`publicar`, 36–44), `servicos/a0/llm.py` (`_chamar`, 86–112).

### Precedência e seleção da ação

1. `no_classificar` trata os botões especiais, como confirmar atestado e aceitar a abertura de conversa com o RH. Um chip de assunto A2 registra uma escolha para a próxima mensagem. Na mensagem seguinte, a escolha prevalece sobre a classificação normal, com exceção de mensagem classificada como sensível ou enviada com anexo.
2. No caminho normal, `classificar` dá precedência ao anexo, consulta botão de assunto quando informado e procura palavras-chave. `assuntos.normalizar` remove acentos e pontuação, usa minúsculas e compacta espaços. `por_palavra` percorre assuntos ativos por `ordem,id_assunto`, com limites de palavra. O primeiro assunto compatível vence. Assim, a ordem resolve sobreposição de termos.
3. Sem correspondência e com texto disponível, o modelo rápido classifica entre os assuntos ativos. A classificação precisa apontar para um assunto ativo e atingir confiança de pelo menos 0,5. Texto vazio, ausência de chave, integração desligada ou modo falso levam ao menu nesse caminho. Uma falha do provedor leva a uma resposta de indisponibilidade com o menu.
4. `_tipo` transforma a intenção em ramo. `ATESTADO` e confirmação seguem para o A1. `abrir_ou_carregar_caso` escolhe `a1.conversar`, `a1.processar_documento` ou `a1.confirmar`. Intenções com prefixo `F` seguem para `preparar_a2`, que chama `a2.responder` e separa subtipo, como em `F5:avaria`. `responder_a0` trata menu, fora de escopo, RH e acolhimento sensível. Em mensagem sensível, pode abrir conversa humana de prioridade alta, avisar o RH e escalar casos em acompanhamento.
5. Embora o cadastro de assuntos tenha `agente_destino` e `acao_destino`, o despacho deste grafo é determinado pelos ramos e ações do código. Para cadastrar uma nova variação do A2, defina assunto, palavras-chave, ordem e intenção compatível. Um destino ou protocolo novo exige alteração no ramo que o executa.

Exemplo: se dois assuntos ativos contêm “benefício”, confira primeiro a ordem e depois o `rastro` do chat. Ao testar com o painel, lembre-se de que `testar_roteamento` usa o classificador. Para estudar a escolha efetiva do agente após um botão ou anexo, percorra também `no_classificar` e os nós que montam a ação.

Referências: `servicos/a0/roteamento/assuntos.py` (`normalizar`, `recarregar`, `_padrao` e `por_palavra`, 20–71), `servicos/a0/roteamento/classificar.py` (`Rota` e `classificar`, 17–62), `servicos/a0/grafo/conversa.py` (`_tipo` e `no_classificar`, 88–118, `responder_a0`, 125–177, `abrir_ou_carregar_caso` e `preparar_a2`, 180–222), `servicos/a0/web/admin.py` (`_lista_assuntos`, 170–173, `salvar_assunto`, 176–204, `testar_roteamento`, a partir de 234).

### Groq e chat do RH

`llm.config()` lê `configuracao.integracao` e decifra a chave, quando configurada. A integração pode ser inicializada pela carga de configuração. `estado()` seleciona modo falso se o ambiente o forçar, a chave estiver ausente ou a integração estiver desligada. `_chamar` usa saída estruturada por JSON Schema, modelos Pydantic, até duas repetições no SDK e timeout configurável. Registra modelo, latência, consumo de tokens quando disponível e erros no log e em memória. Os prompts de assunto, intenção RH e exceção ficam em funções distintas.

O chat de dados do RH usa `POST /rh/chat/mensagem`, conversa do tipo `RH` e um serviço próprio. Depois de mascarar o texto, classifica por palavras e, se necessário, pelo LLM. Consulta de dados vai para `a3.consultar_dados`, alertas para `a3.consultar_alertas`, e normas para `a2.responder` com perfil RH. O SQL retornado pelo A3 é mostrado como dado do resultado. Baixar um original ou fechar uma conversa exige confirmação explícita na conversa de origem. O status da proposta é gravado em `mensagem.dados`; a checagem e a gravação estão em operações separadas, de modo que a proteção demonstrada no fluxo sequencial não equivale a uma trava distribuída contra confirmações concorrentes.

Referências: `servicos/a0/llm.py` (`config`, `estado`, `_chamar`, `classificar_assunto`, `classificar_intencao_rh`, `decidir_excecao`, 56–140), `servicos/a0/web/rh_chat.py` (`mensagem`, `executar`, `cancelar`, 50–66), `servicos/a0/chat_rh/servico.py` (`intencao`, 37–52, `publicar_resultado`, 65–83, `responder` e `executar`, 128–186).

## 3. LangGraph

O estado `Estado` agrupa identidade, entrada, classificação, dados do caso, ação, payload, resultado e rastro. A cada mensagem, `receber` reinicia os campos da execução, enquanto `pendente_rh` e `assunto_escolhido` podem passar à mensagem seguinte. Cada nó devolve um dicionário com os campos que atualiza. `construir` registra os nós abaixo e compila `StateGraph(Estado)`.

O diagrama foi gerado com `a0.grafo.conversa.diagrama()` no contêiner instalado, sem iniciar o lifespan. As linhas tracejadas representam arestas condicionais.

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	receber(receber)
	proteger(proteger)
	classificar(classificar)
	responder_a0(responder_a0)
	abrir_ou_carregar_caso(abrir_ou_carregar_caso)
	preparar_a2(preparar_a2)
	despachar(despachar)
	aguardar_resultado(aguardar_resultado)
	aplicar_resultado(aplicar_resultado)
	tratar_eventos(tratar_eventos)
	enfileirar_entrega(enfileirar_entrega)
	__end__([<p>__end__</p>]):::last
	__start__ --> receber;
	abrir_ou_carregar_caso -.-> despachar;
	abrir_ou_carregar_caso -.-> responder_a0;
	aguardar_resultado -.-> __end__;
	aguardar_resultado -.-> aplicar_resultado;
	aplicar_resultado --> tratar_eventos;
	classificar -.-> abrir_ou_carregar_caso;
	classificar -.-> preparar_a2;
	classificar -.-> responder_a0;
	despachar -.-> __end__;
	despachar -.-> aguardar_resultado;
	despachar -.-> aplicar_resultado;
	preparar_a2 --> despachar;
	proteger --> classificar;
	receber --> proteger;
	tratar_eventos --> enfileirar_entrega;
	enfileirar_entrega --> __end__;
	responder_a0 --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

```

| Nó | Implementação em `servicos/a0/grafo/conversa.py` | Efeito |
|---|---|---|
| `receber` | `receber`, 63–68 | Extrai texto e reinicia campos da execução. |
| `proteger` | `proteger`, 71–82 | Mascara texto e publica a entrada ou o anexo na conversa. |
| `classificar` | `no_classificar`, 97–118 | Produz tipo de rota e justificativa. |
| `responder_a0` | `responder_a0`, 125–177 | Responde localmente, podendo abrir conversa humana. |
| `abrir_ou_carregar_caso` | `abrir_ou_carregar_caso`, 180–214 | Seleciona ou cria caso de chat e monta ação do A1. |
| `preparar_a2` | `preparar_a2`, 217–222 | Monta pergunta, intenção, subtipo e perfil para o A2. |
| `despachar` | `despachar`, 225–243 | Chama cliente HTTP e grava indicação de espera ou de indisponibilidade. |
| `aguardar_resultado` | `aguardar_resultado`, 246–257 | Interrompe. Na retomada, conclui a mensagem de espera e entrega resultado ou expiração ao fluxo. |
| `aplicar_resultado` | `aplicar_resultado`, 280–286 | Aplica a resposta no processador e publica a parte de chat. |
| `tratar_eventos` | `tratar_eventos`, 289–298 | Complementa a experiência no chat com menu ou proposta de RH. As reações operacionais já foram tratadas pelo processador. |
| `enfileirar_entrega` | `enfileirar_entrega`, 301–308 | Acrescenta ao rastro da última resposta as ações seguintes. As entregas já foram gravadas ao aplicar o resultado. |

As funções `depois_de_classificar`, `depois_de_abrir`, `depois_de_despachar` e `depois_de_aguardar` (312–334) escolhem os destinos das arestas. Após despacho, `RESPONDIDA` segue para aplicar, `AGUARDANDO` segue para interromper, e os demais caminhos encerram a execução.

### Checkpoint e retomada

`mensagens.nova_conversa` cria um `thread_id` para a conversa. `conversar` passa esse valor em `configurable.thread_id` ao invocar o grafo. `PostgresSaver.setup()` prepara as tabelas no schema `langgraph`. O checkpoint mantém o estado necessário à continuidade, enquanto `orquestracao.mensagem` mantém o histórico exibido na interface. O `thread_id` é o vínculo lógico entre essas duas estruturas.

Ao aceitar HTTP 202, o grafo chama `interrupt` com o identificador da tarefa e o nome do agente. O callback valida o resultado e tenta retomar somente se a thread ainda estiver esperando pelo mesmo identificador. `Command(resume=resultado)` entrega o valor ao nó interrompido. Se a conversa avançou, o A0 aplica a resposta fora do grafo e a publica na conversa correspondente. O chat RH também usa esse caminho para resultado assíncrono. Sem `thread_id`, como no formulário de ausência, o processador aplica diretamente ao caso. Na expiração, o job pode retomar com um marcador de prazo vencido ou publicar aviso pelo caminho alternativo.

As travas por thread ficam no processo A0. Ao avaliar mais de um worker, confira coordenação concorrente, agendadores duplicados e janelas de falha. O checkpoint pode sobreviver ao processo, mas efeitos SQL, disparos HTTP e SMTP têm seus próprios pontos de confirmação.

Referências: `servicos/a0/grafo/mensagens.py` (`nova_conversa`, 22–29), `servicos/a0/grafo/conversa.py` (`Estado`, 39–59, `construir`, 337–356, `iniciar`, 360–372, `_trava` a `avisar_expirada`, 384–450), `servicos/a0/casos/processador.py` (`resultado_assincrono` e `tarefa_expirada`, a partir de 229).

## 4. Comunicação com os agentes

### Cadastro, aprovação e sinal

O agente apresenta `codigo_registro`, `cartao` e endereço em `POST /agentes/registrar`. O A0 valida A1/A2/A3, esquema HTTP ou HTTPS, host e porta, e consulta o hash do código, seu escopo, uso e expiração. O cadastro bloqueia a linha do agente durante a atualização, gera um token, persiste o token cifrado, grava cartão e endereço, e coloca a situação como `AGUARDANDO_APROVACAO`. A aprovação administrativa grava quem aprovou e quando. O recadastro renova o token e exige nova aprovação. A desativação impede novo cadastro até intervenção administrativa.

O cartão contém identidade, versão e capacidades anunciadas. O simulador oferece `GET /cartao` e usa sua função `cartao` para montar os dados no cadastro. `POST /agentes/{agente}/sinal` usa Bearer e atualiza `ultimo_sinal`, versão e dados operacionais do cartão. A visão `configuracao.vw_agente` calcula `online` pelo último sinal nos 150 segundos anteriores. Observe aprovação, sinal e resposta HTTP separadamente. O cliente decide despacho por existência e aprovação do cadastro, com exceção da tarefa de teste do painel. Uma falha de rede é detectada na tentativa de conexão.

Referências: `servicos/a0/agentes/cadastro.py` (`_codigo_valido`, `registrar`, `agente_do_token`, `sinal`, `aprovar` e `desativar`, 31–98, `gerar_codigo`, 120–128), `servicos/a0/api/agentes.py` (`registrar` e `sinal`, 25–39), `agentes_sim/agente_sim/servidor.py` (`cartao`, 53–55, e `ver_cartao`, 211–212), `db/migracoes/0005_configuracao.sql:53–57`.

### TAREFA, respostas e repetição

`cliente.despachar` recebe ação, contexto, payload e correlações opcionais. O catálogo seleciona destino. `nova_tarefa` constrói o envelope Pydantic e gera o UUID da mensagem. O cliente grava a TAREFA em `orquestracao.tarefa_agente`, chama `POST /tarefas` com Bearer e usa verificação TLS conforme a configuração do agente. Cada repetição por falha de transporte mantém o mesmo `id_mensagem`. Os padrões da configuração do banco são timeout HTTP de 60 s, duas repetições e prazo assíncrono de 120 min. O cabeçalho de teste e a thread `teste:...` identificam o fluxo de teste do painel. O teste pode deixar registro de tráfego e é excluído da aplicação a casos.

| Resposta | Comportamento implementado |
|---|---|
| **200** | Valida `Resultado` e exige `em_resposta_a` igual ao UUID da TAREFA. Grava status `RESPONDIDA`, modo síncrono, duração e resultado. O chamador aplica o envelope. O status do envelope, como `ERRO`, é distinto do status de transporte. |
| **202** | Grava `AGUARDANDO`, modo assíncrono e `expira_em`. O modo manual pode vir no corpo. Aguarda callback, com possível interrupção do grafo. |
| Outro status HTTP ou JSON inválido | Grava `ERRO` e diagnóstico. A repetição implementada no cliente cobre exceções de transporte. |
| Falha de transporte após as tentativas | Grava `ERRO`. No chat, o A0 publica mensagem de indisponibilidade. No formulário, o caso já gravado continua disponível. |
| Callback autenticado | Valida esquema, origem declarada, destinatário da tarefa e correlação. Bloqueia a linha por `em_resposta_a` durante o registro. Callback repetido com o mesmo identificador de RESULTADO recebe confirmação de repetição. Outro identificador para tarefa já respondida recebe HTTP 409. |
| Prazo vencido | O job muda tarefas `AGUARDANDO` vencidas para `EXPIRADA` e notifica. Um callback posterior pode ser aceito e gravado com indicação de atraso. |

No caminho HTTP 200, as checagens explícitas do cliente são o esquema e a correlação. O callback acrescenta as verificações de identidade autenticada e destino. O UUID do RESULTADO é distinto do UUID da TAREFA, que aparece em `em_resposta_a`. Na repetição de uma mesma tarefa, um agente real deve reconhecer o UUID recebido e evitar repetir seus efeitos de domínio.

Referências: `servicos/a0/agentes/cliente.py` (`_registrar`, `_atualizar`, `despachar`, 45–122), `pacotes/sinergia_contratos/envelope.py` (`Tarefa`, 96, `Resultado`, 111, e `nova_tarefa`, 132), `servicos/a0/api/agentes.py` (`receber_resultado`, 42–56), `servicos/a0/agentes/resultados.py` (`receber` e `expirar_vencidas`, 26–69), `db/migracoes/0005_configuracao.sql:26–52`.

## 5. Casos, estados e eventos

`estados.abrir` insere um caso com identidade gerada pelo PostgreSQL e usa `RETURNING id_caso`. Grava a transição inicial para `NOVO` na mesma transação do chamador. O chat reaproveita caso `NOVO` ou `RECEBIDO` da mesma conversa, conforme o fluxo. O formulário cria caso próprio, grava os campos informados, publica a TAREFA do A1 e redireciona para os atestados. O A0 consolida dados extraídos, prazos e divergências em `orquestracao.caso`. O identificador de atestado recebido do agente e o identificador interno de caso têm papéis diferentes.

A tabela abaixo reproduz `TRANSICOES`. `mover` lê o estado com `FOR UPDATE`. Uma proposta para o mesmo estado retorna sucesso sem nova linha. Para uma proposta diferente, registra ator, motivo, uso de LLM e aceite em `caso_transicao`. Uma transição proibida mantém o estado e fica registrada como recusada. O histórico do caso pode ser lido pelo RH e pelo funcionário nas telas correspondentes.

| De | Para | Ator |
|---|---|---|
| Início | `NOVO` | A0 |
| `NOVO` | `RECEBIDO`, `VALIDADO`, `EM_VALIDACAO_RH` | A1 |
| `RECEBIDO` | `NOVO`, `VALIDADO`, `EM_VALIDACAO_RH` | A1 |
| `RECEBIDO` | `ESCALADO` | AGENDADOR |
| `EM_VALIDACAO_RH` | `VALIDADO`, `NOVO`, `ENCERRADO` | A1, após decisão do RH |
| `VALIDADO` | `SEM_PENDENCIAS`, `DIVERGENCIA` | A3 |
| `SEM_PENDENCIAS` | `EM_ACOMPANHAMENTO` | A0 |
| `DIVERGENCIA` | `ESCALADO` | A0 |
| `ESCALADO` | `EM_ACOMPANHAMENTO` | RH |
| `EM_ACOMPANHAMENTO` | `ESCALADO` | A0 |
| `EM_ACOMPANHAMENTO` | `ENCERRADO` | AGENDADOR |

| Evento | Reação |
|---|---|
| `atestado.registrado` | `a3.abrir_acompanhamento`; se validado, também `a3.verificar_caso`. |
| `atestado.em_validacao_rh` | Aviso na fila RH e `a3.avisar_evento` para comunicar análise. |
| `atestado.decisao_rh` | `a3.avisar_evento` e, quando validado, `a3.verificar_caso`. |
| `atestado.invalido` | Reação interna `manter_novo`. |
| `atestado.baixa_registrada` | Reação interna que registra a baixa no caso. |
| `solicitacao_epi.aberta` | Aviso ao TST. |
| `prazo_legal` | Escala ao RH e ao TST. |
| `alerta.sem_resposta` | Reescala ao RH. |
| `mensagem_rh.nova` | `a3.avisar_evento` para comunicar nova mensagem. |

**Exemplo do formulário sem divergência.** `registrar_ausencia` abre o caso e chama `a1.registrar_formulario`. Com A1 e A3 em modo automático no cenário esperado, o A1 propõe `VALIDADO` e emite `atestado.registrado`. A tabela de reações chama `a3.abrir_acompanhamento` e `a3.verificar_caso`. Se o A3 propuser `SEM_PENDENCIAS`, o A0 move o caso para `EM_ACOMPANHAMENTO`. Se propuser `DIVERGENCIA`, o A0 escala e grava a decisão, abrindo conversa humana para o RH. Nesse ramo, o LLM pode redigir a justificativa. O destino da regra continua sendo o escalonamento.

**Participação do RH.** Em `EM_VALIDACAO_RH`, o RH pode validar, validar acrescentando referência, pedir correção ou rejeitar. A rota registra a decisão, chama `a1.aplicar_decisao_rh` e aplica o RESULTADO se vier imediatamente. O RH também pode registrar baixa física via A1 e retomar o acompanhamento em caso escalado. Logs de acesso e históricos administrativos têm trilhas próprias.

Referências: `servicos/a0/casos/estados.py` (`TRANSICOES`, `permitida`, `mover`, `abrir`, 15–73), `servicos/a0/casos/eventos.py` (`EVENTOS` e `reacoes`, 72–101), `servicos/a0/casos/processador.py` (`_atualizar_caso`, 36–61, `regras_de_entrada`, 91–109, e `executar_reacoes`, 167–181), `servicos/a0/web/funcionario.py` (`registrar_ausencia`, 154–201), `servicos/a0/web/rh_fila.py` (`decidir`, 98–128), `servicos/a0/web/rh.py` (`baixa_original`, 87–102, `retomar`, 106–112).

## 6. Persistência, transações e recuperação

O A0 usa SQL textual parametrizado com `sqlalchemy.text()`. Quando há conexão explícita, os helpers participam da mesma transação. Chamadas sem conexão abrem e encerram sua própria transação. Entradas JSON são serializadas no Python e gravadas normalmente com `CAST(... AS jsonb)`.

| Operação | Entrada e função | Leituras e escritas | Limite transacional |
|---|---|---|---|
| Login e sessão | Credencial e cookie em `autenticacao/rotas.py` (`entrar`, 43–77) e `autenticacao/sessao.py` (`criar`, 17–24, e `carregar`, 27–43) | Lê usuário, registra acesso e cria sessão com hash. Carregamento junta sessão, usuário e setores autorizados. | O login usa os helpers do A0. A sessão tem vencimento e pode ser encerrada. |
| Conversa e mensagem | Usuário, tipo, conteúdo, dados e rastro em `grafo/mensagens.py` (`conversa_ativa`, `nova_conversa`, `publicar`, 16–44) | Lê ou cria `conversa`, grava `mensagem` com JSON e atualiza a data da conversa. | Nova conversa desativa a anterior e insere a nova na mesma transação. Publicação com `con` fornecida compartilha transação. |
| Anexo | Upload em `arquivos.py` (`salvar`, 23–40) | Grava bytes no volume e metadados em `arquivo`. | Arquivo e linha SQL têm confirmações independentes. |
| Abertura e estado | Colaborador, origem, estado e ator em `casos/estados.py` (`mover`, 45–59, e `abrir`, 62–73) | `INSERT ... RETURNING` em `caso`, `INSERT` em `caso_transicao`, `SELECT ... FOR UPDATE` e `UPDATE` no caso ao mover. | As operações usam a conexão do chamador. |
| Despacho | Ação, contexto, caso/thread em `agentes/cliente.py` (`despachar`, 59–122) | Lê agente e token, insere TAREFA e atualiza status, duração e resultado em `tarefa_agente`. | Registro antes de HTTP. Atualizações posteriores ocorrem separadamente do HTTP. |
| Callback | Identidade autenticada e envelope em `agentes/resultados.py` (`receber`, 26–57) | Bloqueia `tarefa_agente` por UUID, grava resultado e duração. | A transação do registro fecha antes de retomar ou aplicar. |
| Aplicação | Tarefa e resultado em `casos/processador.py` (`aplicar`, 113–164) | Marca `aplicada_em`, lê e atualiza caso, registra transições, decisões e conversas humanas quando cabível, cria entregas e executa reações internas. | A marca tem transação própria. As atualizações de domínio usam uma transação explícita. SMTP e novos despachos são acionados depois. |
| Entrega | Saída, origem e destinatário em `entrega/servico.py` (`enfileirar`, 72–109, `enviar_email`, 144–172) | Lê usuário, colaborador e dados de jornada/ausência. Insere em `entrega` com `ON CONFLICT DO NOTHING`. Atualiza status e tentativas de envio. | A inserção pode compor a transação de aplicação. A confirmação SMTP e o UPDATE posterior são efeitos separados. |
| Checkpoints | Estado e `thread_id` em `grafo/conversa.py` (`iniciar`, 360–372, e `conversar`, 393–401) | `PostgresSaver` lê e grava em `langgraph`. | Pool e transações da biblioteca separados do SQL de domínio. |
| Auditoria | Ator, objeto, ação e detalhes em `auditoria.py` (`acesso` e `historico`) | Insere em `log_acesso` e `configuracao.historico`. | Quando fornecida, usa a conexão da operação. Restrições de auditoria ficam no banco. |

Os caminhos da tabela são relativos a `servicos/a0/`. O vínculo do caso com tarefas e entregas é `id_caso`; a conversa usa `id_conversa`, e `thread_id` aponta logicamente para o checkpoint. O campo `dados.id_tarefa` de uma mensagem de espera contém o UUID da TAREFA. As reações a eventos são derivadas do JSON do RESULTADO e podem deixar novos registros de tarefa, entrega, decisão ou transição. Use essas estruturas para rastrear o que aconteceu.

### Falhas e limites de recuperação

- Distinga `status` da tarefa, `resultado.status`, `aplicada_em`, últimas transições do caso e entregas. Um RESULTADO gravado confirma o recebimento pelo A0. A aplicação e as ações em segundo plano têm etapas próprias.
- Há uma janela entre a gravação de `aplicada_em` e a conclusão da transação de domínio. Em um ensaio com falha injetada após a marca, a segunda chamada a `aplicar` retornou `ja_aplicado` e não repetiu a operação. O ensaio substituiu a persistência no processo, sem escrever no PostgreSQL. No callback, um reenvio idêntico para uma tarefa já respondida encerra antes do processador. Diante de incidente, investigue pelo identificador em modo somente leitura antes de qualquer reprocessamento.
- O teste em memória com o grafo compilado cobriu o caminho de espera e retomada com dependências simuladas. O comportamento real de recuperação de processo com PostgreSQL e a concorrência de callbacks exigem ensaios específicos. A partida atual prepara o checkpointer e o agendador. O job de expiração consulta tarefas em `AGUARDANDO`, e não é um reprocessador de resultados respondidos.
- Entregas têm deduplicação por origem, canal e destinatário no banco. O envio SMTP pode ocorrer antes de a atualização de status ser confirmada. Ao investigar duplicação, compare o registro SMTP com `entrega.tentativas` e `enviada_em`.

Referências: `servicos/a0/bd.py` (`transacao`, `linhas`, `linha`, `valor` e `executar`, 22–49), `servicos/a0/casos/processador.py` (`aplicar`, 113–164), `servicos/a0/agentes/resultados.py` (`receber`, 35–57, e `expirar_vencidas`, 60–69), `servicos/a0/entrega/servico.py` (`enviar_email`, 144–172).

## 7. Entrega e agendamento

`destinatarios` resolve pessoa ativa ou perfil autorizado. `processador.aplicar` destina ao chat mensagens que correspondem à pessoa ou ao perfil da conversa, conforme os canais sugeridos. Fora desse caminho, `enfileirar` cria entrega de painel e, quando sugerido e permitido, uma segunda de e-mail. Para e-mail, exige preferência `PAINEL_EMAIL`, endereço confirmado e saída sem marca sensível. A entrega obrigatória do protocolo de acompanhamento fica imediatamente no painel.

Avisos e lembretes sem vínculo a caso e sem obrigatoriedade podem aguardar por afastamento, férias ou jornada. `agendar_para` informado pelo agente também entra no cálculo. Uma fila de painel vencida passa de `ENFILEIRADA` a `ENTREGUE`. E-mail passa a `ENVIADA` se o SMTP confirmar, ou a `ERRO` com próxima tentativa em dois minutos. O job tenta até o limite configurado e o erro ao alcançar o limite gera aviso ao RH. `LIDA` é registrado por rota autorizada ou link de leitura. O Mailpit recebe as mensagens SMTP de demonstração e permite verificar texto, destinatário e horário no navegador.

| Job | Cadência inicial documentada | Efeito |
|---|---|---|
| `entregas` | 1 min | Libera painel e processa e-mails vencidos. |
| `assincronas` | 1 min | Expira tarefas e notifica os fluxos que aguardavam. |
| `confirmacoes` | 1 h | Lembra a conferência após 24 h e escala após 72 h por padrão. Também encerra acompanhamento no retorno. |
| `rotina_a3` | 07:00 | Envia `a3.rotina_diaria` quando habilitado. |
| `lembretes_pausa` | 15 min | Envia `a2.gerar_lembretes` quando habilitado. |
| `recomendacao` | Dia 1, 09:00 | Envia `a2.recomendar_beneficios` quando habilitado. |
| `limpeza` | 03:00 | Limpa sessões vencidas e verificações de contato antigas. |

O agendador usa `BackgroundScheduler` e o fuso de São Paulo. Lê `configuracao.job` e aceita somente jobs conhecidos no dicionário `JOBS`. O painel pode salvar a programação e executar manualmente. `executar` usa trava local por nome e grava o último resultado. Na configuração do APScheduler, `max_instances=1`, `coalesce=True` e tolerância de atraso de 300 segundos valem por instância.

Referências: `servicos/a0/entrega/servico.py` (`destinatarios`, `motivo_espera`, `enfileirar`, 28–109, `enviar_email`, `entregar_pendentes`, `marcar_lida`, 144–191), `servicos/a0/entrega/email.py` (`config_smtp` e `enviar`, 14–31), `servicos/a0/agendador/agenda.py` (`executar`, `reprogramar` e `iniciar`, 30–76), `servicos/a0/agendador/jobs.py` (`JOBS`, 96–97), [documentação original dos defaults](../A0.md#agendador-agendador).

## 8. Guia de modificações

| Mudança | Onde começar | O que verificar |
|---|---|---|
| Palavras-chave, assunto e ordem | `servicos/a0/web/admin.py` (`salvar_assunto`, 177–204) e `servicos/a0/roteamento/assuntos.py` (`por_palavra`, 65–72). Para defaults, veja `servicos/dados_ficticios/configuracao_inicial.py`. | Conflitos de palavras, assunto inativo, escolha por menu, anexo e cache. |
| Seleção de agentes e ações | `servicos/a0/grafo/conversa.py` (`_tipo`, `abrir_ou_carregar_caso`, `preparar_a2`, 88–94 e 180–222), entradas diretas do formulário/RH e `pacotes/sinergia_contratos/catalogo.py` (`ACOES`). | A intenção seleciona o ramo. O catálogo resolve o destino da ação. Confirme payload, adesão do agente e ações disparadas por evento. |
| Prompts | `servicos/a0/llm.py` (`classificar_assunto`, `classificar_intencao_rh`, `decidir_excecao`, 115–140). | Saída estruturada, limite de confiança, modo falso e falha da Groq. |
| Estado ou evento | `servicos/a0/casos/estados.py` (`TRANSICOES`, 15–34), `servicos/a0/casos/eventos.py` (`EVENTOS`, 72–91), catálogo de contratos e restrições do banco. | Ator, estados existentes, regras de entrada, reação, templates e histórico. Uma restrição SQL nova requer migração nova. |
| Comunicação e retry | `servicos/a0/agentes/cliente.py` (`despachar`, 59–122), `servicos/a0/agentes/resultados.py` (`receber`, 26–57) e modelos do contrato. | Repetição da mesma TAREFA, resposta tardia, correlação, TLS, idempotência e prazos. |
| Notificações | `servicos/a0/entrega/servico.py` (`motivo_espera`, 51–69, e `enfileirar`, 72–109), `servicos/a0/modelos_mensagem.py` e templates. | Preferência, horário, sensibilidade, repetição de origem e status. |
| Frontend | `servicos/a0/web/visual.py` (`pagina` e `parcial`), roteadores em `servicos/a0/web/`, templates e estáticos indicados no [dicionário de arquivos](DICIONARIO_ARQUIVOS.md). | Perfis, CSRF, parciais HTMX, contexto Jinja2, responsividade e rebuild do CSS. |
| Novo job | `servicos/a0/agendador/jobs.py` (`JOBS`, 96–97), `servicos/a0/agendador/agenda.py` (`reprogramar`, 50–61) e provisionamento da linha em `configuracao.job`. | Cadastro do nome e gatilho, trava, fuso, execução manual e persistência do último resultado. |
| Quarta identidade de agente | Catálogo, envelopes Pydantic, `servicos/a0/agentes/cadastro.py` (`registrar`, 37–44), painel e restrições SQL de identidade/destino. | O protocolo e o banco delimitam A1–A3 e REST. Inventarie também papéis de banco, APIs, schemas exportados, fixtures e geração inicial antes de propor a extensão. |

Para estudar com testes existentes, comece por `testes/unitarios/test_regras.py`, `testes/unitarios/test_entrega.py` e `testes/unitarios/test_llm.py`. Use `testes/integracao/test_nucleo.py` para comunicação e recuperação e `testes/integracao/test_agendador_chat_rh.py` para o RH e jobs, em ambiente de testes separado. O [roteiro 1](../ROTEIRO_DE_TESTE.md#1-formulário-sem-divergência) é o caminho mais curto para observar estado, reação e entrega juntos.
