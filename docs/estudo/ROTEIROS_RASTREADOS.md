# Roteiros rastreados do SinergIA 2

Base de código `1e7a9b6`. Os 14 cenários seguem a ordem do [roteiro manual](../ROTEIRO_DE_TESTE.md). Os passos de navegador indicam como reproduzir cada fluxo. Os testes de automação usam a interface HTTP e as mesmas rotas e templates. Quando o cenário tem apenas uma cobertura parcial automatizada, a seção identifica qual trecho foi verificado.

Use um ambiente descartável com rede, banco, volumes e portas próprios. Os roteiros podem criar casos, anexos, entregas e sessões, alterar a configuração dos agentes ou bloquear contas fictícias. Até abrir uma conversa pode persistir o estado de leitura. As consultas do [monitoramento](GUIA_MONITORAMENTO.md) são somente leitura e podem ser usadas para observar um caso existente. Selecione o banco alvo antes de começar.

## Evidência de execução

O roteiro 1 foi executado separadamente para capturar o estado do caso, envelopes, transições, entregas e confirmação do Mailpit. A execução subsequente de `testes/e2e/test_roteiros.py` e `testes/integracao/` passou com **55 testes** em Compose descartável. Os endereços fixos das fixtures foram redirecionados em memória para as portas do laboratório. O A0 usou a data de referência de 24/11/2026 e o modo falso do LLM. A execução verificou HTTP e HTML gerado, sem automação visual do navegador.

Um segundo Compose descartável foi usado para os roteiros 10 e 11. No roteiro 10, o despacho falhou e a interface registrou a indisponibilidade enquanto o A2 estava parado. Após a janela do sinal de vida, a visão marcou o A2 como offline. O agente voltou a sinalizar ao ser reiniciado. No roteiro 11, o prazo assíncrono foi reduzido para um minuto. O ensaio observou HTTP 202, `AGUARDANDO`, a alteração para `EXPIRADA` feita pelo agendador e o aviso gravado na conversa original.

## Como correlacionar os registros

| Identificador | Onde aparece | O que liga |
|---|---|---|
| `id_caso` | URL de atestados e RH, caso, transições, tarefas e entregas | Ciclo de vida do caso. |
| UUID de TAREFA | `tarefa_agente.id_mensagem`, painel de tráfego e console do agente | Despacho, reenvio e `RESULTADO.em_resposta_a`. |
| UUID de RESULTADO | JSON do resultado e parte de algumas chaves de origem de entrega | Saída recebida e sua deduplicação. |
| `id_conversa` e `thread_id` | `orquestracao.conversa`, mensagens, tráfego e checkpoints | Chat e retomada. O formulário pode criar um caso sem conversa associada. |
| `id_conversa_humana` | Caixa do RH, mensagens humanas e ocasional payload do A3 | Conversa entre pessoas, inclusive quando aberta pelo chat. |

Nos comandos, substitua IDs e UUIDs ilustrativos pelos do seu ambiente. As formas curtas abaixo são funções Bash que chamam os scripts versionados. Configure libpq de acordo com o manual. Os comandos GET que aparecem como etapas de navegador podem exigir cookie e perfil, e alguns registram leitura.

```bash
monitor() { uv run --locked --extra app python scripts/monitoramento/monitor.py "$@"; }
sonda() { uv run --locked --extra app python scripts/testes/sondas.py "$@"; }
```

## 1. Formulário sem divergência

**Navegador.** Entre como funcionário de demonstração sem caso aberto. Aceite a privacidade se solicitado. Abra **Registrar ausência**, selecione atestado médico por dois dias, preencha profissional e clínica e envie. No teste automatizado, o colaborador é selecionado entre os dados fictícios livres, com preferência de e-mail. Use **Meus atestados** para acompanhar. O formulário do cenário foi enviado sem arquivo.

