# Guia de desenvolvimento dos agentes reais

Implemente um agente por vez e mantenha a identidade e as ações que o A0 já conhece. O [protocolo](PROTOCOLO_AGENTES.md) define o transporte e os envelopes. O [manual de conexões](MANUAL_CONEXOES.md) mostra como alcançar o A0 e o PostgreSQL de outro processo, contêiner ou computador.

## Responsabilidades e etapas

| Agente | Responsabilidade no serviço real | Primeira entrega verificável |
|---|---|---|
| **A1** | Receber e validar documentos e atestados, confirmar dados com o funcionário, aplicar decisão do RH e registrar o original físico. | Começar pelo formulário. Validar os campos, persistir no próprio schema e devolver o resultado com identificador estável, estado proposto e evento compatível. Depois implementar anexo e conferência. |
| **A2** | Responder dúvidas e orientar sobre normas, benefícios, pausas e bem-estar. Evoluir para consulta RAG com fontes e encaminhamento quando faltar evidência. | Começar com `a2.responder` e um conjunto pequeno de fontes aprovadas. Validar intenção, perfil e formato de saídas. Depois implementar lembretes e recomendações. |
| **A3** | Acompanhar casos, verificar ponto, monitorar prazos e alertas e responder consultas do RH. | Começar com `a3.verificar_caso`, cobrindo período com e sem divergência, e com `a3.abrir_acompanhamento`. Depois implementar eventos, rotina diária e consultas. |

No A0, as ações fixas do formulário, chat, jobs e eventos continuam determinadas pelo código. Anunciar um subconjunto no cartão facilita o estudo, mas não impede que o A0 envie outras ações conhecidas. Antes da troca real, cubra todas as ações que a identidade pode receber ou trate explicitamente o comportamento das ações ainda indisponíveis, incluindo jobs eventualmente habilitados.

Fontes: `pacotes/sinergia_contratos/catalogo.py` (`ACOES`, linhas 9–39), `servicos/a0/agentes/cliente.py` (`despachar`, 59–88), `servicos/a0/casos/eventos.py` (`EVENTOS`, 72–91), `servicos/a0/agendador/jobs.py` (`JOBS`, 96–97).

### A1 — ligar as escritas aos resultados

Use `id_colaborador` do contexto para vincular a pessoa e `id_caso` da correlação para rastrear o atendimento. Preserve a distinção entre o caso no A0 e o atestado criado no A1. Em formulário válido, devolva os campos consolidados, identificador do atestado e, conforme o resultado da validação, a proposta de estado e eventos esperados. Para documento lido no chat, o A0 usa `payload.atestado_extraido` e o estado `RECEBIDO` para apresentar campos para conferência. Após correção ou confirmação, aplique a política de validação e registre as divergências no domínio. Use as variantes do simulador como exemplos de formatos e exercite decisão do RH, baixa física, documento inválido e duplicidade.

Fontes: `servicos/a0/web/funcionario.py` (`registrar_ausencia`, 154–201), `servicos/a0/grafo/conversa.py` (`abrir_ou_carregar_caso`, 180–214, e `publicar_resultado`, 260–277), `servicos/a0/casos/processador.py` (`_atualizar_caso`, 36–61), [modelos A1](../../agentes_sim/agente_sim/modelos/A1/).

### A2 — fontes e encaminhamento

O A0 envia intenção, perfil, pergunta e, conforme o fluxo, subtipo. Mantenha as respostas estruturadas em `saidas` com fontes e destinatário. Quando a orientação depender de norma ou política, trate a versão e a origem da fonte. Para reproduzir a oferta de encaminhamento humano no chat, devolva `payload.encaminhar_rh` quando cabível. Para lembretes e benefícios, observe a janela ou competência e a elegibilidade antes de montar saídas. O A0 resolve os canais e horários de entrega.

Fontes: `servicos/a0/grafo/conversa.py` (`preparar_a2`, 217–222, e `tratar_eventos`, 289–298), `servicos/a0/agendador/jobs.py` (`job_lembretes_pausa`, 81–83, e `job_recomendacao`, 86–87), [modelos A2](../../agentes_sim/agente_sim/modelos/A2/).

### A3 — conferência, alertas e relatórios

Use as referências do caso e do período para consultar ponto e demais evidências pertinentes. Em `a3.verificar_caso`, exercite as propostas `SEM_PENDENCIAS` e `DIVERGENCIA`. O A0 fará o acompanhamento ou escalonamento. Nas consultas do RH, use visões agregadas e respeite o nível de acesso. Se houver geração de consultas, use seleções predefinidas ou consultas parametrizadas e uma conexão com privilégios delimitados para leitura agregada. Trate qualquer SQL devolvido no RESULTADO como evidência de auditoria. Para alertas, grave estado e histórico no domínio do A3 e deixe a distribuição das saídas a cargo do A0.

Fontes: `servicos/a0/casos/processador.py` (`regras_de_entrada`, 91–109), `servicos/a0/chat_rh/servico.py` (`publicar_resultado`, 65–83), [modelos A3](../../agentes_sim/agente_sim/modelos/A3/), [visões e privilégios](DICIONARIO_BANCO.md).