```mermaid
sequenceDiagram
  participant U as Navegador do funcionário
  participant A0
  participant P as PostgreSQL
  participant A1
  participant A3
  participant M as Mailpit
  U->>A0: GET /ausencia
  U->>A0: POST /ausencia
  A0->>P: Cria caso NOVO e registra o formulário
  A0->>A1: a1.registrar_formulario
  A1-->>A0: 200, VALIDADO e atestado.registrado
  A0->>P: Aplica resultado e grava transição
  A0-->>U: 303 /atestados#caso-N
  A0->>A3: a3.abrir_acompanhamento
  A3-->>A0: 200 e saída de confirmação
  A0->>P: Grava entregas
  A0->>A3: a3.verificar_caso
  A3-->>A0: 200 e SEM_PENDENCIAS
  A0->>P: SEM_PENDENCIAS e EM_ACOMPANHAMENTO
  A0->>M: Envio SMTP da confirmação
  U->>A0: GET /atestados
```

O envio SMTP e as reações do A3 podem ocorrer em segundo plano. O diagrama representa a cadeia causal e não depende da ordem entre o redirect, a resposta do A3 e o envio SMTP.

| Passo | Endpoint e símbolo | Dados e efeitos |
|---|---|---|
| Abrir tela | `GET /ausencia`, `servicos/a0/web/funcionario.py` (`tela_ausencia`, 148–150) | Renderiza tipos e data de referência no formulário. A sessão web identifica o funcionário. |
| Receber formulário | `POST /ausencia`, mesmo arquivo (`registrar_ausencia`, 154–201) | Valida tipo, datas e dias. Lê `cadastro.colaborador`. `estados.abrir` insere `orquestracao.caso` e `caso_transicao` na mesma transação. O formulário atualiza `caso.dados_atestado`. Com arquivo, haveria ainda volume e `orquestracao.arquivo`. |
| A1 responder | `POST /tarefas` no A1, `agentes_sim/agente_sim/servidor.py` (`receber_tarefa`, 162–202) | `cliente.despachar` lê o cadastro/token e registra TAREFA e RESULTADO em `orquestracao.tarefa_agente`. A variante de A1 monta o resultado e grava o recibo no SQLite do simulador. |
| Aplicar e reagir | `servicos/a0/casos/processador.py` (`aplicar`, 113–164, e `executar_reacoes`, 167–181) | Consolida campos, situação de validação e ID do atestado no caso, audita a transição e usa o evento para montar os dois despachos do A3. |
| A3 responder | `POST /tarefas` no A3, `receber_tarefa` no mesmo servidor | A primeira resposta gera confirmação e prazos. A segunda propõe `SEM_PENDENCIAS`. A regra de entrada do A0 avança para `EM_ACOMPANHAMENTO`. |
| Entregar e exibir | `servicos/a0/entrega/servico.py` (`enfileirar`, 72–109, e `enviar_email`, 144–172), `GET /atestados`, `servicos/a0/web/funcionario.py` (`tela_atestados`, a partir de 206) | Painel e SMTP usam `orquestracao.entrega` e preferências de cadastro. A página consulta caso e transições e mostra prazo e acompanhamento. |

**LangGraph.** O POST do formulário chama o agente diretamente. O caso desse percurso não precisa de `thread_id`. O helper de teste pode criar uma conversa no login, mas isso não torna o formulário uma execução do grafo.

**Envelopes e evidência.** A captura da execução está resumida abaixo. Os corpos integrais e as URLs assinadas foram omitidos.

No laboratório, o caso **31** recebeu o identificador simulado de atestado **90031**, com origem `FORMULARIO` e `id_conversa=NULL`. As três tarefas receberam HTTP 200, ficaram `RESPONDIDA` e tiveram `resultado.status=OK`. Em todos os RESULTADOs, `em_resposta_a` coincidiu com o UUID da TAREFA.

| Ação e destino | Chaves do payload da TAREFA | Chaves do payload do RESULTADO | Estado proposto | Eventos |
|---|---|---|---|---|
| `a1.registrar_formulario` → A1 | `arquivo`, `formulario` | `atestado`, `divergencias`, `id_atestado`, `prazos_legais`, `situacao_validacao` | `VALIDADO` | `atestado.registrado` |
| `a3.abrir_acompanhamento` → A3 | `id_atestado`, `id_caso`, `origem`, `periodo`, `situacao_validacao` | `prazos` | — | — |
| `a3.verificar_caso` → A3 | `id_caso`, `id_colaborador`, `periodo` | `alertas`, `marcacoes_no_periodo` | `SEM_PENDENCIAS` | — |

Transições aceitas observadas: `NOVO` (A0) → `VALIDADO` (A1) → `SEM_PENDENCIAS` (A3) → `EM_ACOMPANHAMENTO` (A0).

Foram registradas duas entregas no painel, uma opcional e uma obrigatória, ambas `ENTREGUE`, e um e-mail obrigatório em `ENVIADA`. O Mailpit confirmou o recebimento do protocolo, e o HTML de **Meus atestados** mostrou o estado de acompanhamento e o prazo para o original.

Como exemplo de correlação, a tarefa do A1 tinha UUID `d4e9a73b-73e1-4496-8d21-26dd43c72b00`, e o RESULTADO tinha UUID `32f7c0e3-6298-4cd1-856c-6a82b0506f57`. São identificadores do laboratório.

**Terminal.** Observe a cadeia pelo ID do caso retornado no redirect:

```bash
make monitor-trafego ARGS='--seguir --caso 31'
make monitor-casos ARGS='--caso 31'
monitor entregas --caso 31
monitor historico --caso 31
```

Para ver a correlação diretamente no PostgreSQL, execute em uma sessão autorizada de leitura:

```sql
BEGIN READ ONLY;
SELECT t.acao, t.destino, t.status, t.id_mensagem AS tarefa,
       t.resultado ->> 'id_mensagem' AS resultado,
       t.resultado ->> 'em_resposta_a' AS responde_a,
       t.resultado ->> 'estado_proposto' AS proposta
FROM orquestracao.tarefa_agente t
WHERE t.id_caso = 31
ORDER BY t.id_tarefa_agente;
ROLLBACK;
```

O teste `test_roteiro_1_formulario_sem_divergencia` confere o redirect, as quatro transições, a sequência de três ações, o e-mail no Mailpit e o prazo na página. O SQLite dos simuladores e o PostgreSQL do A0 são fontes diferentes. As tabelas de domínio de `afastamento` e `apoio` não recebem uma escrita desses simuladores.

Fontes: `testes/e2e/test_roteiros.py` (`_form`, 21–25, e `test_roteiro_1_formulario_sem_divergencia`, 42–54), `servicos/a0/casos/estados.py` (`abrir`, 62–73), `servicos/a0/casos/eventos.py` (`EVENTOS`, 72–91), `servicos/a0/casos/processador.py` (`regras_de_entrada`, 91–109).

## 2. Formulário com divergência e decisão do RH

- **Navegador e endpoints.** No simulador A1, escolha a variante `div_profissional`. Registre a ausência com outro funcionário pelo `POST /ausencia`. No RH, abra `GET /rh/fila` e o detalhe `GET /rh/fila/{id_caso}`, depois confirme em `POST /rh/fila/{id_caso}/decidir` com `validar_adicionar`.
- **Código e banco.** `registrar_ausencia` cria o caso como no roteiro 1. `servicos/a0/web/rh_fila.py` (`tela_fila`, `detalhe_fila`, 50–58, `_adicionar_a_lista`, a partir de 72, e `decidir`, 98–128) consulta caso e referências, inclui referência em `cadastro.profissional_saude` ou `cadastro.clinica` quando cabível e grava motivo e auditoria. O fluxo do formulário e da fila é direto, fora do LangGraph.
- **TAREFA e RESULTADO.** `a1.registrar_formulario` devolve a divergência e propõe `EM_VALIDACAO_RH`. `atestado.registrado` abre acompanhamento e `atestado.em_validacao_rh` avisa a fila e despacha `a3.avisar_evento`. A decisão produz `a1.aplicar_decisao_rh` com identificação, decisão e motivo. O RESULTADO da validação propõe `VALIDADO` e traz `atestado.decisao_rh`; A3 avisa e verifica ponto.
- **Estados e entregas.** `NOVO → EM_VALIDACAO_RH → VALIDADO → SEM_PENDENCIAS → EM_ACOMPANHAMENTO` no cenário padrão. Consulte `orquestracao.caso_transicao`, `tarefa_agente` e `entrega` para as mensagens em análise e validado. Restaure a variante do simulado no laboratório.
- **Terminal.** `monitor historico --caso 31` e `monitor trafego --acao a1.aplicar_decisao_rh`. Evidência no teste `test_roteiro_2_divergencia_e_decisao_do_rh`, `testes/e2e/test_roteiros.py:57–78`.