## Base Python reutilizável

O [A2 mínimo](../../scripts/exemplos/agente_minimo/README.md) roda com FastAPI, httpx, SQLite e os modelos compartilhados, e demonstra os dois modos de resposta. Use uma instância separada por identidade. Ao evoluir, mantenha as partes com responsabilidades distintas:

| Parte | Responsabilidade |
|---|---|
| API REST | `/saude`, `/cartao` e `/tarefas`. Validação do Bearer, destino, versão e ação. |
| Serviço da ação | Validação do payload específico, consultas e regras de domínio. |
| Repositório | Persistência por papel próprio e controle de idempotência. |
| Cliente A0 | Registro explícito, sinal periódico e callback autenticado. |
| Worker, quando necessário | Consumo durável de pendências, tentativas e retomada sem duplicar ações. |

O agente mínimo mantém essas partes no mesmo módulo para facilitar a leitura. Seu modo assíncrono prepara o resultado antes do aceite e deixa o envio manual ao operador. Um agente real deve usar fila e worker quando aceitar trabalho que ainda não terminou.

## Persistência e idempotência

- **PostgreSQL.** Use `a1_recepcao`, `a2_bem_estar` ou `a3_apoio`, conforme o agente. As políticas atuais dão escrita de domínio em `afastamento`, `bem_estar` ou `apoio`, com exceções descritas no [dicionário](DICIONARIO_BANCO.md#matriz-de-permissões). Os agentes não precisam escrever em `orquestracao` para entregar resultados. Use um papel próprio e nunca o superusuário. Ao criar uma tabela de recibos, use migração aprovada e confira GRANT, sequências e permissões por coluna.
- **UUID da TAREFA.** Use restrição única para o UUID de entrada. Compare o conteúdo da tarefa em repetição para detectar colisão. Se a ação já concluiu, devolva o RESULTADO persistido com o mesmo UUID. Se ainda estiver pendente, devolva 202 e preserve o trabalho já aceito.
- **Transação de domínio.** Quando possível, confirme a escrita de domínio e o recibo ou registro de saída na mesma transação. Use uma fila persistente ou registro de saída transacional para tarefas assíncronas. Uma fila em memória pode perder trabalho após devolver 202.
- **Reenvio de callback.** Preserve o UUID e o corpo do RESULTADO desde a primeira tentativa. Em erro transitório, use espera progressiva e limite de tentativas. Em 401, 403 ou 422, investigue credencial, aprovação ou envelope. Em 409, confirme se o A0 já gravou outro resultado. Uma falha de negócio recebida corretamente pode usar `status=ERRO` com `erro`; uma revisão humana esperada pode usar `PRECISA_HUMANO` e os dados apropriados.
- **Rastreabilidade.** Registre UUID, ação, status, duração e motivo técnico sanitizado. Evite token, código de cadastro, URL assinada de anexo, texto de documento e payload integral em logs.

## Download seguro de anexos

O agente recebe `payload.arquivo.url`, MIME e SHA-256 quando o fluxo inclui um anexo. A URL é assinada pelo A0 e expira em 15 minutos. Configure a origem A0 esperada e valide o esquema, host, porta e caminho antes de fazer download. Use HTTPS para acesso remoto, mantenha a validação do certificado, limite tempo e bytes e rejeite redirecionamento para destino inesperado. Verifique o SHA-256 e o formato do conteúdo antes de extrair dados. Descarte temporários ao concluir e mantenha referências sanitizadas nos logs. O Bearer do agente não precisa ser anexado a essa URL. Se o link expirar, trate a falha pelo protocolo. O A0 atual não oferece uma rota de renovação independente para o agente.

Fontes: `servicos/a0/api/agentes.py` (`link_arquivo` e `baixar_arquivo`, 59–74), `servicos/a0/grafo/conversa.py` (`abrir_ou_carregar_caso`, 204–211), `agentes_sim/agente_sim/servidor.py` (`_baixar_arquivo`, 146–159).

## Substituir um simulado com o núcleo em funcionamento

A tabela tem um registro por identidade. Um novo registro altera endereço e token e volta a aguardar aprovação. O A0 continua aceitando usos dos outros agentes, mas pode haver uma janela de indisponibilidade para a identidade em troca. O fluxo de teste deve ser feito primeiro em uma instância com banco, rede e volumes próprios.

1. **Preparar.** Confira ações suportadas, trabalhos pendentes, callbacks, rota de anexos e conectividade nos dois sentidos. Gere um código de registro restrito à identidade. Tenha um procedimento de retorno e acesso ao console do A0. Não copie um token do simulado para o agente novo.
2. **Drenar.** Reconcilie tarefas `AGUARDANDO` da identidade e ações de fundo. Combine uma janela para o serviço substituído. Se algum job o chama, avalie pausar esse job no ambiente autorizado e anote a configuração para restaurá-la. O recadastro invalida o token anterior para callbacks.
3. **Parar só o simulado escolhido.** Por exemplo, para o A2, em execução autorizada, use `docker compose -f agentes_sim/docker-compose.yml stop agente-a2`. Os outros serviços e os volumes permanecem disponíveis. Parar o simulador antes do recadastro evita que o laço dele dispute a identidade.
4. **Registrar e aprovar.** Informe o endereço que o A0 alcança e a URL do A0 usada pelo novo agente. No painel, confira cartão, modo de rede, CA e timeout. Faça as sondas `/saude` e `/cartao`, aprove e confirme o sinal. Teste uma ação síncrona e, se aplicável, uma assíncrona com callback.
5. **Acompanhar.** Valide no tráfego a ação, correlação, status e latência. Observe entregas e estados antes de habilitar jobs pausados. Confirme que A1/A2/A3 não envolvidos continuam aprovados e operacionais.
6. **Retornar ao simulado, se necessário.** Drene o agente real e pare seu processo e seus sinais. Confirme que o painel permite cadastro. Se a identidade estiver desativada, reative-a primeiro. Inicie apenas o simulado correspondente com um código aceito pelo A0. Se o código configurado não estiver mais válido, disponibilize um código novo apenas àquele serviço no ambiente autorizado. O token anterior será recusado e o simulador tentará recadastrar. Confira o pedido, aprove novamente e teste com as configurações anteriores.

Para um piloto com o exemplo mínimo, use somente o A0 de testes e a ação `a2.responder`. O exemplo não cobre os outros endpoints de domínio do A2. Um ambiente Compose paralelo precisa de projeto, nomes de rede, diretórios de dados e portas distintos. Só mudar o nome do projeto deixa, por exemplo, a rede `sinergia2-rede` com o nome explícito original e as portas em disputa.

Fontes: `servicos/a0/agentes/cadastro.py` (`registrar`, 37–64, `aprovar`, 86–92, `reativar`, 101–105), `agentes_sim/agente_sim/servidor.py` (`sinal` e `laco_cadastro`, 78–112), `agentes_sim/docker-compose.yml:13–40`.

### Troca do A2

O serviço `a2-sinergia` anuncia `a2-sinergia:8102` na rede dos agentes. O A0
usa o cadastro da identidade `A2` para despachar `a2.responder`. As ações
`a2.gerar_lembretes` e `a2.recomendar_beneficios` devolvem
`ERRO / ACAO_NAO_IMPLEMENTADA`. Considere esse comportamento ao revisar os jobs.

1. Confira a URL interna em `A0_URL` e o código em `CODIGO_REGISTRO` em
   `agentes_sim/.env`. Para usar Groq, configure `GROQ_API_KEY` nesse mesmo
   arquivo. Sem chave, o motor consulta as bases e responde em modo extrativo.
   Defina um valor privado para `A2_SAL_PSEUDONIMO` quando houver dados reais.
2. Execute `make a2-indice`. A imagem inclui os PDFs e usa os volumes
   `a2_indice`, `a2_embeddings` e `a2_dados` para o índice, o cache do
   modelo e os bancos SQLite de cadastro, reenvio e interações. Guarde o
   volume de estado junto com o cadastro correspondente do A0. Após atualizar
   as bases ou o índice, reinicie a API e feche e reabra o console para carregar a atualização.
   Use o mesmo provedor e modelo de embeddings na ingestão, API e console.
3. Na janela de troca autorizada, drene as tarefas do A2 e execute
   `docker compose -f agentes_sim/docker-compose.yml --profile retorno-a2 stop agente-a2`.
   Suba somente o novo serviço com
   `docker compose -f agentes_sim/docker-compose.yml up -d --build a2-sinergia`.
4. No painel **Agentes**, confira o endereço e o cartão real do A2 antes de
   aprovar. Verifique o sinal de vida. Envie uma pergunta de orientação no
   chat e confira o resultado síncrono com fontes no chat e no tráfego.
5. No host Linux, execute `make a2-console` e abra **Atendimento** em
   `http://127.0.0.1:8112`. Para outra porta, use
   `A2_CONSOLE_PORTA=18112 make a2-console`. O mesmo motor usa o índice
   persistido. O console fica em loopback com validação de Host e origem e
   token de sessão. Encerre com Ctrl+C.

**Retorno.** Drene o A2 real e pare `a2-sinergia` no Compose de agentes.
Reutilize a imagem do simulador com os modelos de A2 disponíveis ou restaure
uma cópia dos modelos em `agentes_sim/agente_sim/modelos/A2` antes de
reconstruí-la. Com o código de registro válido, execute
`docker compose -f agentes_sim/docker-compose.yml --profile retorno-a2 up -d --no-deps agente-a2`
(acrescente `--build` para reconstruir). Aprove o cadastro do simulador e
confirme o endereço `agente-a2:8102` e uma resposta no chat. Durante o
retorno, inicie A1 e A3 por nome para que a inicialização padrão não suba o
A2 real de novo. Preserve os volumes do A2 real para uma troca futura.

As suítes de integração e E2E legadas que configuram cenários em
`/api/config` do simulador exigem um laboratório com o perfil de retorno e
os modelos simulados. Para validar o A2 real, use o chat do A0, seu painel
de tráfego e a API interna do agente.