## 3. Chat com anexo em modo manual

- **Navegador e endpoints.** Configure modo Manual no A1. Abra `GET /chat`, envie PNG/JPG genérico em `POST /chat/mensagem` e observe `GET /chat/novas`. No console do A1, envie `leitura_ok` e confirme os campos no chat. Responda à segunda tarefa com `validado`. O console usa `POST /parcial/tarefas/{id_mensagem}/enviar`; a API usada no teste é `POST /api/tarefas/{id_mensagem}/enviar`.
- **Código, grafo e persistência.** `servicos/a0/web/funcionario.py` (`chat_novas`, 87–97, e `chat_mensagem`, 100–128) entrega ao grafo. `servicos/a0/grafo/conversa.py` (`proteger`, 71–82, `abrir_ou_carregar_caso`, 180–214, `aguardar_resultado`, 246–257, `retomar_se_esperando`, 414–419) grava conversa e mensagens, cria caso, vincula metadados de arquivo e usa checkpoints. O A1 baixa por `GET /arquivos/{id_arquivo}` com link temporário e confere SHA-256.
- **TAREFA e RESULTADO.** `a1.processar_documento` leva referência do anexo e recebe 202. O callback ao A0 entrega extração, propõe `RECEBIDO` e gera a mensagem de campos. O botão confirmar cria `a1.confirmar` com campos confirmados e correções. O segundo 202 retoma por callback com resultado validado. Agora `atestado.registrado` dispara as reações do A3.
- **Estados e entregas.** `NOVO → RECEBIDO → VALIDADO → SEM_PENDENCIAS → EM_ACOMPANHAMENTO`. O chat exibe espera, campos e menu final. Saídas do A3 seguem as preferências e regras de entrega. Restaure o modo automático do A1 no laboratório.
- **Terminal.** `monitor trafego --seguir --agente A1`, `monitor checkpoints --conversa 12` e `monitor historico --caso 31`. Para prova de download, confira o status no console do A1. Evidência em `testes/e2e/test_roteiros.py` (`test_roteiro_3_chat_com_anexo_em_modo_manual`, 81–107).

## 4. Pergunta de benefício

- **Navegador e rota.** Envie “Posso dividir minhas férias?” no chat, `POST /chat/mensagem`, e abra o rastro da resposta.
- **Código e grafo.** `chat_mensagem` chama `conversar`. `no_classificar` usa `assuntos.por_palavra` sobre `configuracao.assunto`; `preparar_a2` monta a ação; `aplicar_resultado` publica a saída com fontes. `orquestracao.conversa`, `mensagem`, `tarefa_agente` e `langgraph` guardam os rastros.
- **TAREFA e RESULTADO.** `a2.responder` com `intencao=F2` e a pergunta. O resultado da variante com fonte traz `saidas` com conteúdo e referências. No caminho padrão, não há caso, transição nem evento de atestado. A resposta principal é publicada no chat.
- **Terminal.** `sonda roteamento 'Posso dividir minhas férias?'`, `monitor trafego --acao a2.responder` e `monitor conversas --conversa 12`.

Fontes: `servicos/a0/roteamento/assuntos.py` (`por_palavra`, 65–72), `servicos/a0/grafo/conversa.py` (`no_classificar`, 97–118, `preparar_a2`, 217–222, e `publicar_resultado`, 260–277), `testes/e2e/test_roteiros.py` (`test_roteiro_4_pergunta_de_beneficio`, 110–117).

## 5. Pergunta sem palavra-chave

- **Navegador e rota.** Envie “Tem convênio com academia?” em `POST /chat/mensagem`. Observe o menu no modo falso. Com Groq ativa, confira se o rastro indicou uma escolha válida, com confiança suficiente.
- **Código e banco.** `no_classificar` chama `classificar`, que lê assuntos ativos e tenta `llm.classificar_assunto`. A integração vem de `configuracao.integracao`. `responder_a0` grava os botões em `orquestracao.mensagem`, com checkpoint no LangGraph. Aceitar um assunto F gera tarefa em `tarefa_agente`; indisponibilidade gera mensagem específica com menu.
- **TAREFA e RESULTADO.** No modo falso, não há. Com LLM, um assunto F escolhido e aceito pode levar a `a2.responder` e resposta no chat. A presença da chave por si só não garante essa classificação. Sem evento, estado de caso ou entrega obrigatória nesse cenário.
- **Terminal.** `sonda roteamento 'Tem convênio com academia?'` testa o fallback local. Use `monitor conversas --conversa 12` e `monitor llm --limite 200` para evidências persistidas. Não se acionou o provedor real no laboratório.

Fontes: `servicos/a0/roteamento/classificar.py` (`classificar`, 37–62), `servicos/a0/llm.py` (`estado` e `classificar_assunto`, a partir de 68 e 115), `testes/e2e/test_roteiros.py` (`test_roteiro_5_sem_palavra_chave_cai_no_menu_sem_llm`, 120–132).

## 6. Mensagem sensível

- **Navegador e rota.** Envie a frase fictícia do roteiro pelo `POST /chat/mensagem`. Observe a mensagem de acolhimento. Em outra sessão, abra a caixa `GET /rh/mensagens`.
- **Código e grafo.** `no_classificar` encontra a intenção sensível. `responder_a0` consulta o modelo de mensagem, grava `orquestracao.conversa_humana` e `mensagem_humana`, gera aviso `entrega` ao RH e publica a resposta na mensagem do chat. O grafo mantém o checkpoint.
- **TAREFA, RESULTADO e estados.** O caminho de acolhimento passa pelo A0 e não despacha agente. Abre conversa de prioridade alta. Se o funcionário já tiver caso `EM_ACOMPANHAMENTO`, registra a transição a `ESCALADO`; para colaborador sem caso, não há transição.
- **Terminal.** `monitor humanas --limite 10`, `monitor entregas --limite 10`, `monitor conversas --conversa 12`. Evite coletar o texto original.

Fontes: `servicos/a0/grafo/conversa.py` (`responder_a0`, 125–144), `servicos/a0/web/rh_fila.py` (`tela_caixa`, 155–157), `testes/e2e/test_roteiros.py` (`test_roteiro_6_mensagem_sensivel`, 135–145).

## 7. Falar com o RH

- **Navegador e endpoints.** Envie a pergunta sobre holerite no chat e confirme **Sim, abrir conversa**. Ambos usam `POST /chat/mensagem`. No RH, responda em `POST /rh/mensagens/{idch}/responder`. O funcionário lê em `GET /mensagens/conversa/{idch}`.
- **Código, grafo e banco.** `responder_a0` usa `pendente_rh` entre as duas execuções, grava `conversa_humana` e `mensagem_humana` e retorna link. A resposta humana segue `responder_rh`, atualiza status e leitura na caixa e aciona `avisar_nova_mensagem_rh` após a transação. A rota de leitura do funcionário atualiza `lida_solicitante`.
- **TAREFA, RESULTADO e entrega.** O A0 emite `mensagem_rh.nova`. Para colaborador, despacha `a3.avisar_evento` com tipo `nova_mensagem_rh` e referências da conversa. O resultado gera aviso no painel e e-mail quando a preferência e o endereço permitem. Com RH respondendo normalmente, a conversa vai de `ABERTA` a `RESPONDIDA`. Nenhuma transição de caso é necessária.
- **Terminal.** `monitor humanas --id-conversa-humana 12`, `monitor trafego --acao a3.avisar_evento` e `monitor entregas --limite 10`.

Fontes: `servicos/a0/grafo/conversa.py` (`responder_a0`, 145–163), `servicos/a0/web/rh_fila.py` (`avisar_nova_mensagem_rh`, 176–188, e `responder_rh`, 192–207), `servicos/a0/web/mensagens.py` (`ver_conversa`, 71–74), `testes/e2e/test_roteiros.py` (`test_roteiro_7_falar_com_o_rh_e_resposta`, 148–163).

## 8. Fora do escopo

- **Navegador e rota.** Envie a pergunta sobre o jogo em `POST /chat/mensagem` e confira mensagem de limite de escopo e botões de assunto.
- **Código e banco.** O grafo usa `no_classificar` e `responder_a0` no ramo `FORA_ESCOPO`. Lê `configuracao.assunto` e `configuracao.modelo_mensagem`, grava mensagens e checkpoints. Esse ramo não abre caixa humana, envia TAREFA ou registra RESULTADO. Não cria caso, evento ou entrega.
- **Terminal.** `sonda roteamento 'Quem ganhou o jogo?'`, `monitor conversas --conversa 12`.

Fontes: `servicos/a0/grafo/conversa.py` (`_tipo` e `no_classificar`, 88–118, `responder_a0`, 164–167), `testes/e2e/test_roteiros.py` (`test_roteiro_8_fora_do_escopo`, 166–173).

## 9. Meus dados e troca de e-mail

- **Navegador e endpoints.** Abra `GET /meus-dados`, envie novo e-mail em `POST /meus-dados/email`, leia o código no Mailpit e informe-o em `POST /meus-dados/email/confirmar`. Observe a confirmação e o aviso ao endereço antigo.
- **Código e banco.** `tela_dados` e `_ctx_dados` leem cadastro e verificação pendente. `pedir_troca_email` gera verificação com hash e expiração de 30 min. Código errado incrementa `orquestracao.verificacao_contato.tentativas`. Código válido atualiza a verificação e `cadastro.colaborador`, com `log_acesso` na mesma transação.
- **Comunicação.** O código e o aviso antigo seguem por SMTP direto. Esse caminho não passa pela fila `orquestracao.entrega` nem pelo LangGraph. Não gera TAREFA, RESULTADO, evento de agente ou transição de caso.
- **Terminal.** Conte apenas metadados de auditoria. O código e os endereços devem permanecer na UI fictícia apropriada.

```sql
SELECT evento, count(*)
FROM orquestracao.log_acesso
WHERE evento IN ('EMAIL_CODIGO_ENVIADO', 'EMAIL_ALTERADO')
GROUP BY evento;
```

Fontes: `servicos/a0/web/funcionario.py` (`tela_dados`, 232–233, `pedir_troca_email` e `confirmar_email`, 251–296), `testes/e2e/test_roteiros.py` (`test_roteiro_9_troca_de_email_com_codigo`, 176–190).

## 10. Agente fora do ar

- **Preparação no laboratório.** Pare somente o A2 no projeto isolado e envie a pergunta de férias pelo chat em `POST /chat/mensagem`. Depois inicie novamente o A2. Se usar Compose, indique explicitamente projeto e arquivo do laboratório. `stop` e `start` são ações operacionais.
- **Código e grafo.** `no_classificar` e `preparar_a2` montam `a2.responder`. `cliente.despachar` usa o cadastro aprovado e faz tentativas por erro de transporte. `conversa.despachar` publica indisponibilidade. `depois_de_despachar` encerra a execução ao receber erro.
- **Banco e mensagens.** A TAREFA fica em `orquestracao.tarefa_agente` com `ERRO`. No cenário de falha de transporte, não há RESULTADO recebido. A indicação vai para `orquestracao.mensagem`; não há caso, evento ou entrega decorrente do resultado. `configuracao.vw_agente.online` segue o último sinal e pode permanecer verdadeiro durante parte da falha. A janela de sinal é de 150 s.
- **Terminal.** `monitor trafego --agente A2 --status ERRO`, `monitor agentes --agente A2 --seguir` e `sonda http http://127.0.0.1:18102 --agente A2`, com o endereço real do laboratório. Uma mensagem de erro pode aparecer antes da indicação offline.

Fontes: `servicos/a0/agentes/cliente.py` (`despachar`, 59–122), `servicos/a0/grafo/conversa.py` (`despachar`, 225–243, e `depois_de_despachar`, 324–330), `agentes_sim/agente_sim/servidor.py` (`sinal`, 78–89), `db/migracoes/0005_configuracao.sql:53–57`.

## 11. Tarefa assíncrona expirada

- **Navegador e endpoints.** No laboratório, altere o prazo assíncrono de A1 para 1 min em `POST /admin/agentes/A1/editar`. Coloque A1 em manual e mande um PNG fictício em `POST /chat/mensagem`. Deixe sem resposta. Observe as atualizações de `GET /chat/novas`. Ao final, restaure prazo e modo.
- **Grafo e persistência.** `a1.processar_documento` recebe 202 e fica `AGUARDANDO` com `expira_em`. O grafo interrompe em `aguardar_resultado` e mantém checkpoint. O agendador chama `job_assincronas`; `expirar_vencidas` atualiza `orquestracao.tarefa_agente`; `tarefa_expirada` encaminha ao fluxo de aviso.
- **Resultado, estados e entrega.** O fluxo chama `avisar_expirada`, que retoma com `{"expirada": true}` quando a thread ainda espera a tarefa. A mudança `AGUARDANDO → EXPIRADA` é da tarefa. O caso de chat permanece como estava quando nenhum resultado de negócio chegou. O aviso fica na conversa; não decorre de RESULTADO nem de evento de agente. Um callback posterior pode ser aceito com indicação de atraso.
- **Terminal.** `monitor trafego --agente A1 --seguir`, `monitor checkpoints --conversa 12` e `monitor conversas --conversa 12`. Para medir o prazo no laboratório, use data de referência alinhada ao relógio corrente. O despacho calcula `expira_em` com `tempo.agora()`; o job compara com `now()` do PostgreSQL. O teste de integração exercita a atualização com tarefa sintética já vencida.

Fontes: `servicos/a0/web/admin_agentes.py` (`editar`, 67–77), `servicos/a0/agendador/jobs.py` (`job_assincronas`, 25–27), `servicos/a0/agentes/resultados.py` (`expirar_vencidas`, 60–69), `servicos/a0/casos/processador.py` (`tarefa_expirada`, a partir de 244), `servicos/a0/grafo/conversa.py` (`aguardar_resultado`, 246–257, e `avisar_expirada`, 444–450), `testes/integracao/test_nucleo.py` (`test_expiracao_de_tarefa_assincrona`, 84–94).

## 12. Administração

| Ação no navegador | Endpoint e função | Evidência no banco e no tráfego |
|---|---|---|
| Salvar assunto | `POST /admin/assuntos/salvar`, `servicos/a0/web/admin.py` (`salvar_assunto`, 177–204) | Insere ou atualiza `configuracao.assunto` e grava `configuracao.historico`. Recarrega o cache. |
| Testar e reordenar | `POST /admin/assuntos/testar` e `POST /admin/assuntos/{id_assunto}/mover`, mesmo arquivo (`testar_roteamento`, a partir de 235, e `mover_assunto`, 208–220) | O teste lê assuntos e informa a classificação. Use frase conhecida para evitar fallback externo. Mover altera ordem e deixa histórico. |
| Gerar código | `POST /admin/agentes/codigo`, `servicos/a0/web/admin_agentes.py` (`gerar_codigo`, a partir de 99) | Insere hash e validade em `configuracao.codigo_registro` e grava histórico. O código retornado uma vez é uma credencial de cadastro. |
| Executar rotina | `POST /admin/agendamentos/rotina_a3/executar`, `servicos/a0/web/admin.py` (`executar_job`, a partir de 366) | `agenda.executar` atualiza `configuracao.job`. `job_rotina_a3` envia `a3.rotina_diaria` com data de referência. O RESULTADO padrão pode não ter saídas. A variante com avisos registra entregas e pode disparar reações a eventos como `prazo_legal` e `alerta.sem_resposta`. |
| Liberar entregas | `POST /admin/agendamentos/entregas/executar`, mesmo símbolo | Atualiza `configuracao.job` e processa pendências em `orquestracao.entrega`. Não chama agente. |

As ações do painel e dos jobs ficam fora do LangGraph. A rotina base não exige caso nem causa transição no cenário de resposta vazia. Eventos da variante de avisos são tratados segundo o contexto e a tabela de reações.

**Terminal.** `sonda roteamento 'frase do assunto fictício'`, `monitor trafego --acao a3.rotina_diaria`, `monitor entregas --limite 10`. Para examinar a última execução sem expor diagnósticos livres:

```sql
SELECT nome, ativo, ultima_execucao
FROM configuracao.job
WHERE nome IN ('rotina_a3', 'entregas');
```

Fontes: `servicos/a0/agendador/agenda.py` (`executar`, 30–47), `servicos/a0/agendador/jobs.py` (`job_entregas`, 20–22, e `job_rotina_a3`, 77–78), `testes/integracao/test_paineis.py` (`test_roteiro_12_admin_assunto_ordem_codigo_job`, 78–101), `testes/integracao/test_agendador_chat_rh.py` (`test_jobs_que_chamam_agentes_aparecem_no_trafego`, 94–101).

## 13. Login, bloqueio e desbloqueio

- **Navegador e endpoints.** Use conta fictícia descartável. Abra `GET /entrar` e faça cinco submissões incorretas em `POST /entrar`, com o limite padrão. A senha correta falha enquanto bloqueada. Em **Usuários** no painel, desbloqueie via `POST /admin/usuarios/{id_usuario}/desbloquear` e tente novamente.
- **Código e banco.** `entrar` consulta `cadastro.usuario`, parâmetros de limite e duração, e confere Argon2id. Atualiza `falhas_login` e `bloqueado_ate`; ao bloquear, reinicia o contador. Registra eventos de acesso. `desbloquear` limpa o bloqueio e grava histórico. No sucesso, `sessao.criar` insere `orquestracao.sessao` e o navegador recebe redirecionamento 303.
- **Comunicação.** Não passa pelo grafo. Não envia TAREFA, RESULTADO ou entrega de agente. A transição é da condição de acesso da conta, sem relação com caso.
- **Terminal.** Consulte apenas contagens e horários de `LOGIN_FALHA`, `LOGIN_BLOQUEIO` e `LOGIN_OK` em `orquestracao.log_acesso.evento`. No laboratório, limite a janela ao ensaio.

```sql
SELECT evento, count(*)
FROM orquestracao.log_acesso
WHERE evento IN ('LOGIN_FALHA', 'LOGIN_BLOQUEIO', 'LOGIN_OK')
  AND ocorrido_em >= now() - interval '10 minutes'
GROUP BY evento;
```

Fontes: `servicos/a0/autenticacao/rotas.py` (`entrar`, 43–77), `servicos/a0/autenticacao/sessao.py` (`criar`, 17–24), `servicos/a0/web/admin.py` (`desbloquear`, 130–134), `testes/integracao/test_paineis.py` (`test_roteiro_13_bloqueio_e_desbloqueio_pelo_admin`, 104–115).

## 14. Gestor e mensagem ao RH

- **Navegador e endpoints.** Entre como gestor e abra `GET /dashboard`. Confira o recorte **Montagem e Pintura** na demonstração. Vá a Mensagens, abra uma nova conversa e envie via `POST /mensagens/nova`. No RH, abra `GET /rh/mensagens` para conferir o item não lido.
- **Código e banco.** `sessao.carregar` lê os setores atribuídos em `cadastro.usuario_setor`. `tela_dashboard` chama `recorte` para delimitar o setor, seleciona visões de `relatorio` e lê os setores de `cadastro.setor`. `mensagens.nova` insere `orquestracao.conversa_humana` e `mensagem_humana` na mesma transação. O detalhe do lado RH pode atualizar `lida_rh`.
- **Comunicação.** A mensagem inicial entra na caixa do RH, com status inicial `ABERTA`. Sem passagem pelo LangGraph, chamada de agente, evento de agente, estado de caso ou entrega separada na criação. Se o RH responder a um gestor, o código pode enviar aviso direto ao painel, sem delegar a notificação ao A3.
- **Terminal.** `monitor humanas --limite 10`. Para verificar os dados agregados, consulte `relatorio.vw_situacao_colaborador` com `nivel='SETOR'` e o ID autorizado para o exercício. O recorte de perfil é imposto na aplicação. Escolha o papel de consulta de acordo com o manual.

Fontes: `servicos/a0/autenticacao/sessao.py` (`carregar`, 27–43), `servicos/a0/web/dashboard.py` (`recorte`, 37–49, `dados_aba`, a partir de 82, e `tela_dashboard`, 170–190), `servicos/a0/web/mensagens.py` (`nova`, 91–102), `servicos/a0/web/rh_fila.py` (`avisar_nova_mensagem_rh`, 176–188), `testes/integracao/test_paineis.py` (`test_gestor_so_ve_os_seus_setores`, a partir de 62, e `test_roteiro_14_gestor_manda_mensagem_ao_rh`, 127–134).
