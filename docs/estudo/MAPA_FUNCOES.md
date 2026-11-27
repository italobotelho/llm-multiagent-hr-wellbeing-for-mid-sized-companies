# Mapa de funções

A revisão de referência é `1e7a9b6`. O [manual do A0](MANUAL_ORQUESTRADOR_A0.md) explica os fluxos e o [dicionário de arquivos](DICIONARIO_ARQUIVOS.md) detalha cada fonte. Use a busca do editor pelo símbolo ou clique na linha de entrada.

## Pontos de entrada por fluxo

| Fluxo | Caminho de leitura |
|---|---|
| Requisição web e sessão | [`a0.principal.Sessao.dispatch`](../../servicos/a0/principal.py#L60) → [`a0.autenticacao.sessao.carregar`](../../servicos/a0/autenticacao/sessao.py#L27) → [`a0.autenticacao.permissoes.exigir`](../../servicos/a0/autenticacao/permissoes.py#L34) |
| Chat do funcionário | [`a0.web.funcionario.chat_mensagem`](../../servicos/a0/web/funcionario.py#L100) → [`a0.grafo.conversa.conversar`](../../servicos/a0/grafo/conversa.py#L393) → [`a0.grafo.conversa.no_classificar`](../../servicos/a0/grafo/conversa.py#L97) → [`a0.grafo.conversa.despachar`](../../servicos/a0/grafo/conversa.py#L225) |
| Formulário e reações do A3 | [`a0.web.funcionario.registrar_ausencia`](../../servicos/a0/web/funcionario.py#L154) → [`a0.casos.estados.abrir`](../../servicos/a0/casos/estados.py#L62) → [`a0.agentes.cliente.despachar`](../../servicos/a0/agentes/cliente.py#L59) → [`a0.casos.processador.aplicar`](../../servicos/a0/casos/processador.py#L113) → [`a0.casos.processador.executar_reacoes`](../../servicos/a0/casos/processador.py#L167) |
| Resultado assíncrono | [`a0.api.agentes.receber_resultado`](../../servicos/a0/api/agentes.py#L43) → [`a0.agentes.resultados.receber`](../../servicos/a0/agentes/resultados.py#L26) → [`a0.casos.processador.resultado_assincrono`](../../servicos/a0/casos/processador.py#L229) → [`a0.grafo.conversa.retomar_se_esperando`](../../servicos/a0/grafo/conversa.py#L414) |
| Consulta e ação do RH | [`a0.web.rh_chat.mensagem`](../../servicos/a0/web/rh_chat.py#L51) → [`a0.chat_rh.servico.responder`](../../servicos/a0/chat_rh/servico.py#L128) → [`a0.chat_rh.servico.executar`](../../servicos/a0/chat_rh/servico.py#L150) |
| Entrega pendente | [`a0.agendador.jobs.job_entregas`](../../servicos/a0/agendador/jobs.py#L20) → [`a0.entrega.servico.entregar_pendentes`](../../servicos/a0/entrega/servico.py#L175) → [`a0.entrega.servico.enviar_email`](../../servicos/a0/entrega/servico.py#L144) |

## Índice por subsistema

O índice inclui funções, classes, métodos e funções internas dos módulos selecionados. Rotas vêm dos decoradores literais. A coluna de chamadas mostra referências diretas resolvidas por análise estática nesses módulos. Registro via FastAPI, dispatch por dicionário, funções registradas como nós, callbacks, biblioteca e imports dinâmicos podem exigir seguir o manual. A ausência de referência direta na tabela não indica falta de uso.


### Inicialização e serviços comuns do A0

#### [`servicos/a0/arquivos.py`](../../servicos/a0/arquivos.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`salvar`](../../servicos/a0/arquivos.py#L23) (23–40) | — | [`funcionario.chat_mensagem`](../../servicos/a0/web/funcionario.py#L100), [`funcionario.registrar_ausencia`](../../servicos/a0/web/funcionario.py#L154) |
| [`servir`](../../servicos/a0/arquivos.py#L43) (43–53) | — | [`funcionario.chat_arquivo`](../../servicos/a0/web/funcionario.py#L138), [`rh_fila.anexo`](../../servicos/a0/web/rh_fila.py#L62) |

#### [`servicos/a0/auditoria.py`](../../servicos/a0/auditoria.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`acesso`](../../servicos/a0/auditoria.py#L13) (13–17) | — | [`rotas.aceitar_privacidade`](../../servicos/a0/autenticacao/rotas.py#L97), [`rotas.entrar`](../../servicos/a0/autenticacao/rotas.py#L43), [`rotas.sair`](../../servicos/a0/autenticacao/rotas.py#L81), [`rotas.trocar_senha`](../../servicos/a0/autenticacao/rotas.py#L111), [`servico.executar`](../../servicos/a0/chat_rh/servico.py#L150), [`admin.desbloquear`](../../servicos/a0/web/admin.py#L130), [`admin.restaurar`](../../servicos/a0/web/admin.py#L393), [`funcionario.confirmar_email`](../../servicos/a0/web/funcionario.py#L270), [`funcionario.pedir_troca_email`](../../servicos/a0/web/funcionario.py#L251), [`funcionario.salvar_contato`](../../servicos/a0/web/funcionario.py#L237), [`rh.baixa_original`](../../servicos/a0/web/rh.py#L87), [`rh.ficha`](../../servicos/a0/web/rh.py#L302), [`rh.retomar`](../../servicos/a0/web/rh.py#L106), [`rh_fila.anexo`](../../servicos/a0/web/rh_fila.py#L62), [`rh_fila.decidir`](../../servicos/a0/web/rh_fila.py#L98) |
| [`historico`](../../servicos/a0/auditoria.py#L20) (20–25) | — | [`cadastro.aprovar`](../../servicos/a0/agentes/cadastro.py#L86), [`cadastro.desativar`](../../servicos/a0/agentes/cadastro.py#L95), [`cadastro.editar`](../../servicos/a0/agentes/cadastro.py#L111), [`cadastro.gerar_codigo`](../../servicos/a0/agentes/cadastro.py#L120), [`cadastro.reativar`](../../servicos/a0/agentes/cadastro.py#L101), [`cadastro.registrar`](../../servicos/a0/agentes/cadastro.py#L37), [`admin.criar_usuario`](../../servicos/a0/web/admin.py#L64), [`admin.desbloquear`](../../servicos/a0/web/admin.py#L130), [`admin.editar_usuario`](../../servicos/a0/web/admin.py#L101), [`admin.excluir_assunto`](../../servicos/a0/web/admin.py#L224), [`admin.executar_job`](../../servicos/a0/web/admin.py#L366), [`admin.mover_assunto`](../../servicos/a0/web/admin.py#L208), [`admin.redefinir_senha`](../../servicos/a0/web/admin.py#L138), [`admin.restaurar`](../../servicos/a0/web/admin.py#L393), [`admin.salvar_assunto`](../../servicos/a0/web/admin.py#L177), [`admin.salvar_groq`](../../servicos/a0/web/admin.py#L255), [`admin.salvar_job`](../../servicos/a0/web/admin.py#L347), [`admin.salvar_parametro`](../../servicos/a0/web/admin.py#L310), [`admin.salvar_smtp`](../../servicos/a0/web/admin.py#L279), [`rh.ativar_clinica`](../../servicos/a0/web/rh.py#L192), [`rh.ativar_profissional`](../../servicos/a0/web/rh.py#L167), [`rh.importar_csv`](../../servicos/a0/web/rh.py#L200), [`rh.salvar_clinica`](../../servicos/a0/web/rh.py#L175), [`rh.salvar_modelo`](../../servicos/a0/web/rh.py#L257), [`rh.salvar_profissional`](../../servicos/a0/web/rh.py#L148), [`rh_fila._adicionar_a_lista`](../../servicos/a0/web/rh_fila.py#L72) |

#### [`servicos/a0/bd.py`](../../servicos/a0/bd.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`engine`](../../servicos/a0/bd.py#L17) (17–18) | — | [`bd.executar`](../../servicos/a0/bd.py#L45), [`bd.linhas`](../../servicos/a0/bd.py#L27), [`bd.transacao`](../../servicos/a0/bd.py#L22) |
| [`transacao`](../../servicos/a0/bd.py#L22) (22–24) | — | [`jobs.job_confirmacoes`](../../servicos/a0/agendador/jobs.py#L30), [`cadastro.aprovar`](../../servicos/a0/agentes/cadastro.py#L86), [`cadastro.desativar`](../../servicos/a0/agentes/cadastro.py#L95), [`cadastro.editar`](../../servicos/a0/agentes/cadastro.py#L111), [`cadastro.gerar_codigo`](../../servicos/a0/agentes/cadastro.py#L120), [`cadastro.reativar`](../../servicos/a0/agentes/cadastro.py#L101), [`cadastro.registrar`](../../servicos/a0/agentes/cadastro.py#L37), [`resultados.receber`](../../servicos/a0/agentes/resultados.py#L26), [`processador.aplicar`](../../servicos/a0/casos/processador.py#L113), [`processador.tarefa_expirada`](../../servicos/a0/casos/processador.py#L244), [`conversa.abrir_ou_carregar_caso`](../../servicos/a0/grafo/conversa.py#L180), [`conversa.responder_a0`](../../servicos/a0/grafo/conversa.py#L125), [`mensagens.nova_conversa`](../../servicos/a0/grafo/mensagens.py#L22), [`admin.criar_usuario`](../../servicos/a0/web/admin.py#L64), [`admin.editar_usuario`](../../servicos/a0/web/admin.py#L101), [`admin.excluir_assunto`](../../servicos/a0/web/admin.py#L224), [`admin.mover_assunto`](../../servicos/a0/web/admin.py#L208), [`admin.salvar_assunto`](../../servicos/a0/web/admin.py#L177), [`admin.salvar_groq`](../../servicos/a0/web/admin.py#L255), [`admin.salvar_job`](../../servicos/a0/web/admin.py#L347), [`admin.salvar_parametro`](../../servicos/a0/web/admin.py#L310), [`admin.salvar_smtp`](../../servicos/a0/web/admin.py#L279), [`funcionario.confirmar_email`](../../servicos/a0/web/funcionario.py#L270), [`funcionario.pedir_ao_rh`](../../servicos/a0/web/funcionario.py#L300), [`funcionario.registrar_ausencia`](../../servicos/a0/web/funcionario.py#L154), [`mensagens.nova`](../../servicos/a0/web/mensagens.py#L91), [`mensagens.responder`](../../servicos/a0/web/mensagens.py#L78), [`rh.ativar_clinica`](../../servicos/a0/web/rh.py#L192), [`rh.ativar_profissional`](../../servicos/a0/web/rh.py#L167), [`rh.importar_csv`](../../servicos/a0/web/rh.py#L200), [`rh.retomar`](../../servicos/a0/web/rh.py#L106), [`rh.salvar_clinica`](../../servicos/a0/web/rh.py#L175), [`rh.salvar_modelo`](../../servicos/a0/web/rh.py#L257), [`rh.salvar_profissional`](../../servicos/a0/web/rh.py#L148), [`rh_fila._adicionar_a_lista`](../../servicos/a0/web/rh_fila.py#L72), [`rh_fila.avisar_nova_mensagem_rh`](../../servicos/a0/web/rh_fila.py#L176), [`rh_fila.nova_rh`](../../servicos/a0/web/rh_fila.py#L217), [`rh_fila.responder_rh`](../../servicos/a0/web/rh_fila.py#L192) |
| [`linhas`](../../servicos/a0/bd.py#L27) (27–32) | — | [`agenda.reprogramar`](../../servicos/a0/agendador/agenda.py#L50), [`jobs.job_confirmacoes`](../../servicos/a0/agendador/jobs.py#L30), [`cadastro.agente_do_token`](../../servicos/a0/agentes/cadastro.py#L67), [`cadastro.listar`](../../servicos/a0/agentes/cadastro.py#L23), [`resultados.expirar_vencidas`](../../servicos/a0/agentes/resultados.py#L60), [`sessao.carregar`](../../servicos/a0/autenticacao/sessao.py#L27), [`bd.linha`](../../servicos/a0/bd.py#L35), [`servico.destinatarios`](../../servicos/a0/entrega/servico.py#L28), [`servico.entregar_pendentes`](../../servicos/a0/entrega/servico.py#L175), [`conversa.responder_a0`](../../servicos/a0/grafo/conversa.py#L125), [`mensagens.ultimas`](../../servicos/a0/grafo/mensagens.py#L54), [`parametros._todos`](../../servicos/a0/parametros.py#L17), [`assuntos.recarregar`](../../servicos/a0/roteamento/assuntos.py#L28), [`admin._jobs`](../../servicos/a0/web/admin.py#L332), [`admin._usuarios`](../../servicos/a0/web/admin.py#L34), [`admin.form_usuario`](../../servicos/a0/web/admin.py#L91), [`admin.tela_historico`](../../servicos/a0/web/admin.py#L377), [`admin.tela_integracoes`](../../servicos/a0/web/admin.py#L243), [`admin.tela_usuarios`](../../servicos/a0/web/admin.py#L50), [`admin_agentes._consulta_trafego`](../../servicos/a0/web/admin_agentes.py#L108), [`dashboard.dados_aba`](../../servicos/a0/web/dashboard.py#L82), [`dashboard.tela_dashboard`](../../servicos/a0/web/dashboard.py#L170), [`funcionario._ctx_chat`](../../servicos/a0/web/funcionario.py#L70), [`funcionario.tela_atestados`](../../servicos/a0/web/funcionario.py#L206), [`funcionario.tela_inicio`](../../servicos/a0/web/funcionario.py#L46), [`mensagens._avisos`](../../servicos/a0/web/mensagens.py#L23), [`mensagens._conversa`](../../servicos/a0/web/mensagens.py#L36), [`mensagens._conversas`](../../servicos/a0/web/mensagens.py#L29), [`rh._caso_completo`](../../servicos/a0/web/rh.py#L71), [`rh.ficha`](../../servicos/a0/web/rh.py#L302), [`rh.inicio_rh`](../../servicos/a0/web/rh.py#L36), [`rh.tela_alertas`](../../servicos/a0/web/rh.py#L116), [`rh.tela_casos`](../../servicos/a0/web/rh.py#L55), [`rh.tela_colaboradores`](../../servicos/a0/web/rh.py#L278), [`rh.tela_modelos`](../../servicos/a0/web/rh.py#L230), [`rh.tela_referencias`](../../servicos/a0/web/rh.py#L139), [`rh_fila._caixa`](../../servicos/a0/web/rh_fila.py#L136), [`rh_fila._caso`](../../servicos/a0/web/rh_fila.py#L39), [`rh_fila._conversa_rh`](../../servicos/a0/web/rh_fila.py#L145), [`rh_fila._fila`](../../servicos/a0/web/rh_fila.py#L30) |
| [`linha`](../../servicos/a0/bd.py#L35) (35–37) | — | [`cadastro._codigo_valido`](../../servicos/a0/agentes/cadastro.py#L31), [`cadastro.editar`](../../servicos/a0/agentes/cadastro.py#L111), [`cadastro.obter`](../../servicos/a0/agentes/cadastro.py#L27), [`cadastro.registrar`](../../servicos/a0/agentes/cadastro.py#L37), [`resultados.receber`](../../servicos/a0/agentes/resultados.py#L26), [`agentes.baixar_arquivo`](../../servicos/a0/api/agentes.py#L65), [`arquivos.salvar`](../../servicos/a0/arquivos.py#L23), [`arquivos.servir`](../../servicos/a0/arquivos.py#L43), [`rotas.entrar`](../../servicos/a0/autenticacao/rotas.py#L43), [`sessao.carregar`](../../servicos/a0/autenticacao/sessao.py#L27), [`bd.valor`](../../servicos/a0/bd.py#L40), [`processador.caso`](../../servicos/a0/casos/processador.py#L32), [`processador.tarefa`](../../servicos/a0/casos/processador.py#L28), [`servico._propor_acao`](../../servicos/a0/chat_rh/servico.py#L100), [`servico.executar`](../../servicos/a0/chat_rh/servico.py#L150), [`servico.entregar_simples`](../../servicos/a0/entrega/servico.py#L118), [`servico.enviar_email`](../../servicos/a0/entrega/servico.py#L144), [`conversa.abrir_ou_carregar_caso`](../../servicos/a0/grafo/conversa.py#L180), [`mensagens.conversa_ativa`](../../servicos/a0/grafo/mensagens.py#L16), [`mensagens.nova_conversa`](../../servicos/a0/grafo/mensagens.py#L22), [`mensagens.por_thread`](../../servicos/a0/grafo/mensagens.py#L32), [`llm.config`](../../servicos/a0/llm.py#L56), [`modelos_mensagem.texto`](../../servicos/a0/modelos_mensagem.py#L10), [`admin.editar_usuario`](../../servicos/a0/web/admin.py#L101), [`admin.excluir_assunto`](../../servicos/a0/web/admin.py#L224), [`admin.form_assunto`](../../servicos/a0/web/admin.py#L163), [`admin.form_usuario`](../../servicos/a0/web/admin.py#L91), [`admin.salvar_assunto`](../../servicos/a0/web/admin.py#L177), [`admin.salvar_groq`](../../servicos/a0/web/admin.py#L255), [`admin.salvar_job`](../../servicos/a0/web/admin.py#L347), [`admin.salvar_parametro`](../../servicos/a0/web/admin.py#L310), [`admin_agentes.detalhe_trafego`](../../servicos/a0/web/admin_agentes.py#L147), [`admin_agentes.verificar_saude`](../../servicos/a0/web/admin_agentes.py#L155), [`dashboard.dados_aba`](../../servicos/a0/web/dashboard.py#L82), [`funcionario._colaborador`](../../servicos/a0/web/funcionario.py#L39), [`funcionario._ctx_dados`](../../servicos/a0/web/funcionario.py#L224), [`funcionario.confirmar_email`](../../servicos/a0/web/funcionario.py#L270), [`funcionario.salvar_contato`](../../servicos/a0/web/funcionario.py#L237), [`mensagens._conversa`](../../servicos/a0/web/mensagens.py#L36), [`mensagens.ver_aviso`](../../servicos/a0/web/mensagens.py#L60), [`rh.editar_modelo`](../../servicos/a0/web/rh.py#L236), [`rh.ficha`](../../servicos/a0/web/rh.py#L302), [`rh.inicio_rh`](../../servicos/a0/web/rh.py#L36), [`rh.salvar_modelo`](../../servicos/a0/web/rh.py#L257), [`rh.salvar_profissional`](../../servicos/a0/web/rh.py#L148), [`rh_fila._caso`](../../servicos/a0/web/rh_fila.py#L39), [`rh_fila._conversa_rh`](../../servicos/a0/web/rh_fila.py#L145), [`rh_fila.anexo`](../../servicos/a0/web/rh_fila.py#L62), [`rh_fila.nova_rh`](../../servicos/a0/web/rh_fila.py#L217) |
| [`valor`](../../servicos/a0/bd.py#L40) (40–42) | — | [`cadastro.sinal`](../../servicos/a0/agentes/cadastro.py#L78), [`cadastro.token`](../../servicos/a0/agentes/cadastro.py#L131), [`agentes.receber_resultado`](../../servicos/a0/api/agentes.py#L43), [`rotas.trocar_senha`](../../servicos/a0/autenticacao/rotas.py#L111), [`estados.abrir`](../../servicos/a0/casos/estados.py#L62), [`estados.mover`](../../servicos/a0/casos/estados.py#L45), [`processador._abrir_conversa_rh`](../../servicos/a0/casos/processador.py#L64), [`processador._atualizar_caso`](../../servicos/a0/casos/processador.py#L36), [`processador.tarefa_expirada`](../../servicos/a0/casos/processador.py#L244), [`email.config_smtp`](../../servicos/a0/entrega/email.py#L14), [`servico.enfileirar`](../../servicos/a0/entrega/servico.py#L72), [`servico.enviar_email`](../../servicos/a0/entrega/servico.py#L144), [`servico.motivo_espera`](../../servicos/a0/entrega/servico.py#L51), [`conversa.conversar`](../../servicos/a0/grafo/conversa.py#L393), [`conversa.responder_a0`](../../servicos/a0/grafo/conversa.py#L125), [`mensagens.publicar`](../../servicos/a0/grafo/mensagens.py#L36), [`principal.saude`](../../servicos/a0/principal.py#L113), [`admin._admins_ativos`](../../servicos/a0/web/admin.py#L59), [`admin.criar_usuario`](../../servicos/a0/web/admin.py#L64), [`admin.desbloquear`](../../servicos/a0/web/admin.py#L130), [`admin.redefinir_senha`](../../servicos/a0/web/admin.py#L138), [`admin.salvar_smtp`](../../servicos/a0/web/admin.py#L279), [`admin_agentes.tela_trafego`](../../servicos/a0/web/admin_agentes.py#L130), [`admin_agentes.verificar_saude`](../../servicos/a0/web/admin_agentes.py#L155), [`funcionario.chat_arquivo`](../../servicos/a0/web/funcionario.py#L138), [`funcionario.pedir_ao_rh`](../../servicos/a0/web/funcionario.py#L300), [`mensagens.nova`](../../servicos/a0/web/mensagens.py#L91), [`rh_fila.avisar_nova_mensagem_rh`](../../servicos/a0/web/rh_fila.py#L176), [`rh_fila.nova_rh`](../../servicos/a0/web/rh_fila.py#L217), [`rh_fila.responder_rh`](../../servicos/a0/web/rh_fila.py#L192), [`visual.contadores`](../../servicos/a0/web/visual.py#L116) |
| [`executar`](../../servicos/a0/bd.py#L45) (45–49) | — | [`agenda.executar`](../../servicos/a0/agendador/agenda.py#L30), [`jobs.job_limpeza`](../../servicos/a0/agendador/jobs.py#L90), [`cadastro.aprovar`](../../servicos/a0/agentes/cadastro.py#L86), [`cadastro.desativar`](../../servicos/a0/agentes/cadastro.py#L95), [`cadastro.editar`](../../servicos/a0/agentes/cadastro.py#L111), [`cadastro.gerar_codigo`](../../servicos/a0/agentes/cadastro.py#L120), [`cadastro.reativar`](../../servicos/a0/agentes/cadastro.py#L101), [`cadastro.registrar`](../../servicos/a0/agentes/cadastro.py#L37), [`cadastro.sinal`](../../servicos/a0/agentes/cadastro.py#L78), [`cliente._atualizar`](../../servicos/a0/agentes/cliente.py#L52), [`cliente._registrar`](../../servicos/a0/agentes/cliente.py#L45), [`resultados.receber`](../../servicos/a0/agentes/resultados.py#L26), [`auditoria.acesso`](../../servicos/a0/auditoria.py#L13), [`auditoria.historico`](../../servicos/a0/auditoria.py#L20), [`rotas.aceitar_privacidade`](../../servicos/a0/autenticacao/rotas.py#L97), [`rotas.entrar`](../../servicos/a0/autenticacao/rotas.py#L43), [`rotas.trocar_senha`](../../servicos/a0/autenticacao/rotas.py#L111), [`sessao.carregar`](../../servicos/a0/autenticacao/sessao.py#L27), [`sessao.criar`](../../servicos/a0/autenticacao/sessao.py#L17), [`sessao.encerrar`](../../servicos/a0/autenticacao/sessao.py#L46), [`sessao.encerrar_do_usuario`](../../servicos/a0/autenticacao/sessao.py#L51), [`estados.abrir`](../../servicos/a0/casos/estados.py#L62), [`estados.mover`](../../servicos/a0/casos/estados.py#L45), [`processador._abrir_conversa_rh`](../../servicos/a0/casos/processador.py#L64), [`processador._atualizar_caso`](../../servicos/a0/casos/processador.py#L36), [`processador._registrar_baixa`](../../servicos/a0/casos/processador.py#L195), [`processador.aplicar`](../../servicos/a0/casos/processador.py#L113), [`processador.regras_de_entrada`](../../servicos/a0/casos/processador.py#L91), [`servico.executar`](../../servicos/a0/chat_rh/servico.py#L150), [`servico.enfileirar`](../../servicos/a0/entrega/servico.py#L72), [`servico.entregar_pendentes`](../../servicos/a0/entrega/servico.py#L175), [`servico.entregar_simples`](../../servicos/a0/entrega/servico.py#L118), [`servico.enviar_email`](../../servicos/a0/entrega/servico.py#L144), [`servico.marcar_lida`](../../servicos/a0/entrega/servico.py#L187), [`conversa.abrir_ou_carregar_caso`](../../servicos/a0/grafo/conversa.py#L180), [`conversa.enfileirar_entrega`](../../servicos/a0/grafo/conversa.py#L301), [`conversa.responder_a0`](../../servicos/a0/grafo/conversa.py#L125), [`mensagens.concluir_espera`](../../servicos/a0/grafo/mensagens.py#L47), [`mensagens.nova_conversa`](../../servicos/a0/grafo/mensagens.py#L22), [`mensagens.publicar`](../../servicos/a0/grafo/mensagens.py#L36), [`llm.testar_conexao`](../../servicos/a0/llm.py#L143), [`admin.criar_usuario`](../../servicos/a0/web/admin.py#L64), [`admin.editar_usuario`](../../servicos/a0/web/admin.py#L101), [`admin.excluir_assunto`](../../servicos/a0/web/admin.py#L224), [`admin.mover_assunto`](../../servicos/a0/web/admin.py#L208), [`admin.salvar_assunto`](../../servicos/a0/web/admin.py#L177), [`admin.salvar_groq`](../../servicos/a0/web/admin.py#L255), [`admin.salvar_job`](../../servicos/a0/web/admin.py#L347), [`admin.salvar_parametro`](../../servicos/a0/web/admin.py#L310), [`admin.salvar_smtp`](../../servicos/a0/web/admin.py#L279), [`admin.testar_smtp`](../../servicos/a0/web/admin.py#L290), [`funcionario.confirmar_email`](../../servicos/a0/web/funcionario.py#L270), [`funcionario.pedir_ao_rh`](../../servicos/a0/web/funcionario.py#L300), [`funcionario.pedir_troca_email`](../../servicos/a0/web/funcionario.py#L251), [`funcionario.registrar_ausencia`](../../servicos/a0/web/funcionario.py#L154), [`funcionario.salvar_contato`](../../servicos/a0/web/funcionario.py#L237), [`mensagens.nova`](../../servicos/a0/web/mensagens.py#L91), [`mensagens.responder`](../../servicos/a0/web/mensagens.py#L78), [`mensagens.tela_mensagens`](../../servicos/a0/web/mensagens.py#L46), [`mensagens.ver_conversa`](../../servicos/a0/web/mensagens.py#L71), [`rh.ativar_clinica`](../../servicos/a0/web/rh.py#L192), [`rh.ativar_profissional`](../../servicos/a0/web/rh.py#L167), [`rh.importar_csv`](../../servicos/a0/web/rh.py#L200), [`rh.salvar_clinica`](../../servicos/a0/web/rh.py#L175), [`rh.salvar_modelo`](../../servicos/a0/web/rh.py#L257), [`rh.salvar_profissional`](../../servicos/a0/web/rh.py#L148), [`rh_fila._adicionar_a_lista`](../../servicos/a0/web/rh_fila.py#L72), [`rh_fila.decidir`](../../servicos/a0/web/rh_fila.py#L98), [`rh_fila.fechar_rh`](../../servicos/a0/web/rh_fila.py#L211), [`rh_fila.responder_rh`](../../servicos/a0/web/rh_fila.py#L192), [`rh_fila.ver_conversa_rh`](../../servicos/a0/web/rh_fila.py#L171) |

#### [`servicos/a0/fundo.py`](../../servicos/a0/fundo.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_seguro`](../../servicos/a0/fundo.py#L15) (15–19) | — | [`fundo.enviar`](../../servicos/a0/fundo.py#L22) |
| [`enviar`](../../servicos/a0/fundo.py#L22) (22–26) | — | [`processador.aplicar`](../../servicos/a0/casos/processador.py#L113), [`servico.mandar_emails`](../../servicos/a0/entrega/servico.py#L112), [`rh_fila.avisar_nova_mensagem_rh`](../../servicos/a0/web/rh_fila.py#L176) |

#### [`servicos/a0/llm.py`](../../servicos/a0/llm.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`LLMIndisponivel`](../../servicos/a0/llm.py#L33) (33–34) | O LLM não respondeu (sem cota, chave inválida, fora do ar ou demorou demais). | [`llm._chamar`](../../servicos/a0/llm.py#L86) |
| [`ClassificacaoAssunto`](../../servicos/a0/llm.py#L37) (37–40) | Classe | — |
| [`ClassificacaoRH`](../../servicos/a0/llm.py#L43) (43–46) | Classe | — |
| [`DecisaoExcecao`](../../servicos/a0/llm.py#L49) (49–53) | Classe | — |
| [`config`](../../servicos/a0/llm.py#L56) (56–65) | — | [`llm._chamar`](../../servicos/a0/llm.py#L86), [`llm.estado`](../../servicos/a0/llm.py#L68), [`llm.testar_conexao`](../../servicos/a0/llm.py#L143) |
| [`estado`](../../servicos/a0/llm.py#L68) (68–76) | — | [`llm._chamar`](../../servicos/a0/llm.py#L86), [`admin.tela_integracoes`](../../servicos/a0/web/admin.py#L243), [`admin_agentes.verificar_saude`](../../servicos/a0/web/admin_agentes.py#L155) |
| [`_registrar`](../../servicos/a0/llm.py#L79) (79–83) | — | [`llm._chamar`](../../servicos/a0/llm.py#L86) |
| [`_chamar`](../../servicos/a0/llm.py#L86) (86–112) | Chamada com saída estruturada validada por Pydantic. Devolve (objeto, modelo) ou None no modo falso. | [`llm.classificar_assunto`](../../servicos/a0/llm.py#L115), [`llm.classificar_intencao_rh`](../../servicos/a0/llm.py#L125), [`llm.decidir_excecao`](../../servicos/a0/llm.py#L132) |
| [`classificar_assunto`](../../servicos/a0/llm.py#L115) (115–122) | — | [`classificar.classificar`](../../servicos/a0/roteamento/classificar.py#L37) |
| [`classificar_intencao_rh`](../../servicos/a0/llm.py#L125) (125–129) | — | [`servico.intencao`](../../servicos/a0/chat_rh/servico.py#L37) |
| [`decidir_excecao`](../../servicos/a0/llm.py#L132) (132–140) | — | [`processador.decidir_divergencia`](../../servicos/a0/casos/processador.py#L75) |
| [`testar_conexao`](../../servicos/a0/llm.py#L143) (143–163) | Lista os modelos em {url_base}/models e confere os configurados. Grava o resultado na integração. | [`admin.testar_groq`](../../servicos/a0/web/admin.py#L273) |

#### [`servicos/a0/modelos_mensagem.py`](../../servicos/a0/modelos_mensagem.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`texto`](../../servicos/a0/modelos_mensagem.py#L10) (10–15) | — | [`jobs.job_confirmacoes`](../../servicos/a0/agendador/jobs.py#L30), [`conversa.responder_a0`](../../servicos/a0/grafo/conversa.py#L125), [`funcionario.confirmar_email`](../../servicos/a0/web/funcionario.py#L270), [`funcionario.pedir_troca_email`](../../servicos/a0/web/funcionario.py#L251) |

#### [`servicos/a0/parametros.py`](../../servicos/a0/parametros.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_todos`](../../servicos/a0/parametros.py#L17) (17–21) | — | [`parametros.obter`](../../servicos/a0/parametros.py#L24), [`parametros.todos`](../../servicos/a0/parametros.py#L38) |
| [`obter`](../../servicos/a0/parametros.py#L24) (24–35) | — | [`jobs.job_confirmacoes`](../../servicos/a0/agendador/jobs.py#L30), [`arquivos.salvar`](../../servicos/a0/arquivos.py#L23), [`rotas.aceitar_privacidade`](../../servicos/a0/autenticacao/rotas.py#L97), [`rotas.entrar`](../../servicos/a0/autenticacao/rotas.py#L43), [`sessao.criar`](../../servicos/a0/autenticacao/sessao.py#L17), [`servico.entregar_pendentes`](../../servicos/a0/entrega/servico.py#L175), [`servico.enviar_email`](../../servicos/a0/entrega/servico.py#L144), [`admin.criar_usuario`](../../servicos/a0/web/admin.py#L64), [`admin.redefinir_senha`](../../servicos/a0/web/admin.py#L138) |
| [`todos`](../../servicos/a0/parametros.py#L38) (38–39) | — | [`admin.tela_parametros`](../../servicos/a0/web/admin.py#L304) |
| [`limpar_cache`](../../servicos/a0/parametros.py#L42) (42–43) | — | [`admin.restaurar`](../../servicos/a0/web/admin.py#L393), [`admin.salvar_parametro`](../../servicos/a0/web/admin.py#L310), [`admin.tela_parametros`](../../servicos/a0/web/admin.py#L304) |

#### [`servicos/a0/principal.py`](../../servicos/a0/principal.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`ciclo`](../../servicos/a0/principal.py#L36) (36–51) | — | — |
| [`Sessao`](../../servicos/a0/principal.py#L59) (59–72) | Classe | — |
| [`Sessao.dispatch`](../../servicos/a0/principal.py#L60) (60–72) | — | — |
| [`_eh_api`](../../servicos/a0/principal.py#L78) (78–79) | — | [`principal._http`](../../servicos/a0/principal.py#L100), [`principal._precisa_entrar`](../../servicos/a0/principal.py#L83) |
| [`_precisa_entrar`](../../servicos/a0/principal.py#L83) (83–89) | — | — |
| [`_precisa_completar`](../../servicos/a0/principal.py#L93) (93–96) | — | — |
| [`_http`](../../servicos/a0/principal.py#L100) (100–109) | — | — |
| [`saude`](../../servicos/a0/principal.py#L113) (113–119) | `GET /saude` | — |

#### [`servicos/a0/seguranca.py`](../../servicos/a0/seguranca.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_assinar`](../../servicos/a0/seguranca.py#L17) (17–19) | — | [`seguranca.conferir`](../../servicos/a0/seguranca.py#L28), [`seguranca.gerar`](../../servicos/a0/seguranca.py#L22) |
| [`gerar`](../../servicos/a0/seguranca.py#L22) (22–25) | — | [`agentes.link_arquivo`](../../servicos/a0/api/agentes.py#L59), [`servico.link_lida`](../../servicos/a0/entrega/servico.py#L140) |
| [`conferir`](../../servicos/a0/seguranca.py#L28) (28–38) | — | [`agentes.baixar_arquivo`](../../servicos/a0/api/agentes.py#L65), [`mensagens.lida_por_email`](../../servicos/a0/web/mensagens.py#L106) |
| [`aleatorio`](../../servicos/a0/seguranca.py#L41) (41–42) | — | [`cadastro.gerar_codigo`](../../servicos/a0/agentes/cadastro.py#L120), [`cadastro.registrar`](../../servicos/a0/agentes/cadastro.py#L37), [`rotas.tela_entrar`](../../servicos/a0/autenticacao/rotas.py#L33), [`sessao.criar`](../../servicos/a0/autenticacao/sessao.py#L17) |
| [`sha256`](../../servicos/a0/seguranca.py#L45) (45–46) | — | [`cadastro._codigo_valido`](../../servicos/a0/agentes/cadastro.py#L31), [`cadastro.gerar_codigo`](../../servicos/a0/agentes/cadastro.py#L120), [`sessao.carregar`](../../servicos/a0/autenticacao/sessao.py#L27), [`sessao.criar`](../../servicos/a0/autenticacao/sessao.py#L17), [`sessao.encerrar`](../../servicos/a0/autenticacao/sessao.py#L46), [`funcionario.confirmar_email`](../../servicos/a0/web/funcionario.py#L270), [`funcionario.pedir_troca_email`](../../servicos/a0/web/funcionario.py#L251) |


### Autenticação e autorização

#### [`servicos/a0/autenticacao/permissoes.py`](../../servicos/a0/autenticacao/permissoes.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`PrecisaEntrar`](../../servicos/a0/autenticacao/permissoes.py#L19) (19–20) | Sem sessão: páginas vão para /entrar; HTMX recebe HX-Redirect. | [`permissoes.exigir.dependencia`](../../servicos/a0/autenticacao/permissoes.py#L35) |
| [`PrecisaCompletar`](../../servicos/a0/autenticacao/permissoes.py#L23) (23–27) | Sessão válida, mas falta trocar a senha ou aceitar o aviso de privacidade. | [`permissoes.exigir.dependencia`](../../servicos/a0/autenticacao/permissoes.py#L35) |
| [`PrecisaCompletar.__init__`](../../servicos/a0/autenticacao/permissoes.py#L26) (26–27) | — | — |
| [`usuario_atual`](../../servicos/a0/autenticacao/permissoes.py#L30) (30–31) | — | [`permissoes.csrf`](../../servicos/a0/autenticacao/permissoes.py#L51), [`permissoes.exigir.dependencia`](../../servicos/a0/autenticacao/permissoes.py#L35) |
| [`exigir`](../../servicos/a0/autenticacao/permissoes.py#L34) (34–48) | — | [`rotas.aceitar_privacidade`](../../servicos/a0/autenticacao/rotas.py#L97), [`rotas.tela_privacidade`](../../servicos/a0/autenticacao/rotas.py#L92), [`rotas.tela_trocar_senha`](../../servicos/a0/autenticacao/rotas.py#L106), [`rotas.trocar_senha`](../../servicos/a0/autenticacao/rotas.py#L111), [`funcionario.chat_arquivo`](../../servicos/a0/web/funcionario.py#L138), [`inicio.inicio`](../../servicos/a0/web/inicio.py#L15) |
| [`exigir.dependencia`](../../servicos/a0/autenticacao/permissoes.py#L35) (35–46) | — | — |
| [`csrf`](../../servicos/a0/autenticacao/permissoes.py#L51) (51–62) | — | — |

#### [`servicos/a0/autenticacao/rotas.py`](../../servicos/a0/autenticacao/rotas.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_ip`](../../servicos/a0/autenticacao/rotas.py#L24) (24–25) | — | [`rotas.aceitar_privacidade`](../../servicos/a0/autenticacao/rotas.py#L97), [`rotas.entrar`](../../servicos/a0/autenticacao/rotas.py#L43), [`rotas.sair`](../../servicos/a0/autenticacao/rotas.py#L81), [`rotas.trocar_senha`](../../servicos/a0/autenticacao/rotas.py#L111) |
| [`_cookie_seguro`](../../servicos/a0/autenticacao/rotas.py#L28) (28–29) | — | [`rotas.entrar`](../../servicos/a0/autenticacao/rotas.py#L43), [`rotas.tela_entrar`](../../servicos/a0/autenticacao/rotas.py#L33) |
| [`tela_entrar`](../../servicos/a0/autenticacao/rotas.py#L33) (33–39) | `GET /entrar` | — |
| [`entrar`](../../servicos/a0/autenticacao/rotas.py#L43) (43–77) | `POST /entrar` | — |
| [`sair`](../../servicos/a0/autenticacao/rotas.py#L81) (81–88) | `POST /sair` | — |
| [`tela_privacidade`](../../servicos/a0/autenticacao/rotas.py#L92) (92–93) | `GET /privacidade` | — |
| [`aceitar_privacidade`](../../servicos/a0/autenticacao/rotas.py#L97) (97–102) | `POST /privacidade` | — |
| [`tela_trocar_senha`](../../servicos/a0/autenticacao/rotas.py#L106) (106–107) | `GET /trocar-senha` | — |
| [`trocar_senha`](../../servicos/a0/autenticacao/rotas.py#L111) (111–130) | `POST /trocar-senha` | — |

#### [`servicos/a0/autenticacao/senhas.py`](../../servicos/a0/autenticacao/senhas.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`gerar_hash`](../../servicos/a0/autenticacao/senhas.py#L11) (11–12) | — | [`rotas.trocar_senha`](../../servicos/a0/autenticacao/rotas.py#L111), [`admin.criar_usuario`](../../servicos/a0/web/admin.py#L64), [`admin.redefinir_senha`](../../servicos/a0/web/admin.py#L138) |
| [`conferir`](../../servicos/a0/autenticacao/senhas.py#L15) (15–19) | — | [`rotas.entrar`](../../servicos/a0/autenticacao/rotas.py#L43), [`rotas.trocar_senha`](../../servicos/a0/autenticacao/rotas.py#L111) |
| [`senha_aceitavel`](../../servicos/a0/autenticacao/senhas.py#L22) (22–28) | Devolve o motivo da recusa, ou None se a senha serve. | [`rotas.trocar_senha`](../../servicos/a0/autenticacao/rotas.py#L111) |

#### [`servicos/a0/autenticacao/sessao.py`](../../servicos/a0/autenticacao/sessao.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`criar`](../../servicos/a0/autenticacao/sessao.py#L17) (17–24) | — | [`rotas.entrar`](../../servicos/a0/autenticacao/rotas.py#L43) |
| [`carregar`](../../servicos/a0/autenticacao/sessao.py#L27) (27–43) | — | [`principal.Sessao.dispatch`](../../servicos/a0/principal.py#L60) |
| [`encerrar`](../../servicos/a0/autenticacao/sessao.py#L46) (46–48) | — | [`rotas.sair`](../../servicos/a0/autenticacao/rotas.py#L81) |
| [`encerrar_do_usuario`](../../servicos/a0/autenticacao/sessao.py#L51) (51–52) | — | [`admin.editar_usuario`](../../servicos/a0/web/admin.py#L101), [`admin.redefinir_senha`](../../servicos/a0/web/admin.py#L138) |


### Rotas web e renderização

#### [`servicos/a0/web/__init__.py`](../../servicos/a0/web/__init__.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`rotas_registradas`](../../servicos/a0/web/__init__.py#L8) (8–10) | — | — |

#### [`servicos/a0/web/admin.py`](../../servicos/a0/web/admin.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_aviso`](../../servicos/a0/web/admin.py#L29) (29–30) | — | [`admin._lista_assuntos`](../../servicos/a0/web/admin.py#L170), [`admin._lista_usuarios`](../../servicos/a0/web/admin.py#L55), [`admin.executar_job`](../../servicos/a0/web/admin.py#L366), [`admin.salvar_job`](../../servicos/a0/web/admin.py#L347), [`admin.salvar_parametro`](../../servicos/a0/web/admin.py#L310), [`admin.testar_groq`](../../servicos/a0/web/admin.py#L273), [`admin.testar_smtp`](../../servicos/a0/web/admin.py#L290) |
| [`_usuarios`](../../servicos/a0/web/admin.py#L34) (34–46) | — | [`admin._lista_usuarios`](../../servicos/a0/web/admin.py#L55), [`admin.tela_usuarios`](../../servicos/a0/web/admin.py#L50) |
| [`tela_usuarios`](../../servicos/a0/web/admin.py#L50) (50–52) | `GET /admin/usuarios` | — |
| [`_lista_usuarios`](../../servicos/a0/web/admin.py#L55) (55–56) | — | [`admin.criar_usuario`](../../servicos/a0/web/admin.py#L64), [`admin.desbloquear`](../../servicos/a0/web/admin.py#L130), [`admin.editar_usuario`](../../servicos/a0/web/admin.py#L101), [`admin.redefinir_senha`](../../servicos/a0/web/admin.py#L138) |
| [`_admins_ativos`](../../servicos/a0/web/admin.py#L59) (59–60) | — | [`admin.editar_usuario`](../../servicos/a0/web/admin.py#L101) |
| [`criar_usuario`](../../servicos/a0/web/admin.py#L64) (64–87) | `POST /admin/usuarios` | — |
| [`form_usuario`](../../servicos/a0/web/admin.py#L91) (91–97) | `GET /admin/usuarios/{id_usuario}` | — |
| [`editar_usuario`](../../servicos/a0/web/admin.py#L101) (101–126) | `POST /admin/usuarios/{id_usuario}` | — |
| [`desbloquear`](../../servicos/a0/web/admin.py#L130) (130–134) | `POST /admin/usuarios/{id_usuario}/desbloquear` | — |
| [`redefinir_senha`](../../servicos/a0/web/admin.py#L138) (138–143) | `POST /admin/usuarios/{id_usuario}/redefinir-senha` | — |
| [`tela_assuntos`](../../servicos/a0/web/admin.py#L151) (151–153) | `GET /admin/assuntos` | — |
| [`novo_assunto`](../../servicos/a0/web/admin.py#L157) (157–159) | `GET /admin/assuntos/novo` | — |
| [`form_assunto`](../../servicos/a0/web/admin.py#L163) (163–167) | `GET /admin/assuntos/{id_assunto}` | — |
| [`_lista_assuntos`](../../servicos/a0/web/admin.py#L170) (170–173) | — | [`admin.excluir_assunto`](../../servicos/a0/web/admin.py#L224), [`admin.mover_assunto`](../../servicos/a0/web/admin.py#L208), [`admin.salvar_assunto`](../../servicos/a0/web/admin.py#L177) |
| [`salvar_assunto`](../../servicos/a0/web/admin.py#L177) (177–204) | `POST /admin/assuntos/salvar` | — |
| [`mover_assunto`](../../servicos/a0/web/admin.py#L208) (208–220) | `POST /admin/assuntos/{id_assunto}/mover` | — |
| [`excluir_assunto`](../../servicos/a0/web/admin.py#L224) (224–231) | `POST /admin/assuntos/{id_assunto}/excluir` | — |
| [`testar_roteamento`](../../servicos/a0/web/admin.py#L235) (235–238) | `POST /admin/assuntos/testar` | — |
| [`tela_integracoes`](../../servicos/a0/web/admin.py#L243) (243–251) | `GET /admin/integracoes` | — |
| [`salvar_groq`](../../servicos/a0/web/admin.py#L255) (255–269) | `POST /admin/integracoes/groq` | — |
| [`testar_groq`](../../servicos/a0/web/admin.py#L273) (273–275) | `POST /admin/integracoes/groq/testar` | — |
| [`salvar_smtp`](../../servicos/a0/web/admin.py#L279) (279–286) | `POST /admin/integracoes/smtp` | — |
| [`testar_smtp`](../../servicos/a0/web/admin.py#L290) (290–299) | `POST /admin/integracoes/smtp/testar` | — |
| [`tela_parametros`](../../servicos/a0/web/admin.py#L304) (304–306) | `GET /admin/parametros` | — |
| [`salvar_parametro`](../../servicos/a0/web/admin.py#L310) (310–328) | `POST /admin/parametros/{chave}` | — |
| [`_jobs`](../../servicos/a0/web/admin.py#L332) (332–338) | — | [`admin.executar_job`](../../servicos/a0/web/admin.py#L366), [`admin.salvar_job`](../../servicos/a0/web/admin.py#L347), [`admin.tela_agendamentos`](../../servicos/a0/web/admin.py#L342) |
| [`tela_agendamentos`](../../servicos/a0/web/admin.py#L342) (342–343) | `GET /admin/agendamentos` | — |
| [`salvar_job`](../../servicos/a0/web/admin.py#L347) (347–362) | `POST /admin/agendamentos/{nome}` | — |
| [`executar_job`](../../servicos/a0/web/admin.py#L366) (366–372) | `POST /admin/agendamentos/{nome}/executar` | — |
| [`tela_historico`](../../servicos/a0/web/admin.py#L377) (377–383) | `GET /admin/historico` | — |
| [`tela_restaurar`](../../servicos/a0/web/admin.py#L388) (388–389) | `GET /admin/restaurar` | — |
| [`restaurar`](../../servicos/a0/web/admin.py#L393) (393–411) | `POST /admin/restaurar` | — |

#### [`servicos/a0/web/admin_agentes.py`](../../servicos/a0/web/admin_agentes.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_aviso`](../../servicos/a0/web/admin_agentes.py#L25) (25–26) | — | [`admin_agentes.aprovar`](../../servicos/a0/web/admin_agentes.py#L46), [`admin_agentes.desativar`](../../servicos/a0/web/admin_agentes.py#L55), [`admin_agentes.editar`](../../servicos/a0/web/admin_agentes.py#L67), [`admin_agentes.reativar`](../../servicos/a0/web/admin_agentes.py#L61), [`admin_agentes.tarefa_teste`](../../servicos/a0/web/admin_agentes.py#L87), [`admin_agentes.testar`](../../servicos/a0/web/admin_agentes.py#L81) |
| [`tela_agentes`](../../servicos/a0/web/admin_agentes.py#L31) (31–32) | `GET /admin/agentes` | — |
| [`_cartao`](../../servicos/a0/web/admin_agentes.py#L35) (35–37) | — | [`admin_agentes.aprovar`](../../servicos/a0/web/admin_agentes.py#L46), [`admin_agentes.cartao_agente`](../../servicos/a0/web/admin_agentes.py#L41), [`admin_agentes.desativar`](../../servicos/a0/web/admin_agentes.py#L55), [`admin_agentes.editar`](../../servicos/a0/web/admin_agentes.py#L67), [`admin_agentes.reativar`](../../servicos/a0/web/admin_agentes.py#L61), [`admin_agentes.tarefa_teste`](../../servicos/a0/web/admin_agentes.py#L87), [`admin_agentes.testar`](../../servicos/a0/web/admin_agentes.py#L81) |
| [`cartao_agente`](../../servicos/a0/web/admin_agentes.py#L41) (41–42) | `GET /admin/agentes/{agente}/cartao` | — |
| [`aprovar`](../../servicos/a0/web/admin_agentes.py#L46) (46–51) | `POST /admin/agentes/{agente}/aprovar` | — |
| [`desativar`](../../servicos/a0/web/admin_agentes.py#L55) (55–57) | `POST /admin/agentes/{agente}/desativar` | — |
| [`reativar`](../../servicos/a0/web/admin_agentes.py#L61) (61–63) | `POST /admin/agentes/{agente}/reativar` | — |
| [`editar`](../../servicos/a0/web/admin_agentes.py#L67) (67–77) | `POST /admin/agentes/{agente}/editar` | — |
| [`testar`](../../servicos/a0/web/admin_agentes.py#L81) (81–83) | `POST /admin/agentes/{agente}/testar` | — |
| [`tarefa_teste`](../../servicos/a0/web/admin_agentes.py#L87) (87–95) | `POST /admin/agentes/{agente}/tarefa-teste` | — |
| [`gerar_codigo`](../../servicos/a0/web/admin_agentes.py#L99) (99–101) | `POST /admin/agentes/codigo` | — |
| [`_consulta_trafego`](../../servicos/a0/web/admin_agentes.py#L108) (108–126) | — | [`admin_agentes.lista_trafego`](../../servicos/a0/web/admin_agentes.py#L141), [`admin_agentes.tela_trafego`](../../servicos/a0/web/admin_agentes.py#L130) |
| [`tela_trafego`](../../servicos/a0/web/admin_agentes.py#L130) (130–137) | `GET /admin/trafego` | — |
| [`lista_trafego`](../../servicos/a0/web/admin_agentes.py#L141) (141–143) | `GET /admin/trafego/lista` | — |
| [`detalhe_trafego`](../../servicos/a0/web/admin_agentes.py#L147) (147–151) | `GET /admin/trafego/{id_tarefa}` | — |
| [`verificar_saude`](../../servicos/a0/web/admin_agentes.py#L155) (155–181) | — | [`admin_agentes.tela_saude`](../../servicos/a0/web/admin_agentes.py#L185) |
| [`tela_saude`](../../servicos/a0/web/admin_agentes.py#L185) (185–187) | `GET /admin/saude` | — |

#### [`servicos/a0/web/dashboard.py`](../../servicos/a0/web/dashboard.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_mes`](../../servicos/a0/web/dashboard.py#L33) (33–34) | — | [`dashboard.dados_aba`](../../servicos/a0/web/dashboard.py#L82) |
| [`recorte`](../../servicos/a0/web/dashboard.py#L37) (37–49) | Decide o nível das visões (EMPRESA, AREA, SETOR) e os filtros permitidos para o perfil. | [`dashboard.tela_dashboard`](../../servicos/a0/web/dashboard.py#L170) |
| [`_where`](../../servicos/a0/web/dashboard.py#L52) (52–61) | — | [`dashboard.dados_aba`](../../servicos/a0/web/dashboard.py#L82) |
| [`_soma`](../../servicos/a0/web/dashboard.py#L64) (64–69) | Soma valores protegidos: se algum grupo está protegido, o total não pode ser mostrado com exatidão. | [`dashboard.dados_aba`](../../servicos/a0/web/dashboard.py#L82) |
| [`_exib`](../../servicos/a0/web/dashboard.py#L72) (72–73) | — | [`dashboard.dados_aba`](../../servicos/a0/web/dashboard.py#L82) |
| [`grafico`](../../servicos/a0/web/dashboard.py#L76) (76–79) | — | [`dashboard.dados_aba`](../../servicos/a0/web/dashboard.py#L82) |
| [`dados_aba`](../../servicos/a0/web/dashboard.py#L82) (82–166) | — | [`dashboard.tela_dashboard`](../../servicos/a0/web/dashboard.py#L170) |
| [`tela_dashboard`](../../servicos/a0/web/dashboard.py#L170) (170–190) | `GET /dashboard` | — |

#### [`servicos/a0/web/funcionario.py`](../../servicos/a0/web/funcionario.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_colaborador`](../../servicos/a0/web/funcionario.py#L39) (39–42) | — | [`funcionario._ctx_dados`](../../servicos/a0/web/funcionario.py#L224), [`funcionario.confirmar_email`](../../servicos/a0/web/funcionario.py#L270), [`funcionario.registrar_ausencia`](../../servicos/a0/web/funcionario.py#L154), [`funcionario.tela_chat`](../../servicos/a0/web/funcionario.py#L60), [`funcionario.tela_inicio`](../../servicos/a0/web/funcionario.py#L46) |
| [`tela_inicio`](../../servicos/a0/web/funcionario.py#L46) (46–55) | — | [`inicio.inicio`](../../servicos/a0/web/inicio.py#L15) |
| [`tela_chat`](../../servicos/a0/web/funcionario.py#L60) (60–67) | `GET /chat` | — |
| [`_ctx_chat`](../../servicos/a0/web/funcionario.py#L70) (70–77) | — | [`funcionario.chat_novas`](../../servicos/a0/web/funcionario.py#L87), [`funcionario.tela_chat`](../../servicos/a0/web/funcionario.py#L60) |
| [`esperando`](../../servicos/a0/web/funcionario.py#L80) (80–83) | Mensagens que podem mudar sozinhas: 'aguardando o agente' e campos lidos ainda sem conferência. | [`funcionario._ctx_chat`](../../servicos/a0/web/funcionario.py#L70), [`funcionario.chat_novas`](../../servicos/a0/web/funcionario.py#L87) |
| [`chat_novas`](../../servicos/a0/web/funcionario.py#L87) (87–96) | `GET /chat/novas` | — |
| [`chat_mensagem`](../../servicos/a0/web/funcionario.py#L100) (100–128) | `POST /chat/mensagem` | — |
| [`chat_nova`](../../servicos/a0/web/funcionario.py#L132) (132–134) | `POST /chat/nova` | — |
| [`chat_arquivo`](../../servicos/a0/web/funcionario.py#L138) (138–144) | `GET /chat/arquivo/{id_arquivo}` | — |
| [`tela_ausencia`](../../servicos/a0/web/funcionario.py#L149) (149–150) | `GET /ausencia` | — |
| [`registrar_ausencia`](../../servicos/a0/web/funcionario.py#L154) (154–201) | `POST /ausencia` | — |
| [`tela_atestados`](../../servicos/a0/web/funcionario.py#L206) (206–220) | `GET /atestados` | — |
| [`_ctx_dados`](../../servicos/a0/web/funcionario.py#L224) (224–228) | — | [`funcionario.confirmar_email`](../../servicos/a0/web/funcionario.py#L270), [`funcionario.pedir_troca_email`](../../servicos/a0/web/funcionario.py#L251), [`funcionario.salvar_contato`](../../servicos/a0/web/funcionario.py#L237), [`funcionario.tela_dados`](../../servicos/a0/web/funcionario.py#L232) |
| [`tela_dados`](../../servicos/a0/web/funcionario.py#L232) (232–233) | `GET /meus-dados` | — |
| [`salvar_contato`](../../servicos/a0/web/funcionario.py#L237) (237–247) | `POST /meus-dados/contato` | — |
| [`pedir_troca_email`](../../servicos/a0/web/funcionario.py#L251) (251–266) | `POST /meus-dados/email` | — |
| [`confirmar_email`](../../servicos/a0/web/funcionario.py#L270) (270–296) | `POST /meus-dados/email/confirmar` | — |
| [`pedir_ao_rh`](../../servicos/a0/web/funcionario.py#L300) (300–307) | `POST /meus-dados/pedir-rh` | — |

#### [`servicos/a0/web/inicio.py`](../../servicos/a0/web/inicio.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`inicio`](../../servicos/a0/web/inicio.py#L15) (15–20) | `GET /` | — |

#### [`servicos/a0/web/mensagens.py`](../../servicos/a0/web/mensagens.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_avisos`](../../servicos/a0/web/mensagens.py#L23) (23–26) | — | [`mensagens.tela_mensagens`](../../servicos/a0/web/mensagens.py#L46) |
| [`_conversas`](../../servicos/a0/web/mensagens.py#L29) (29–33) | — | [`mensagens.tela_mensagens`](../../servicos/a0/web/mensagens.py#L46) |
| [`_conversa`](../../servicos/a0/web/mensagens.py#L36) (36–42) | — | [`mensagens.nova`](../../servicos/a0/web/mensagens.py#L91), [`mensagens.responder`](../../servicos/a0/web/mensagens.py#L78), [`mensagens.tela_mensagens`](../../servicos/a0/web/mensagens.py#L46), [`mensagens.ver_conversa`](../../servicos/a0/web/mensagens.py#L71) |
| [`tela_mensagens`](../../servicos/a0/web/mensagens.py#L46) (46–51) | `GET /mensagens` | — |
| [`nova_form`](../../servicos/a0/web/mensagens.py#L55) (55–56) | `GET /mensagens/nova-form` | — |
| [`ver_aviso`](../../servicos/a0/web/mensagens.py#L60) (60–67) | `GET /mensagens/aviso/{id_entrega}` | — |
| [`ver_conversa`](../../servicos/a0/web/mensagens.py#L71) (71–74) | `GET /mensagens/conversa/{idch}` | — |
| [`responder`](../../servicos/a0/web/mensagens.py#L78) (78–87) | `POST /mensagens/conversa/{idch}/responder` | — |
| [`nova`](../../servicos/a0/web/mensagens.py#L91) (91–102) | `POST /mensagens/nova` | — |
| [`lida_por_email`](../../servicos/a0/web/mensagens.py#L106) (106–110) | `GET /entregas/{id_entrega}/lida` | — |

#### [`servicos/a0/web/rh.py`](../../servicos/a0/web/rh.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_aviso`](../../servicos/a0/web/rh.py#L30) (30–31) | — | [`rh.baixa_original`](../../servicos/a0/web/rh.py#L87), [`rh.importar_csv`](../../servicos/a0/web/rh.py#L200), [`rh.retomar`](../../servicos/a0/web/rh.py#L106), [`rh.salvar_modelo`](../../servicos/a0/web/rh.py#L257) |
| [`inicio_rh`](../../servicos/a0/web/rh.py#L36) (36–50) | `GET /rh` | — |
| [`tela_casos`](../../servicos/a0/web/rh.py#L55) (55–68) | `GET /rh/casos` | — |
| [`_caso_completo`](../../servicos/a0/web/rh.py#L71) (71–78) | — | [`rh.baixa_original`](../../servicos/a0/web/rh.py#L87), [`rh.detalhe_caso`](../../servicos/a0/web/rh.py#L82), [`rh.retomar`](../../servicos/a0/web/rh.py#L106) |
| [`detalhe_caso`](../../servicos/a0/web/rh.py#L82) (82–83) | `GET /rh/casos/{id_caso}` | — |
| [`baixa_original`](../../servicos/a0/web/rh.py#L87) (87–102) | `POST /rh/casos/{id_caso}/baixa` | — |
| [`retomar`](../../servicos/a0/web/rh.py#L106) (106–111) | `POST /rh/casos/{id_caso}/retomar` | — |
| [`tela_alertas`](../../servicos/a0/web/rh.py#L116) (116–134) | `GET /rh/alertas` | — |
| [`tela_referencias`](../../servicos/a0/web/rh.py#L139) (139–144) | `GET /rh/referencias` | [`rh.ativar_clinica`](../../servicos/a0/web/rh.py#L192), [`rh.ativar_profissional`](../../servicos/a0/web/rh.py#L167), [`rh.importar_csv`](../../servicos/a0/web/rh.py#L200), [`rh.salvar_clinica`](../../servicos/a0/web/rh.py#L175), [`rh.salvar_profissional`](../../servicos/a0/web/rh.py#L148) |
| [`salvar_profissional`](../../servicos/a0/web/rh.py#L148) (148–163) | `POST /rh/referencias/profissional` | — |
| [`ativar_profissional`](../../servicos/a0/web/rh.py#L167) (167–171) | `POST /rh/referencias/profissional/{id_profissional}/ativo` | — |
| [`salvar_clinica`](../../servicos/a0/web/rh.py#L175) (175–188) | `POST /rh/referencias/clinica` | — |
| [`ativar_clinica`](../../servicos/a0/web/rh.py#L192) (192–196) | `POST /rh/referencias/clinica/{id_clinica}/ativo` | — |
| [`importar_csv`](../../servicos/a0/web/rh.py#L200) (200–221) | `POST /rh/referencias/importar` | — |
| [`tela_modelos`](../../servicos/a0/web/rh.py#L230) (230–232) | `GET /rh/modelos` | — |
| [`editar_modelo`](../../servicos/a0/web/rh.py#L236) (236–240) | `GET /rh/modelos/{codigo}` | — |
| [`_previa`](../../servicos/a0/web/rh.py#L243) (243–248) | — | [`rh.editar_modelo`](../../servicos/a0/web/rh.py#L236), [`rh.previa_modelo`](../../servicos/a0/web/rh.py#L252), [`rh.salvar_modelo`](../../servicos/a0/web/rh.py#L257) |
| [`previa_modelo`](../../servicos/a0/web/rh.py#L252) (252–253) | `POST /rh/modelos/{codigo}/previa` | — |
| [`salvar_modelo`](../../servicos/a0/web/rh.py#L257) (257–273) | `POST /rh/modelos/{codigo}` | — |
| [`tela_colaboradores`](../../servicos/a0/web/rh.py#L278) (278–298) | `GET /rh/colaboradores` | — |
| [`ficha`](../../servicos/a0/web/rh.py#L302) (302–328) | `GET /rh/colaboradores/{id_colaborador}` | — |

#### [`servicos/a0/web/rh_chat.py`](../../servicos/a0/web/rh_chat.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_ctx`](../../servicos/a0/web/rh_chat.py#L21) (21–25) | — | [`rh_chat.novas`](../../servicos/a0/web/rh_chat.py#L39), [`rh_chat.tela`](../../servicos/a0/web/rh_chat.py#L29) |
| [`tela`](../../servicos/a0/web/rh_chat.py#L29) (29–35) | `GET /rh/chat` | — |
| [`novas`](../../servicos/a0/web/rh_chat.py#L39) (39–47) | `GET /rh/chat/novas` | — |
| [`mensagem`](../../servicos/a0/web/rh_chat.py#L51) (51–54) | `POST /rh/chat/mensagem` | — |
| [`executar`](../../servicos/a0/web/rh_chat.py#L58) (58–60) | `POST /rh/chat/executar` | — |
| [`cancelar`](../../servicos/a0/web/rh_chat.py#L64) (64–66) | `POST /rh/chat/cancelar` | — |
| [`nova`](../../servicos/a0/web/rh_chat.py#L70) (70–72) | `POST /rh/chat/nova` | — |

#### [`servicos/a0/web/rh_fila.py`](../../servicos/a0/web/rh_fila.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_aviso`](../../servicos/a0/web/rh_fila.py#L26) (26–27) | — | [`rh_fila.decidir`](../../servicos/a0/web/rh_fila.py#L98), [`rh_fila.fechar_rh`](../../servicos/a0/web/rh_fila.py#L211), [`rh_fila.nova_rh`](../../servicos/a0/web/rh_fila.py#L217), [`rh_fila.responder_rh`](../../servicos/a0/web/rh_fila.py#L192) |
| [`_fila`](../../servicos/a0/web/rh_fila.py#L30) (30–36) | — | [`rh_fila.decidir`](../../servicos/a0/web/rh_fila.py#L98), [`rh_fila.tela_fila`](../../servicos/a0/web/rh_fila.py#L51) |
| [`_caso`](../../servicos/a0/web/rh_fila.py#L39) (39–47) | — | [`rh._caso_completo`](../../servicos/a0/web/rh.py#L71), [`rh_fila.decidir`](../../servicos/a0/web/rh_fila.py#L98), [`rh_fila.detalhe_fila`](../../servicos/a0/web/rh_fila.py#L57) |
| [`tela_fila`](../../servicos/a0/web/rh_fila.py#L51) (51–53) | `GET /rh/fila` | — |
| [`detalhe_fila`](../../servicos/a0/web/rh_fila.py#L57) (57–58) | `GET /rh/fila/{id_caso}` | — |
| [`anexo`](../../servicos/a0/web/rh_fila.py#L62) (62–69) | `GET /rh/casos/{id_caso}/anexo` | — |
| [`_adicionar_a_lista`](../../servicos/a0/web/rh_fila.py#L72) (72–94) | 'Validar e adicionar à lista': grava o profissional e/ou a clínica das divergências na lista de referência. | [`rh_fila.decidir`](../../servicos/a0/web/rh_fila.py#L98) |
| [`decidir`](../../servicos/a0/web/rh_fila.py#L98) (98–128) | `POST /rh/fila/{id_caso}/decidir` | — |
| [`_caixa`](../../servicos/a0/web/rh_fila.py#L136) (136–142) | — | [`rh_fila.lista_caixa`](../../servicos/a0/web/rh_fila.py#L161), [`rh_fila.tela_caixa`](../../servicos/a0/web/rh_fila.py#L156) |
| [`_conversa_rh`](../../servicos/a0/web/rh_fila.py#L145) (145–152) | — | [`rh_fila.fechar_rh`](../../servicos/a0/web/rh_fila.py#L211), [`rh_fila.nova_rh`](../../servicos/a0/web/rh_fila.py#L217), [`rh_fila.responder_rh`](../../servicos/a0/web/rh_fila.py#L192), [`rh_fila.ver_conversa_rh`](../../servicos/a0/web/rh_fila.py#L171) |
| [`tela_caixa`](../../servicos/a0/web/rh_fila.py#L156) (156–157) | `GET /rh/mensagens` | — |
| [`lista_caixa`](../../servicos/a0/web/rh_fila.py#L161) (161–162) | `GET /rh/mensagens/lista` | — |
| [`nova_form_rh`](../../servicos/a0/web/rh_fila.py#L166) (166–167) | `GET /rh/mensagens/nova-form` | — |
| [`ver_conversa_rh`](../../servicos/a0/web/rh_fila.py#L171) (171–173) | `GET /rh/mensagens/{idch}` | — |
| [`avisar_nova_mensagem_rh`](../../servicos/a0/web/rh_fila.py#L176) (176–188) | Evento mensagem_rh.nova (emitido pelo próprio A0) → a3.avisar_evento para o funcionário. | [`rh_fila.nova_rh`](../../servicos/a0/web/rh_fila.py#L217), [`rh_fila.responder_rh`](../../servicos/a0/web/rh_fila.py#L192) |
| [`responder_rh`](../../servicos/a0/web/rh_fila.py#L192) (192–207) | `POST /rh/mensagens/{idch}/responder` | — |
| [`fechar_rh`](../../servicos/a0/web/rh_fila.py#L211) (211–213) | `POST /rh/mensagens/{idch}/fechar` | — |
| [`nova_rh`](../../servicos/a0/web/rh_fila.py#L217) (217–229) | `POST /rh/mensagens/nova` | — |

#### [`servicos/a0/web/visual.py`](../../servicos/a0/web/visual.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_dt`](../../servicos/a0/web/visual.py#L46) (46–53) | — | [`visual.data_br`](../../servicos/a0/web/visual.py#L56), [`visual.data_hora_br`](../../servicos/a0/web/visual.py#L66), [`visual.hora`](../../servicos/a0/web/visual.py#L71), [`visual.relativo`](../../servicos/a0/web/visual.py#L76) |
| [`data_br`](../../servicos/a0/web/visual.py#L56) (56–63) | — | — |
| [`data_hora_br`](../../servicos/a0/web/visual.py#L66) (66–68) | — | [`visual.relativo`](../../servicos/a0/web/visual.py#L76) |
| [`hora`](../../servicos/a0/web/visual.py#L71) (71–73) | — | — |
| [`relativo`](../../servicos/a0/web/visual.py#L76) (76–90) | — | — |
| [`mascara_cpf`](../../servicos/a0/web/visual.py#L93) (93–94) | — | — |
| [`nome_tipo`](../../servicos/a0/web/visual.py#L101) (101–102) | — | [`dashboard.dados_aba`](../../servicos/a0/web/dashboard.py#L82) |
| [`menu_ativo`](../../servicos/a0/web/visual.py#L105) (105–108) | O item mais específico do menu que corresponde ao caminho (para não destacar 'Início' junto). | [`visual.pagina`](../../servicos/a0/web/visual.py#L135) |
| [`contadores`](../../servicos/a0/web/visual.py#L116) (116–125) | Números do menu (não lidas). | [`visual.pagina`](../../servicos/a0/web/visual.py#L135) |
| [`com_aviso`](../../servicos/a0/web/visual.py#L128) (128–132) | Aviso (toast) que aparece na próxima página — usado depois de um redirecionamento. | [`admin.restaurar`](../../servicos/a0/web/admin.py#L393), [`admin.salvar_groq`](../../servicos/a0/web/admin.py#L255), [`admin.salvar_smtp`](../../servicos/a0/web/admin.py#L279), [`funcionario.pedir_ao_rh`](../../servicos/a0/web/funcionario.py#L300), [`funcionario.registrar_ausencia`](../../servicos/a0/web/funcionario.py#L154) |
| [`pagina`](../../servicos/a0/web/visual.py#L135) (135–151) | — | [`rotas.entrar`](../../servicos/a0/autenticacao/rotas.py#L43), [`rotas.tela_entrar`](../../servicos/a0/autenticacao/rotas.py#L33), [`rotas.tela_privacidade`](../../servicos/a0/autenticacao/rotas.py#L92), [`rotas.tela_trocar_senha`](../../servicos/a0/autenticacao/rotas.py#L106), [`rotas.trocar_senha`](../../servicos/a0/autenticacao/rotas.py#L111), [`principal._http`](../../servicos/a0/principal.py#L100), [`admin.restaurar`](../../servicos/a0/web/admin.py#L393), [`admin.tela_agendamentos`](../../servicos/a0/web/admin.py#L342), [`admin.tela_assuntos`](../../servicos/a0/web/admin.py#L151), [`admin.tela_historico`](../../servicos/a0/web/admin.py#L377), [`admin.tela_integracoes`](../../servicos/a0/web/admin.py#L243), [`admin.tela_parametros`](../../servicos/a0/web/admin.py#L304), [`admin.tela_restaurar`](../../servicos/a0/web/admin.py#L388), [`admin.tela_usuarios`](../../servicos/a0/web/admin.py#L50), [`admin_agentes.tela_agentes`](../../servicos/a0/web/admin_agentes.py#L31), [`admin_agentes.tela_saude`](../../servicos/a0/web/admin_agentes.py#L185), [`admin_agentes.tela_trafego`](../../servicos/a0/web/admin_agentes.py#L130), [`dashboard.tela_dashboard`](../../servicos/a0/web/dashboard.py#L170), [`funcionario.registrar_ausencia`](../../servicos/a0/web/funcionario.py#L154), [`funcionario.tela_atestados`](../../servicos/a0/web/funcionario.py#L206), [`funcionario.tela_ausencia`](../../servicos/a0/web/funcionario.py#L149), [`funcionario.tela_chat`](../../servicos/a0/web/funcionario.py#L60), [`funcionario.tela_dados`](../../servicos/a0/web/funcionario.py#L232), [`funcionario.tela_inicio`](../../servicos/a0/web/funcionario.py#L46), [`mensagens.tela_mensagens`](../../servicos/a0/web/mensagens.py#L46), [`rh.ficha`](../../servicos/a0/web/rh.py#L302), [`rh.inicio_rh`](../../servicos/a0/web/rh.py#L36), [`rh.tela_alertas`](../../servicos/a0/web/rh.py#L116), [`rh.tela_casos`](../../servicos/a0/web/rh.py#L55), [`rh.tela_colaboradores`](../../servicos/a0/web/rh.py#L278), [`rh.tela_modelos`](../../servicos/a0/web/rh.py#L230), [`rh.tela_referencias`](../../servicos/a0/web/rh.py#L139), [`rh_chat.tela`](../../servicos/a0/web/rh_chat.py#L29), [`rh_fila.tela_caixa`](../../servicos/a0/web/rh_fila.py#L156), [`rh_fila.tela_fila`](../../servicos/a0/web/rh_fila.py#L51) |
| [`parcial`](../../servicos/a0/web/visual.py#L154) (154–161) | — | [`admin._lista_assuntos`](../../servicos/a0/web/admin.py#L170), [`admin._lista_usuarios`](../../servicos/a0/web/admin.py#L55), [`admin.executar_job`](../../servicos/a0/web/admin.py#L366), [`admin.form_assunto`](../../servicos/a0/web/admin.py#L163), [`admin.form_usuario`](../../servicos/a0/web/admin.py#L91), [`admin.novo_assunto`](../../servicos/a0/web/admin.py#L157), [`admin.salvar_job`](../../servicos/a0/web/admin.py#L347), [`admin.testar_groq`](../../servicos/a0/web/admin.py#L273), [`admin.testar_roteamento`](../../servicos/a0/web/admin.py#L235), [`admin_agentes._cartao`](../../servicos/a0/web/admin_agentes.py#L35), [`admin_agentes.detalhe_trafego`](../../servicos/a0/web/admin_agentes.py#L147), [`admin_agentes.gerar_codigo`](../../servicos/a0/web/admin_agentes.py#L99), [`admin_agentes.lista_trafego`](../../servicos/a0/web/admin_agentes.py#L141), [`funcionario.chat_novas`](../../servicos/a0/web/funcionario.py#L87), [`funcionario.confirmar_email`](../../servicos/a0/web/funcionario.py#L270), [`funcionario.pedir_troca_email`](../../servicos/a0/web/funcionario.py#L251), [`funcionario.salvar_contato`](../../servicos/a0/web/funcionario.py#L237), [`mensagens.nova`](../../servicos/a0/web/mensagens.py#L91), [`mensagens.nova_form`](../../servicos/a0/web/mensagens.py#L55), [`mensagens.responder`](../../servicos/a0/web/mensagens.py#L78), [`mensagens.ver_aviso`](../../servicos/a0/web/mensagens.py#L60), [`mensagens.ver_conversa`](../../servicos/a0/web/mensagens.py#L71), [`rh.baixa_original`](../../servicos/a0/web/rh.py#L87), [`rh.detalhe_caso`](../../servicos/a0/web/rh.py#L82), [`rh.editar_modelo`](../../servicos/a0/web/rh.py#L236), [`rh.previa_modelo`](../../servicos/a0/web/rh.py#L252), [`rh.retomar`](../../servicos/a0/web/rh.py#L106), [`rh.salvar_modelo`](../../servicos/a0/web/rh.py#L257), [`rh_chat.novas`](../../servicos/a0/web/rh_chat.py#L39), [`rh_fila.decidir`](../../servicos/a0/web/rh_fila.py#L98), [`rh_fila.detalhe_fila`](../../servicos/a0/web/rh_fila.py#L57), [`rh_fila.fechar_rh`](../../servicos/a0/web/rh_fila.py#L211), [`rh_fila.lista_caixa`](../../servicos/a0/web/rh_fila.py#L161), [`rh_fila.nova_form_rh`](../../servicos/a0/web/rh_fila.py#L166), [`rh_fila.nova_rh`](../../servicos/a0/web/rh_fila.py#L217), [`rh_fila.responder_rh`](../../servicos/a0/web/rh_fila.py#L192), [`rh_fila.ver_conversa_rh`](../../servicos/a0/web/rh_fila.py#L171) |


### Classificação e assuntos

#### [`servicos/a0/roteamento/assuntos.py`](../../servicos/a0/roteamento/assuntos.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`normalizar`](../../servicos/a0/roteamento/assuntos.py#L20) (20–25) | minúsculas, sem acento, sem pontuação (mantém hífen e º), espaços simples. | [`servico._propor_acao`](../../servicos/a0/chat_rh/servico.py#L100), [`servico.intencao`](../../servicos/a0/chat_rh/servico.py#L37), [`assuntos._padrao`](../../servicos/a0/roteamento/assuntos.py#L36), [`assuntos.palavras_repetidas`](../../servicos/a0/roteamento/assuntos.py#L75), [`assuntos.por_palavra`](../../servicos/a0/roteamento/assuntos.py#L65), [`assuntos.recarregar`](../../servicos/a0/roteamento/assuntos.py#L28) |
| [`recarregar`](../../servicos/a0/roteamento/assuntos.py#L28) (28–33) | — | [`assuntos.todos`](../../servicos/a0/roteamento/assuntos.py#L42), [`admin._lista_assuntos`](../../servicos/a0/web/admin.py#L170), [`admin.restaurar`](../../servicos/a0/web/admin.py#L393), [`admin.tela_assuntos`](../../servicos/a0/web/admin.py#L151), [`admin.testar_roteamento`](../../servicos/a0/web/admin.py#L235) |
| [`_padrao`](../../servicos/a0/roteamento/assuntos.py#L36) (36–39) | — | [`assuntos.recarregar`](../../servicos/a0/roteamento/assuntos.py#L28) |
| [`todos`](../../servicos/a0/roteamento/assuntos.py#L42) (42–45) | — | [`assuntos.ativos`](../../servicos/a0/roteamento/assuntos.py#L48), [`assuntos.por_id`](../../servicos/a0/roteamento/assuntos.py#L52), [`admin._lista_assuntos`](../../servicos/a0/web/admin.py#L170), [`admin.mover_assunto`](../../servicos/a0/web/admin.py#L208), [`admin.tela_assuntos`](../../servicos/a0/web/admin.py#L151) |
| [`ativos`](../../servicos/a0/roteamento/assuntos.py#L48) (48–49) | — | [`assuntos.menu`](../../servicos/a0/roteamento/assuntos.py#L60), [`assuntos.palavras_repetidas`](../../servicos/a0/roteamento/assuntos.py#L75), [`assuntos.por_intencao`](../../servicos/a0/roteamento/assuntos.py#L56), [`assuntos.por_palavra`](../../servicos/a0/roteamento/assuntos.py#L65), [`classificar.classificar`](../../servicos/a0/roteamento/classificar.py#L37) |
| [`por_id`](../../servicos/a0/roteamento/assuntos.py#L52) (52–53) | — | [`conversa.no_classificar`](../../servicos/a0/grafo/conversa.py#L97), [`conversa.preparar_a2`](../../servicos/a0/grafo/conversa.py#L217), [`conversa.responder_a0`](../../servicos/a0/grafo/conversa.py#L125), [`classificar.classificar`](../../servicos/a0/roteamento/classificar.py#L37) |
| [`por_intencao`](../../servicos/a0/roteamento/assuntos.py#L56) (56–57) | — | [`classificar.classificar`](../../servicos/a0/roteamento/classificar.py#L37) |
| [`menu`](../../servicos/a0/roteamento/assuntos.py#L60) (60–62) | Assuntos que aparecem como botões para o funcionário (sem 'sensível' e 'fora do escopo'). | [`funcionario._ctx_chat`](../../servicos/a0/web/funcionario.py#L70) |
| [`por_palavra`](../../servicos/a0/roteamento/assuntos.py#L65) (65–72) | Primeiro assunto ativo (pela ordem) que tem uma palavra-chave no texto. | [`servico.responder`](../../servicos/a0/chat_rh/servico.py#L128), [`classificar.classificar`](../../servicos/a0/roteamento/classificar.py#L37) |
| [`palavras_repetidas`](../../servicos/a0/roteamento/assuntos.py#L75) (75–81) | Avisos para o admin: palavra-chave que aparece em mais de um assunto ativo. | [`admin._lista_assuntos`](../../servicos/a0/web/admin.py#L170), [`admin.tela_assuntos`](../../servicos/a0/web/admin.py#L151) |

#### [`servicos/a0/roteamento/classificar.py`](../../servicos/a0/roteamento/classificar.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`Rota`](../../servicos/a0/roteamento/classificar.py#L18) (18–34) | Classe | [`conversa.no_classificar`](../../servicos/a0/grafo/conversa.py#L97), [`classificar.classificar`](../../servicos/a0/roteamento/classificar.py#L37) |
| [`Rota.intencao`](../../servicos/a0/roteamento/classificar.py#L28) (28–29) | — | — |
| [`Rota.resumo`](../../servicos/a0/roteamento/classificar.py#L31) (31–34) | — | — |
| [`classificar`](../../servicos/a0/roteamento/classificar.py#L37) (37–62) | — | [`conversa.no_classificar`](../../servicos/a0/grafo/conversa.py#L97), [`admin.testar_roteamento`](../../servicos/a0/web/admin.py#L235) |


### LangGraph e mensagens

#### [`servicos/a0/grafo/conversa.py`](../../servicos/a0/grafo/conversa.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`Estado`](../../servicos/a0/grafo/conversa.py#L39) (39–59) | Classe | — |
| [`receber`](../../servicos/a0/grafo/conversa.py#L63) (63–68) | Zera os campos de uma execução (pendente_rh e assunto_escolhido continuam de uma mensagem para a outra). | — |
| [`proteger`](../../servicos/a0/grafo/conversa.py#L71) (71–82) | Troca CPF e senha antes de qualquer LLM ou gravação; grava a mensagem da pessoa. | — |
| [`_tipo`](../../servicos/a0/grafo/conversa.py#L88) (88–94) | — | [`conversa.no_classificar`](../../servicos/a0/grafo/conversa.py#L97) |
| [`no_classificar`](../../servicos/a0/grafo/conversa.py#L97) (97–118) | — | — |
| [`_menu`](../../servicos/a0/grafo/conversa.py#L121) (121–122) | — | [`conversa.responder_a0`](../../servicos/a0/grafo/conversa.py#L125), [`conversa.tratar_eventos`](../../servicos/a0/grafo/conversa.py#L289) |
| [`responder_a0`](../../servicos/a0/grafo/conversa.py#L125) (125–177) | Respostas do próprio A0 (sem agente): sensível, RH, fora do escopo, menu. | — |
| [`abrir_ou_carregar_caso`](../../servicos/a0/grafo/conversa.py#L180) (180–214) | Atestado pelo chat: usa o caso aberto desta conversa (NOVO/RECEBIDO) ou abre um novo. | — |
| [`preparar_a2`](../../servicos/a0/grafo/conversa.py#L217) (217–222) | — | — |
| [`despachar`](../../servicos/a0/grafo/conversa.py#L225) (225–243) | — | — |
| [`aguardar_resultado`](../../servicos/a0/grafo/conversa.py#L246) (246–257) | Para o grafo até o RESULTADO assíncrono chegar (ou a tarefa expirar). | — |
| [`publicar_resultado`](../../servicos/a0/grafo/conversa.py#L260) (260–277) | Mostra na conversa o que o agente devolveu para a pessoa (sem reescrever). | [`conversa.aplicar_fora_do_grafo`](../../servicos/a0/grafo/conversa.py#L422), [`conversa.aplicar_resultado`](../../servicos/a0/grafo/conversa.py#L280) |
| [`aplicar_resultado`](../../servicos/a0/grafo/conversa.py#L280) (280–286) | — | — |
| [`tratar_eventos`](../../servicos/a0/grafo/conversa.py#L289) (289–298) | Os eventos já viraram ações no processador; aqui decide o próximo passo da conversa. | — |
| [`enfileirar_entrega`](../../servicos/a0/grafo/conversa.py#L301) (301–308) | As entregas (painel/e-mail) foram gravadas junto com o resultado; aqui fecha o rastro da última resposta. | — |
| [`depois_de_classificar`](../../servicos/a0/grafo/conversa.py#L312) (312–317) | — | — |
| [`depois_de_abrir`](../../servicos/a0/grafo/conversa.py#L320) (320–321) | — | — |
| [`depois_de_despachar`](../../servicos/a0/grafo/conversa.py#L324) (324–330) | — | — |
| [`depois_de_aguardar`](../../servicos/a0/grafo/conversa.py#L333) (333–334) | — | — |
| [`construir`](../../servicos/a0/grafo/conversa.py#L337) (337–356) | — | [`conversa.diagrama`](../../servicos/a0/grafo/conversa.py#L380), [`conversa.iniciar`](../../servicos/a0/grafo/conversa.py#L360) |
| [`iniciar`](../../servicos/a0/grafo/conversa.py#L360) (360–372) | — | [`principal.ciclo`](../../servicos/a0/principal.py#L36) |
| [`encerrar`](../../servicos/a0/grafo/conversa.py#L375) (375–377) | — | [`principal.ciclo`](../../servicos/a0/principal.py#L36) |
| [`diagrama`](../../servicos/a0/grafo/conversa.py#L380) (380–381) | — | — |
| [`_trava`](../../servicos/a0/grafo/conversa.py#L384) (384–386) | — | [`conversa.conversar`](../../servicos/a0/grafo/conversa.py#L393), [`conversa.retomar_se_esperando`](../../servicos/a0/grafo/conversa.py#L414) |
| [`_config`](../../servicos/a0/grafo/conversa.py#L389) (389–390) | — | [`conversa.conversar`](../../servicos/a0/grafo/conversa.py#L393), [`conversa.esperando`](../../servicos/a0/grafo/conversa.py#L404), [`conversa.retomar_se_esperando`](../../servicos/a0/grafo/conversa.py#L414) |
| [`conversar`](../../servicos/a0/grafo/conversa.py#L393) (393–401) | Uma mensagem da pessoa (texto, anexo ou botão) passa pelo grafo inteiro. | [`funcionario.chat_mensagem`](../../servicos/a0/web/funcionario.py#L100) |
| [`esperando`](../../servicos/a0/grafo/conversa.py#L404) (404–411) | id da tarefa que o grafo desta conversa está esperando (ou None). | [`conversa.retomar_se_esperando`](../../servicos/a0/grafo/conversa.py#L414) |
| [`retomar_se_esperando`](../../servicos/a0/grafo/conversa.py#L414) (414–419) | — | [`processador.resultado_assincrono`](../../servicos/a0/casos/processador.py#L229), [`conversa.avisar_expirada`](../../servicos/a0/grafo/conversa.py#L444) |
| [`aplicar_fora_do_grafo`](../../servicos/a0/grafo/conversa.py#L422) (422–441) | O grafo já seguiu (a pessoa mandou outra mensagem): aplica e mostra o resultado na conversa mesmo assim. | [`processador.resultado_assincrono`](../../servicos/a0/casos/processador.py#L229) |
| [`avisar_expirada`](../../servicos/a0/grafo/conversa.py#L444) (444–450) | — | [`processador.tarefa_expirada`](../../servicos/a0/casos/processador.py#L244) |

#### [`servicos/a0/grafo/mensagens.py`](../../servicos/a0/grafo/mensagens.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`conversa_ativa`](../../servicos/a0/grafo/mensagens.py#L16) (16–19) | — | [`servico.responder`](../../servicos/a0/chat_rh/servico.py#L128), [`conversa.conversar`](../../servicos/a0/grafo/conversa.py#L393), [`funcionario.chat_novas`](../../servicos/a0/web/funcionario.py#L87), [`funcionario.tela_chat`](../../servicos/a0/web/funcionario.py#L60), [`rh_chat.novas`](../../servicos/a0/web/rh_chat.py#L39), [`rh_chat.tela`](../../servicos/a0/web/rh_chat.py#L29) |
| [`nova_conversa`](../../servicos/a0/grafo/mensagens.py#L22) (22–29) | — | [`mensagens.conversa_ativa`](../../servicos/a0/grafo/mensagens.py#L16), [`funcionario.chat_nova`](../../servicos/a0/web/funcionario.py#L132), [`rh_chat.nova`](../../servicos/a0/web/rh_chat.py#L70) |
| [`por_thread`](../../servicos/a0/grafo/mensagens.py#L32) (32–33) | — | [`conversa.aplicar_fora_do_grafo`](../../servicos/a0/grafo/conversa.py#L422), [`conversa.avisar_expirada`](../../servicos/a0/grafo/conversa.py#L444) |
| [`publicar`](../../servicos/a0/grafo/mensagens.py#L36) (36–44) | — | [`servico._despachar`](../../servicos/a0/chat_rh/servico.py#L86), [`servico._propor_acao`](../../servicos/a0/chat_rh/servico.py#L100), [`servico.executar`](../../servicos/a0/chat_rh/servico.py#L150), [`servico.publicar_resultado`](../../servicos/a0/chat_rh/servico.py#L65), [`servico.responder`](../../servicos/a0/chat_rh/servico.py#L128), [`conversa._menu`](../../servicos/a0/grafo/conversa.py#L121), [`conversa.aguardar_resultado`](../../servicos/a0/grafo/conversa.py#L246), [`conversa.avisar_expirada`](../../servicos/a0/grafo/conversa.py#L444), [`conversa.despachar`](../../servicos/a0/grafo/conversa.py#L225), [`conversa.proteger`](../../servicos/a0/grafo/conversa.py#L71), [`conversa.publicar_resultado`](../../servicos/a0/grafo/conversa.py#L260), [`conversa.responder_a0`](../../servicos/a0/grafo/conversa.py#L125), [`conversa.tratar_eventos`](../../servicos/a0/grafo/conversa.py#L289), [`funcionario.tela_chat`](../../servicos/a0/web/funcionario.py#L60), [`rh_chat.tela`](../../servicos/a0/web/rh_chat.py#L29) |
| [`concluir_espera`](../../servicos/a0/grafo/mensagens.py#L47) (47–51) | Troca a mensagem 'aguardando o agente…' por uma nota de que a resposta chegou (ou não). | [`conversa.aguardar_resultado`](../../servicos/a0/grafo/conversa.py#L246), [`conversa.aplicar_fora_do_grafo`](../../servicos/a0/grafo/conversa.py#L422), [`conversa.avisar_expirada`](../../servicos/a0/grafo/conversa.py#L444) |
| [`ultimas`](../../servicos/a0/grafo/mensagens.py#L54) (54–56) | — | [`conversa.abrir_ou_carregar_caso`](../../servicos/a0/grafo/conversa.py#L180), [`funcionario.chat_novas`](../../servicos/a0/web/funcionario.py#L87), [`funcionario.tela_chat`](../../servicos/a0/web/funcionario.py#L60), [`rh_chat.novas`](../../servicos/a0/web/rh_chat.py#L39), [`rh_chat.tela`](../../servicos/a0/web/rh_chat.py#L29) |


### Comunicação e cadastro de agentes

#### [`servicos/a0/agentes/cadastro.py`](../../servicos/a0/agentes/cadastro.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`CadastroRecusado`](../../servicos/a0/agentes/cadastro.py#L19) (19–20) | Classe | [`cadastro.aprovar`](../../servicos/a0/agentes/cadastro.py#L86), [`cadastro.registrar`](../../servicos/a0/agentes/cadastro.py#L37) |
| [`listar`](../../servicos/a0/agentes/cadastro.py#L23) (23–24) | — | [`admin_agentes.tela_agentes`](../../servicos/a0/web/admin_agentes.py#L31), [`admin_agentes.verificar_saude`](../../servicos/a0/web/admin_agentes.py#L155) |
| [`obter`](../../servicos/a0/agentes/cadastro.py#L27) (27–28) | — | [`cliente.despachar`](../../servicos/a0/agentes/cliente.py#L59), [`cliente.testar_conexao`](../../servicos/a0/agentes/cliente.py#L132), [`admin_agentes._cartao`](../../servicos/a0/web/admin_agentes.py#L35) |
| [`_codigo_valido`](../../servicos/a0/agentes/cadastro.py#L31) (31–34) | — | [`cadastro.registrar`](../../servicos/a0/agentes/cadastro.py#L37) |
| [`registrar`](../../servicos/a0/agentes/cadastro.py#L37) (37–64) | — | [`agentes.registrar`](../../servicos/a0/api/agentes.py#L26) |
| [`agente_do_token`](../../servicos/a0/agentes/cadastro.py#L67) (67–75) | Descobre qual agente é dono do token (comparação em tempo constante). | [`agentes.receber_resultado`](../../servicos/a0/api/agentes.py#L43), [`agentes.sinal`](../../servicos/a0/api/agentes.py#L35) |
| [`sinal`](../../servicos/a0/agentes/cadastro.py#L78) (78–83) | — | [`agentes.sinal`](../../servicos/a0/api/agentes.py#L35) |
| [`aprovar`](../../servicos/a0/agentes/cadastro.py#L86) (86–92) | — | [`admin_agentes.aprovar`](../../servicos/a0/web/admin_agentes.py#L46) |
| [`desativar`](../../servicos/a0/agentes/cadastro.py#L95) (95–98) | — | [`admin_agentes.desativar`](../../servicos/a0/web/admin_agentes.py#L55) |
| [`reativar`](../../servicos/a0/agentes/cadastro.py#L101) (101–104) | — | [`admin_agentes.reativar`](../../servicos/a0/web/admin_agentes.py#L61) |
| [`editar`](../../servicos/a0/agentes/cadastro.py#L111) (111–117) | — | [`admin_agentes.editar`](../../servicos/a0/web/admin_agentes.py#L67) |
| [`gerar_codigo`](../../servicos/a0/agentes/cadastro.py#L120) (120–128) | — | [`admin_agentes.gerar_codigo`](../../servicos/a0/web/admin_agentes.py#L99) |
| [`token`](../../servicos/a0/agentes/cadastro.py#L131) (131–132) | — | [`cliente.despachar`](../../servicos/a0/agentes/cliente.py#L59) |
| [`url_base`](../../servicos/a0/agentes/cadastro.py#L135) (135–136) | — | [`cliente.despachar`](../../servicos/a0/agentes/cliente.py#L59), [`cliente.testar_conexao`](../../servicos/a0/agentes/cliente.py#L132) |

#### [`servicos/a0/agentes/cliente.py`](../../servicos/a0/agentes/cliente.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`Despacho`](../../servicos/a0/agentes/cliente.py#L29) (29–42) | Classe | [`cliente.despachar`](../../servicos/a0/agentes/cliente.py#L59) |
| [`Despacho.ok`](../../servicos/a0/agentes/cliente.py#L41) (41–42) | — | — |
| [`_registrar`](../../servicos/a0/agentes/cliente.py#L45) (45–49) | — | [`cliente.despachar`](../../servicos/a0/agentes/cliente.py#L59) |
| [`_atualizar`](../../servicos/a0/agentes/cliente.py#L52) (52–56) | — | [`cliente.despachar`](../../servicos/a0/agentes/cliente.py#L59) |
| [`despachar`](../../servicos/a0/agentes/cliente.py#L59) (59–122) | — | [`jobs._rodar_agente`](../../servicos/a0/agendador/jobs.py#L67), [`processador.executar_reacoes`](../../servicos/a0/casos/processador.py#L167), [`servico._despachar`](../../servicos/a0/chat_rh/servico.py#L86), [`servico.executar`](../../servicos/a0/chat_rh/servico.py#L150), [`conversa.despachar`](../../servicos/a0/grafo/conversa.py#L225), [`admin_agentes.tarefa_teste`](../../servicos/a0/web/admin_agentes.py#L87), [`funcionario.registrar_ausencia`](../../servicos/a0/web/funcionario.py#L154), [`rh.baixa_original`](../../servicos/a0/web/rh.py#L87), [`rh_fila.decidir`](../../servicos/a0/web/rh_fila.py#L98) |
| [`_json_seguro`](../../servicos/a0/agentes/cliente.py#L125) (125–129) | — | [`cliente.despachar`](../../servicos/a0/agentes/cliente.py#L59) |
| [`testar_conexao`](../../servicos/a0/agentes/cliente.py#L132) (132–149) | Botão "Testar conexão": GET /saude e /cartao do agente. | [`admin_agentes.testar`](../../servicos/a0/web/admin_agentes.py#L81), [`admin_agentes.verificar_saude`](../../servicos/a0/web/admin_agentes.py#L155) |

#### [`servicos/a0/agentes/resultados.py`](../../servicos/a0/agentes/resultados.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`ResultadoRecusado`](../../servicos/a0/agentes/resultados.py#L20) (20–23) | Classe | [`resultados.receber`](../../servicos/a0/agentes/resultados.py#L26) |
| [`ResultadoRecusado.__init__`](../../servicos/a0/agentes/resultados.py#L21) (21–23) | — | — |
| [`receber`](../../servicos/a0/agentes/resultados.py#L26) (26–57) | — | [`agentes.receber_resultado`](../../servicos/a0/api/agentes.py#L43) |
| [`expirar_vencidas`](../../servicos/a0/agentes/resultados.py#L60) (60–69) | Job `assincronas`: marca EXPIRADA quem passou do prazo e devolve as tarefas para avisar quem esperava. | [`jobs.job_assincronas`](../../servicos/a0/agendador/jobs.py#L25) |

#### [`servicos/a0/api/agentes.py`](../../servicos/a0/api/agentes.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_bearer`](../../servicos/a0/api/agentes.py#L20) (20–22) | — | [`agentes.receber_resultado`](../../servicos/a0/api/agentes.py#L43), [`agentes.sinal`](../../servicos/a0/api/agentes.py#L35) |
| [`registrar`](../../servicos/a0/api/agentes.py#L26) (26–31) | `POST /agentes/registrar` | — |
| [`sinal`](../../servicos/a0/api/agentes.py#L35) (35–39) | `POST /agentes/{agente}/sinal` | — |
| [`receber_resultado`](../../servicos/a0/api/agentes.py#L43) (43–56) | `POST /agentes/resultados` | — |
| [`link_arquivo`](../../servicos/a0/api/agentes.py#L59) (59–61) | Link temporário (15 min) para o agente baixar o anexo. | [`conversa.abrir_ou_carregar_caso`](../../servicos/a0/grafo/conversa.py#L180), [`funcionario.registrar_ausencia`](../../servicos/a0/web/funcionario.py#L154) |
| [`baixar_arquivo`](../../servicos/a0/api/agentes.py#L65) (65–74) | `GET /arquivos/{id_arquivo}` | — |


### Casos, estados e eventos

#### [`servicos/a0/casos/estados.py`](../../servicos/a0/casos/estados.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`TransicaoProibida`](../../servicos/a0/casos/estados.py#L37) (37–38) | Classe | — |
| [`permitida`](../../servicos/a0/casos/estados.py#L41) (41–42) | — | [`estados.mover`](../../servicos/a0/casos/estados.py#L45) |
| [`mover`](../../servicos/a0/casos/estados.py#L45) (45–59) | Move o caso. Mesmo estado = nada a fazer (True). Proibida = registra recusa e devolve False. | [`jobs.job_confirmacoes`](../../servicos/a0/agendador/jobs.py#L30), [`processador.aplicar`](../../servicos/a0/casos/processador.py#L113), [`processador.regras_de_entrada`](../../servicos/a0/casos/processador.py#L91), [`conversa.responder_a0`](../../servicos/a0/grafo/conversa.py#L125), [`rh.retomar`](../../servicos/a0/web/rh.py#L106) |
| [`abrir`](../../servicos/a0/casos/estados.py#L62) (62–73) | — | [`conversa.abrir_ou_carregar_caso`](../../servicos/a0/grafo/conversa.py#L180), [`funcionario.registrar_ausencia`](../../servicos/a0/web/funcionario.py#L154) |

#### [`servicos/a0/casos/eventos.py`](../../servicos/a0/casos/eventos.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_periodo`](../../servicos/a0/casos/eventos.py#L16) (16–18) | — | [`eventos._p_abrir`](../../servicos/a0/casos/eventos.py#L26), [`eventos._p_verificar`](../../servicos/a0/casos/eventos.py#L32) |
| [`_id_atestado`](../../servicos/a0/casos/eventos.py#L21) (21–23) | — | [`eventos._p_abrir`](../../servicos/a0/casos/eventos.py#L26), [`eventos._p_avisar.montar`](../../servicos/a0/casos/eventos.py#L41) |
| [`_p_abrir`](../../servicos/a0/casos/eventos.py#L26) (26–29) | — | — |
| [`_p_verificar`](../../servicos/a0/casos/eventos.py#L32) (32–34) | — | — |
| [`_p_avisar`](../../servicos/a0/casos/eventos.py#L40) (40–48) | — | — |
| [`_p_avisar.montar`](../../servicos/a0/casos/eventos.py#L41) (41–47) | — | — |
| [`_tipo_decisao`](../../servicos/a0/casos/eventos.py#L51) (51–52) | — | — |
| [`_caso_validado`](../../servicos/a0/casos/eventos.py#L55) (55–56) | — | [`eventos._decisao_validar`](../../servicos/a0/casos/eventos.py#L59) |
| [`_decisao_validar`](../../servicos/a0/casos/eventos.py#L59) (59–60) | — | — |
| [`Reacao`](../../servicos/a0/casos/eventos.py#L64) (64–69) | Classe | — |
| [`reacoes`](../../servicos/a0/casos/eventos.py#L94) (94–101) | Reações que valem para este evento, já com o payload montado. | [`processador.aplicar`](../../servicos/a0/casos/processador.py#L113), [`rh_fila.avisar_nova_mensagem_rh`](../../servicos/a0/web/rh_fila.py#L176) |

#### [`servicos/a0/casos/processador.py`](../../servicos/a0/casos/processador.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`tarefa`](../../servicos/a0/casos/processador.py#L28) (28–29) | — | [`jobs._rodar_agente`](../../servicos/a0/agendador/jobs.py#L67), [`processador.executar_reacoes`](../../servicos/a0/casos/processador.py#L167), [`servico._despachar`](../../servicos/a0/chat_rh/servico.py#L86), [`servico.executar`](../../servicos/a0/chat_rh/servico.py#L150), [`conversa.aplicar_resultado`](../../servicos/a0/grafo/conversa.py#L280), [`funcionario.registrar_ausencia`](../../servicos/a0/web/funcionario.py#L154), [`rh.baixa_original`](../../servicos/a0/web/rh.py#L87), [`rh_fila.decidir`](../../servicos/a0/web/rh_fila.py#L98) |
| [`caso`](../../servicos/a0/casos/processador.py#L32) (32–33) | — | [`processador._abrir_conversa_rh`](../../servicos/a0/casos/processador.py#L64), [`processador.aplicar`](../../servicos/a0/casos/processador.py#L113), [`processador.executar_reacoes`](../../servicos/a0/casos/processador.py#L167), [`processador.regras_de_entrada`](../../servicos/a0/casos/processador.py#L91), [`servico.executar`](../../servicos/a0/chat_rh/servico.py#L150), [`conversa.abrir_ou_carregar_caso`](../../servicos/a0/grafo/conversa.py#L180) |
| [`_atualizar_caso`](../../servicos/a0/casos/processador.py#L36) (36–60) | Guarda no caso o que o agente devolveu (D10: os agentes simulados não gravam nas tabelas deles). | [`processador.aplicar`](../../servicos/a0/casos/processador.py#L113) |
| [`_abrir_conversa_rh`](../../servicos/a0/casos/processador.py#L64) (64–72) | — | [`jobs.job_confirmacoes`](../../servicos/a0/agendador/jobs.py#L30), [`processador.regras_de_entrada`](../../servicos/a0/casos/processador.py#L91) |
| [`decidir_divergencia`](../../servicos/a0/casos/processador.py#L75) (75–88) | Exceção (D11): o LLM principal escreve a justificativa; sem LLM, a regra de reserva escala sempre. | [`processador.regras_de_entrada`](../../servicos/a0/casos/processador.py#L91) |
| [`regras_de_entrada`](../../servicos/a0/casos/processador.py#L91) (91–109) | Regras do próprio A0 ao entrar em certos estados (podem encadear). | [`processador.aplicar`](../../servicos/a0/casos/processador.py#L113) |
| [`aplicar`](../../servicos/a0/casos/processador.py#L113) (113–164) | Aplica o RESULTADO da tarefa `t` (linha de tarefa_agente). `chat` = {id_conversa, id_usuario} se veio da conversa. | [`jobs._rodar_agente`](../../servicos/a0/agendador/jobs.py#L67), [`processador.executar_reacoes`](../../servicos/a0/casos/processador.py#L167), [`processador.resultado_assincrono`](../../servicos/a0/casos/processador.py#L229), [`servico._despachar`](../../servicos/a0/chat_rh/servico.py#L86), [`servico.executar`](../../servicos/a0/chat_rh/servico.py#L150), [`conversa.aplicar_fora_do_grafo`](../../servicos/a0/grafo/conversa.py#L422), [`conversa.aplicar_resultado`](../../servicos/a0/grafo/conversa.py#L280), [`funcionario.registrar_ausencia`](../../servicos/a0/web/funcionario.py#L154), [`rh.baixa_original`](../../servicos/a0/web/rh.py#L87), [`rh_fila.decidir`](../../servicos/a0/web/rh_fila.py#L98) |
| [`executar_reacoes`](../../servicos/a0/casos/processador.py#L167) (167–181) | Chama os agentes das reações (uma de cada vez, na ordem da tabela) e aplica os resultados síncronos. | [`processador.aplicar`](../../servicos/a0/casos/processador.py#L113) |
| [`_notificar_fila_rh`](../../servicos/a0/casos/processador.py#L185) (185–188) | — | — |
| [`_manter_novo`](../../servicos/a0/casos/processador.py#L191) (191–192) | — | — |
| [`_registrar_baixa`](../../servicos/a0/casos/processador.py#L195) (195–201) | — | — |
| [`_avisar_tst`](../../servicos/a0/casos/processador.py#L204) (204–208) | — | — |
| [`_escalar_rh`](../../servicos/a0/casos/processador.py#L211) (211–215) | — | — |
| [`_reescalar`](../../servicos/a0/casos/processador.py#L218) (218–221) | — | — |
| [`resultado_assincrono`](../../servicos/a0/casos/processador.py#L229) (229–241) | RESULTADO que chegou depois (202). Se a conversa está esperando, retoma o grafo; senão aplica direto. | [`resultados.receber`](../../servicos/a0/agentes/resultados.py#L26) |
| [`tarefa_expirada`](../../servicos/a0/casos/processador.py#L244) (244–261) | Avisa quem esperava que o agente não respondeu (job `assincronas`). | [`resultados.expirar_vencidas`](../../servicos/a0/agentes/resultados.py#L60) |


### Chat de dados do RH

#### [`servicos/a0/chat_rh/servico.py`](../../servicos/a0/chat_rh/servico.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`intencao`](../../servicos/a0/chat_rh/servico.py#L37) (37–52) | — | [`servico.responder`](../../servicos/a0/chat_rh/servico.py#L128) |
| [`_rastro`](../../servicos/a0/chat_rh/servico.py#L55) (55–62) | — | [`servico._despachar`](../../servicos/a0/chat_rh/servico.py#L86), [`servico._propor_acao`](../../servicos/a0/chat_rh/servico.py#L100), [`servico.executar`](../../servicos/a0/chat_rh/servico.py#L150), [`servico.responder`](../../servicos/a0/chat_rh/servico.py#L128) |
| [`publicar_resultado`](../../servicos/a0/chat_rh/servico.py#L65) (65–83) | Mostra o RESULTADO do agente no chat do RH (tabela, alertas ou texto com fontes). | [`servico._despachar`](../../servicos/a0/chat_rh/servico.py#L86), [`conversa.aplicar_fora_do_grafo`](../../servicos/a0/grafo/conversa.py#L422) |
| [`_despachar`](../../servicos/a0/chat_rh/servico.py#L86) (86–97) | — | [`servico.responder`](../../servicos/a0/chat_rh/servico.py#L128) |
| [`_propor_acao`](../../servicos/a0/chat_rh/servico.py#L100) (100–125) | — | [`servico.responder`](../../servicos/a0/chat_rh/servico.py#L128) |
| [`responder`](../../servicos/a0/chat_rh/servico.py#L128) (128–147) | — | [`rh_chat.mensagem`](../../servicos/a0/web/rh_chat.py#L51) |
| [`executar`](../../servicos/a0/chat_rh/servico.py#L150) (150–186) | 'Sim, executar' (ou 'Cancelar') de uma ação proposta. Só roda uma vez, e só na conversa do próprio RH. | [`rh_chat.cancelar`](../../servicos/a0/web/rh_chat.py#L64), [`rh_chat.executar`](../../servicos/a0/web/rh_chat.py#L58) |


### Entregas e SMTP

#### [`servicos/a0/entrega/email.py`](../../servicos/a0/entrega/email.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`config_smtp`](../../servicos/a0/entrega/email.py#L14) (14–18) | — | [`email.enviar`](../../servicos/a0/entrega/email.py#L21), [`email.testar`](../../servicos/a0/entrega/email.py#L34) |
| [`enviar`](../../servicos/a0/entrega/email.py#L21) (21–31) | — | [`servico.enviar_email`](../../servicos/a0/entrega/servico.py#L144), [`admin.testar_smtp`](../../servicos/a0/web/admin.py#L290), [`funcionario.confirmar_email`](../../servicos/a0/web/funcionario.py#L270), [`funcionario.pedir_troca_email`](../../servicos/a0/web/funcionario.py#L251) |
| [`testar`](../../servicos/a0/entrega/email.py#L34) (34–41) | — | [`admin.testar_smtp`](../../servicos/a0/web/admin.py#L290), [`admin_agentes.verificar_saude`](../../servicos/a0/web/admin_agentes.py#L155) |

#### [`servicos/a0/entrega/servico.py`](../../servicos/a0/entrega/servico.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`destinatarios`](../../servicos/a0/entrega/servico.py#L28) (28–38) | Resolve `para {perfil, id_colaborador}` em usuários ativos. | [`servico.avisar_perfil`](../../servicos/a0/entrega/servico.py#L135), [`servico.enfileirar`](../../servicos/a0/entrega/servico.py#L72) |
| [`_proximo_turno`](../../servicos/a0/entrega/servico.py#L41) (41–48) | — | [`servico.motivo_espera`](../../servicos/a0/entrega/servico.py#L51) |
| [`motivo_espera`](../../servicos/a0/entrega/servico.py#L51) (51–69) | Para avisos e lembretes: devolve (motivo, quando entregar). Sem motivo = agora. | [`servico.enfileirar`](../../servicos/a0/entrega/servico.py#L72) |
| [`enfileirar`](../../servicos/a0/entrega/servico.py#L72) (72–109) | Grava as entregas de uma Saída. Idempotente por (origem, canal, destinatário). Devolve ids de e-mail a enviar já. | [`processador.aplicar`](../../servicos/a0/casos/processador.py#L113), [`servico.entregar_simples`](../../servicos/a0/entrega/servico.py#L118) |
| [`mandar_emails`](../../servicos/a0/entrega/servico.py#L112) (112–115) | Dispara os e-mails em segundo plano (depois do commit). | [`jobs.job_confirmacoes`](../../servicos/a0/agendador/jobs.py#L30), [`processador.aplicar`](../../servicos/a0/casos/processador.py#L113) |
| [`entregar_simples`](../../servicos/a0/entrega/servico.py#L118) (118–132) | Atalho para mensagens próprias do A0 (avisos ao RH, ao TST...). | [`jobs.job_confirmacoes`](../../servicos/a0/agendador/jobs.py#L30), [`processador.tarefa_expirada`](../../servicos/a0/casos/processador.py#L244), [`servico.avisar_perfil`](../../servicos/a0/entrega/servico.py#L135), [`rh_fila.avisar_nova_mensagem_rh`](../../servicos/a0/web/rh_fila.py#L176) |
| [`avisar_perfil`](../../servicos/a0/entrega/servico.py#L135) (135–137) | — | [`jobs.job_confirmacoes`](../../servicos/a0/agendador/jobs.py#L30), [`processador._avisar_tst`](../../servicos/a0/casos/processador.py#L204), [`processador._escalar_rh`](../../servicos/a0/casos/processador.py#L211), [`processador._notificar_fila_rh`](../../servicos/a0/casos/processador.py#L185), [`processador._reescalar`](../../servicos/a0/casos/processador.py#L218), [`processador.regras_de_entrada`](../../servicos/a0/casos/processador.py#L91), [`processador.tarefa_expirada`](../../servicos/a0/casos/processador.py#L244), [`servico.enviar_email`](../../servicos/a0/entrega/servico.py#L144), [`conversa.responder_a0`](../../servicos/a0/grafo/conversa.py#L125) |
| [`link_lida`](../../servicos/a0/entrega/servico.py#L140) (140–141) | — | [`servico.enviar_email`](../../servicos/a0/entrega/servico.py#L144) |
| [`enviar_email`](../../servicos/a0/entrega/servico.py#L144) (144–172) | — | [`servico.entregar_pendentes`](../../servicos/a0/entrega/servico.py#L175) |
| [`entregar_pendentes`](../../servicos/a0/entrega/servico.py#L175) (175–184) | Job `entregas`: libera o painel que venceu e envia/reenvia os e-mails. | [`jobs.job_entregas`](../../servicos/a0/agendador/jobs.py#L20) |
| [`marcar_lida`](../../servicos/a0/entrega/servico.py#L187) (187–191) | — | [`mensagens.lida_por_email`](../../servicos/a0/web/mensagens.py#L106), [`mensagens.ver_aviso`](../../servicos/a0/web/mensagens.py#L60) |


### Agendamento

#### [`servicos/a0/agendador/agenda.py`](../../servicos/a0/agendador/agenda.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`gatilho`](../../servicos/a0/agendador/agenda.py#L24) (24–27) | — | [`agenda.reprogramar`](../../servicos/a0/agendador/agenda.py#L50), [`admin.salvar_job`](../../servicos/a0/web/admin.py#L347) |
| [`executar`](../../servicos/a0/agendador/agenda.py#L30) (30–47) | Roda o job (um de cada vez por nome) e grava o resultado. | [`admin.executar_job`](../../servicos/a0/web/admin.py#L366) |
| [`reprogramar`](../../servicos/a0/agendador/agenda.py#L50) (50–61) | — | [`agenda.iniciar`](../../servicos/a0/agendador/agenda.py#L71), [`admin.salvar_job`](../../servicos/a0/web/admin.py#L347) |
| [`proxima_execucao`](../../servicos/a0/agendador/agenda.py#L64) (64–68) | — | [`admin._jobs`](../../servicos/a0/web/admin.py#L332) |
| [`iniciar`](../../servicos/a0/agendador/agenda.py#L71) (71–76) | — | [`principal.ciclo`](../../servicos/a0/principal.py#L36) |
| [`parar`](../../servicos/a0/agendador/agenda.py#L79) (79–81) | — | [`principal.ciclo`](../../servicos/a0/principal.py#L36) |

#### [`servicos/a0/agendador/jobs.py`](../../servicos/a0/agendador/jobs.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`job_entregas`](../../servicos/a0/agendador/jobs.py#L20) (20–22) | — | — |
| [`job_assincronas`](../../servicos/a0/agendador/jobs.py#L25) (25–27) | — | — |
| [`job_confirmacoes`](../../servicos/a0/agendador/jobs.py#L30) (30–64) | Casos RECEBIDO sem conferência: lembrete em 24 h, escala ao RH em 72 h. Também encerra no retorno. | — |
| [`_rodar_agente`](../../servicos/a0/agendador/jobs.py#L67) (67–74) | — | [`jobs.job_lembretes_pausa`](../../servicos/a0/agendador/jobs.py#L81), [`jobs.job_recomendacao`](../../servicos/a0/agendador/jobs.py#L86), [`jobs.job_rotina_a3`](../../servicos/a0/agendador/jobs.py#L77) |
| [`job_rotina_a3`](../../servicos/a0/agendador/jobs.py#L77) (77–78) | — | — |
| [`job_lembretes_pausa`](../../servicos/a0/agendador/jobs.py#L81) (81–83) | — | — |
| [`job_recomendacao`](../../servicos/a0/agendador/jobs.py#L86) (86–87) | — | — |
| [`job_limpeza`](../../servicos/a0/agendador/jobs.py#L90) (90–93) | — | — |


### Pacotes compartilhados

#### [`pacotes/sinergia_comum/bd.py`](../../pacotes/sinergia_comum/bd.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`url`](../../pacotes/sinergia_comum/bd.py#L17) (17–23) | — | [`bd.criar_engine`](../../pacotes/sinergia_comum/bd.py#L31), [`bd.url_psycopg`](../../pacotes/sinergia_comum/bd.py#L26) |
| [`url_psycopg`](../../pacotes/sinergia_comum/bd.py#L26) (26–28) | URL no formato aceito pelo psycopg puro (usado pelo checkpoint do LangGraph). | [`conversa.iniciar`](../../servicos/a0/grafo/conversa.py#L360) |
| [`criar_engine`](../../pacotes/sinergia_comum/bd.py#L31) (31–34) | — | [`bd.engine`](../../servicos/a0/bd.py#L17), [`semear.executar`](../../servicos/dados_ficticios/semear.py#L143), [`__main__.main`](../../servicos/db_init/__main__.py#L45), [`restaurar.restaurar`](../../servicos/db_init/restaurar.py#L34) |

#### [`pacotes/sinergia_comum/cifra.py`](../../pacotes/sinergia_comum/cifra.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_fernet`](../../pacotes/sinergia_comum/cifra.py#L14) (14–18) | — | [`cifra.cifrar`](../../pacotes/sinergia_comum/cifra.py#L21), [`cifra.decifrar`](../../pacotes/sinergia_comum/cifra.py#L25) |
| [`cifrar`](../../pacotes/sinergia_comum/cifra.py#L21) (21–22) | — | [`cadastro.registrar`](../../servicos/a0/agentes/cadastro.py#L37), [`admin.salvar_groq`](../../servicos/a0/web/admin.py#L255), [`configuracao_inicial.aplicar`](../../servicos/dados_ficticios/configuracao_inicial.py#L133) |
| [`decifrar`](../../pacotes/sinergia_comum/cifra.py#L25) (25–31) | — | [`cadastro.agente_do_token`](../../servicos/a0/agentes/cadastro.py#L67), [`cadastro.token`](../../servicos/a0/agentes/cadastro.py#L131), [`llm.config`](../../servicos/a0/llm.py#L56), [`admin.tela_integracoes`](../../servicos/a0/web/admin.py#L243) |
| [`mascarar`](../../pacotes/sinergia_comum/cifra.py#L34) (34–40) | Mostra só os 4 últimos caracteres: 'gsk_…a1b2'. | [`cadastro.gerar_codigo`](../../servicos/a0/agentes/cadastro.py#L120), [`cadastro.registrar`](../../servicos/a0/agentes/cadastro.py#L37), [`admin.salvar_groq`](../../servicos/a0/web/admin.py#L255), [`admin.tela_integracoes`](../../servicos/a0/web/admin.py#L243) |

#### [`pacotes/sinergia_comum/config.py`](../../pacotes/sinergia_comum/config.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_env`](../../pacotes/sinergia_comum/config.py#L13) (13–14) | — | — |
| [`Config`](../../pacotes/sinergia_comum/config.py#L18) (18–54) | Classe | [`config.carregar`](../../pacotes/sinergia_comum/config.py#L57) |
| [`Config.desenvolvimento`](../../pacotes/sinergia_comum/config.py#L53) (53–54) | — | — |
| [`carregar`](../../pacotes/sinergia_comum/config.py#L57) (57–59) | Lê o ambiente a cada chamada (útil nos testes que mudam variáveis). | [`bd.url`](../../pacotes/sinergia_comum/bd.py#L17), [`cifra._fernet`](../../pacotes/sinergia_comum/cifra.py#L14), [`agentes.baixar_arquivo`](../../servicos/a0/api/agentes.py#L65), [`agentes.link_arquivo`](../../servicos/a0/api/agentes.py#L59), [`arquivos.salvar`](../../servicos/a0/arquivos.py#L23), [`arquivos.servir`](../../servicos/a0/arquivos.py#L43), [`email.config_smtp`](../../servicos/a0/entrega/email.py#L14), [`servico.link_lida`](../../servicos/a0/entrega/servico.py#L140), [`principal.ciclo`](../../servicos/a0/principal.py#L36), [`seguranca._assinar`](../../servicos/a0/seguranca.py#L17), [`admin.restaurar`](../../servicos/a0/web/admin.py#L393), [`admin.tela_agendamentos`](../../servicos/a0/web/admin.py#L342), [`admin.tela_restaurar`](../../servicos/a0/web/admin.py#L388), [`admin_agentes.tela_saude`](../../servicos/a0/web/admin_agentes.py#L185), [`configuracao_inicial.aplicar`](../../servicos/dados_ficticios/configuracao_inicial.py#L133), [`semear.executar`](../../servicos/dados_ficticios/semear.py#L143), [`semear.gerar_e_gravar`](../../servicos/dados_ficticios/semear.py#L128), [`__main__.definir_data_referencia`](../../servicos/db_init/__main__.py#L34), [`papeis.criar_papeis`](../../servicos/db_init/papeis.py#L22), [`restaurar.fazer_backup`](../../servicos/db_init/restaurar.py#L23), [`restaurar.restaurar`](../../servicos/db_init/restaurar.py#L34) |

#### [`pacotes/sinergia_comum/json_html.py`](../../pacotes/sinergia_comum/json_html.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`json_colorido`](../../pacotes/sinergia_comum/json_html.py#L12) (12–31) | — | — |
| [`json_colorido.troca`](../../pacotes/sinergia_comum/json_html.py#L15) (15–23) | — | — |

#### [`pacotes/sinergia_comum/logs.py`](../../pacotes/sinergia_comum/logs.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`configurar`](../../pacotes/sinergia_comum/logs.py#L9) (9–19) | — | — |

#### [`pacotes/sinergia_comum/protecao.py`](../../pacotes/sinergia_comum/protecao.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`remover_dados_sensiveis`](../../pacotes/sinergia_comum/protecao.py#L15) (15–19) | — | [`servico.responder`](../../servicos/a0/chat_rh/servico.py#L128), [`servico.enfileirar`](../../servicos/a0/entrega/servico.py#L72), [`conversa.proteger`](../../servicos/a0/grafo/conversa.py#L71), [`mensagens.publicar`](../../servicos/a0/grafo/mensagens.py#L36), [`llm._chamar`](../../servicos/a0/llm.py#L86) |

#### [`pacotes/sinergia_comum/tempo.py`](../../pacotes/sinergia_comum/tempo.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`data_referencia`](../../pacotes/sinergia_comum/tempo.py#L17) (17–19) | — | [`tempo.agora`](../../pacotes/sinergia_comum/tempo.py#L22) |
| [`agora`](../../pacotes/sinergia_comum/tempo.py#L22) (22–27) | — | [`tempo.hoje`](../../pacotes/sinergia_comum/tempo.py#L30), [`jobs.job_lembretes_pausa`](../../servicos/a0/agendador/jobs.py#L81), [`cadastro.gerar_codigo`](../../servicos/a0/agentes/cadastro.py#L120), [`cliente.despachar`](../../servicos/a0/agentes/cliente.py#L59), [`arquivos.salvar`](../../servicos/a0/arquivos.py#L23), [`rotas.entrar`](../../servicos/a0/autenticacao/rotas.py#L43), [`sessao.criar`](../../servicos/a0/autenticacao/sessao.py#L17), [`servico.executar`](../../servicos/a0/chat_rh/servico.py#L150), [`servico.enfileirar`](../../servicos/a0/entrega/servico.py#L72), [`funcionario.confirmar_email`](../../servicos/a0/web/funcionario.py#L270), [`funcionario.tela_inicio`](../../servicos/a0/web/funcionario.py#L46), [`rh.baixa_original`](../../servicos/a0/web/rh.py#L87), [`rh.tela_alertas`](../../servicos/a0/web/rh.py#L116), [`semear.gerar_e_gravar`](../../servicos/dados_ficticios/semear.py#L128), [`restaurar.fazer_backup`](../../servicos/db_init/restaurar.py#L23) |
| [`hoje`](../../pacotes/sinergia_comum/tempo.py#L30) (30–31) | — | [`jobs.job_confirmacoes`](../../servicos/a0/agendador/jobs.py#L30), [`jobs.job_recomendacao`](../../servicos/a0/agendador/jobs.py#L86), [`jobs.job_rotina_a3`](../../servicos/a0/agendador/jobs.py#L77), [`dashboard.dados_aba`](../../servicos/a0/web/dashboard.py#L82), [`funcionario.registrar_ausencia`](../../servicos/a0/web/funcionario.py#L154), [`funcionario.tela_ausencia`](../../servicos/a0/web/funcionario.py#L149), [`rh.ficha`](../../servicos/a0/web/rh.py#L302), [`semear.executar`](../../servicos/dados_ficticios/semear.py#L143), [`semear.gerar_e_gravar`](../../servicos/dados_ficticios/semear.py#L128) |
| [`iso`](../../pacotes/sinergia_comum/tempo.py#L34) (34–38) | ISO 8601 com fuso (-03:00), como pede o protocolo. | — |

#### [`pacotes/sinergia_contratos/catalogo.py`](../../pacotes/sinergia_contratos/catalogo.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`acoes_do_agente`](../../pacotes/sinergia_contratos/catalogo.py#L48) (48–50) | Ações para o cartão do agente (GET /cartao). | — |

#### [`pacotes/sinergia_contratos/envelope.py`](../../pacotes/sinergia_contratos/envelope.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_Base`](../../pacotes/sinergia_contratos/envelope.py#L22) (22–23) | Classe | — |
| [`Correlacao`](../../pacotes/sinergia_contratos/envelope.py#L26) (26–29) | Classe | [`envelope.nova_tarefa`](../../pacotes/sinergia_contratos/envelope.py#L132) |
| [`Contexto`](../../pacotes/sinergia_contratos/envelope.py#L32) (32–36) | Classe | — |
| [`Para`](../../pacotes/sinergia_contratos/envelope.py#L39) (39–41) | Classe | — |
| [`Saida`](../../pacotes/sinergia_contratos/envelope.py#L44) (44–53) | Classe | — |
| [`Evento`](../../pacotes/sinergia_contratos/envelope.py#L56) (56–64) | Classe | — |
| [`Evento._tipo_conhecido`](../../pacotes/sinergia_contratos/envelope.py#L61) (61–64) | — | — |
| [`Decisao`](../../pacotes/sinergia_contratos/envelope.py#L67) (67–71) | Classe | — |
| [`Erro`](../../pacotes/sinergia_contratos/envelope.py#L74) (74–77) | Classe | — |
| [`_Envelope`](../../pacotes/sinergia_contratos/envelope.py#L80) (80–93) | Classe | — |
| [`_Envelope._acao_conhecida`](../../pacotes/sinergia_contratos/envelope.py#L90) (90–93) | — | — |
| [`Tarefa`](../../pacotes/sinergia_contratos/envelope.py#L96) (96–108) | Classe | [`envelope.nova_tarefa`](../../pacotes/sinergia_contratos/envelope.py#L132) |
| [`Tarefa._destino_certo`](../../pacotes/sinergia_contratos/envelope.py#L102) (102–108) | — | — |
| [`Resultado`](../../pacotes/sinergia_contratos/envelope.py#L111) (111–129) | Classe | [`envelope.resultado_para`](../../pacotes/sinergia_contratos/envelope.py#L140) |
| [`Resultado._coerente`](../../pacotes/sinergia_contratos/envelope.py#L122) (122–129) | — | — |
| [`nova_tarefa`](../../pacotes/sinergia_contratos/envelope.py#L132) (132–137) | — | — |
| [`resultado_para`](../../pacotes/sinergia_contratos/envelope.py#L140) (140–142) | — | — |

#### [`pacotes/sinergia_contratos/exportar.py`](../../pacotes/sinergia_contratos/exportar.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`main`](../../pacotes/sinergia_contratos/exportar.py#L12) (12–19) | — | — |


### Contraparte dos simuladores

#### [`agentes_sim/agente_sim/armazem.py`](../../agentes_sim/agente_sim/armazem.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`agora`](../../agentes_sim/agente_sim/armazem.py#L20) (20–21) | — | [`armazem.Armazem.nova`](../../agentes_sim/agente_sim/armazem.py#L54), [`servidor.enviar_resultado`](../../agentes_sim/agente_sim/servidor.py#L217), [`servidor.receber_tarefa`](../../agentes_sim/agente_sim/servidor.py#L163), [`servidor.sinal`](../../agentes_sim/agente_sim/servidor.py#L78) |
| [`Armazem`](../../agentes_sim/agente_sim/armazem.py#L24) (24–101) | Classe | [`servidor.ciclo`](../../agentes_sim/agente_sim/servidor.py#L115) |
| [`Armazem.__init__`](../../agentes_sim/agente_sim/armazem.py#L25) (25–39) | — | — |
| [`Armazem.get`](../../agentes_sim/agente_sim/armazem.py#L42) (42–45) | — | — |
| [`Armazem.set`](../../agentes_sim/agente_sim/armazem.py#L47) (47–51) | — | — |
| [`Armazem.nova`](../../agentes_sim/agente_sim/armazem.py#L54) (54–63) | — | — |
| [`Armazem.atualizar`](../../agentes_sim/agente_sim/armazem.py#L65) (65–72) | — | — |
| [`Armazem.obter`](../../agentes_sim/agente_sim/armazem.py#L74) (74–77) | — | — |
| [`Armazem.listar`](../../agentes_sim/agente_sim/armazem.py#L79) (79–84) | — | — |
| [`Armazem.pendentes`](../../agentes_sim/agente_sim/armazem.py#L86) (86–88) | — | — |
| [`Armazem.limpar`](../../agentes_sim/agente_sim/armazem.py#L90) (90–93) | — | — |
| [`Armazem._dict`](../../agentes_sim/agente_sim/armazem.py#L96) (96–101) | — | [`armazem.Armazem.obter`](../../agentes_sim/agente_sim/armazem.py#L74) |

#### [`agentes_sim/agente_sim/modelos.py`](../../agentes_sim/agente_sim/modelos.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_br`](../../agentes_sim/agente_sim/modelos.py#L25) (25–29) | — | — |
| [`_mais_uteis`](../../agentes_sim/agente_sim/modelos.py#L32) (32–37) | — | [`modelos.variaveis`](../../agentes_sim/agente_sim/modelos.py#L71) |
| [`variantes`](../../agentes_sim/agente_sim/modelos.py#L40) (40–44) | Variantes da ação (arquivos <acao>__<variante>.json) + as de erro comuns. | [`modelos.escolher_variante`](../../agentes_sim/agente_sim/modelos.py#L60), [`servidor._opcoes_variantes`](../../agentes_sim/agente_sim/servidor.py#L298), [`servidor.parcial_detalhe`](../../agentes_sim/agente_sim/servidor.py#L321) |
| [`padroes`](../../agentes_sim/agente_sim/modelos.py#L47) (47–48) | — | [`modelos.escolher_variante`](../../agentes_sim/agente_sim/modelos.py#L60), [`servidor._opcoes_variantes`](../../agentes_sim/agente_sim/servidor.py#L298), [`servidor._padroes_efetivos`](../../agentes_sim/agente_sim/servidor.py#L293) |
| [`carregar`](../../agentes_sim/agente_sim/modelos.py#L51) (51–57) | — | [`modelos.corpo_editavel`](../../agentes_sim/agente_sim/modelos.py#L146), [`modelos.montar_resultado`](../../agentes_sim/agente_sim/modelos.py#L134) |
| [`escolher_variante`](../../agentes_sim/agente_sim/modelos.py#L60) (60–68) | Variantes "virtuais": seguem a própria TAREFA (decisão do RH, intenção da pergunta). | [`modelos.corpo_editavel`](../../agentes_sim/agente_sim/modelos.py#L146), [`modelos.montar_resultado`](../../agentes_sim/agente_sim/modelos.py#L134), [`servidor.parcial_detalhe`](../../agentes_sim/agente_sim/servidor.py#L321), [`servidor.receber_tarefa`](../../agentes_sim/agente_sim/servidor.py#L163) |
| [`variaveis`](../../agentes_sim/agente_sim/modelos.py#L71) (71–118) | — | [`modelos.corpo_editavel`](../../agentes_sim/agente_sim/modelos.py#L146), [`modelos.montar_resultado`](../../agentes_sim/agente_sim/modelos.py#L134) |
| [`_preencher`](../../agentes_sim/agente_sim/modelos.py#L121) (121–131) | — | [`modelos._preencher`](../../agentes_sim/agente_sim/modelos.py#L121), [`modelos.corpo_editavel`](../../agentes_sim/agente_sim/modelos.py#L146), [`modelos.montar_resultado`](../../agentes_sim/agente_sim/modelos.py#L134) |
| [`montar_resultado`](../../agentes_sim/agente_sim/modelos.py#L134) (134–143) | Monta o RESULTADO (envelope completo) para a TAREFA; `corpo` substitui o modelo (edição manual). | [`servidor.enviar_resultado`](../../agentes_sim/agente_sim/servidor.py#L217), [`servidor.receber_tarefa`](../../agentes_sim/agente_sim/servidor.py#L163) |
| [`corpo_editavel`](../../agentes_sim/agente_sim/modelos.py#L146) (146–149) | Só a parte que a pessoa edita no console (sem os campos fixos do envelope). | [`servidor.parcial_corpo`](../../agentes_sim/agente_sim/servidor.py#L335), [`servidor.parcial_detalhe`](../../agentes_sim/agente_sim/servidor.py#L321) |
| [`validar_tarefa`](../../agentes_sim/agente_sim/modelos.py#L152) (152–153) | — | [`servidor.receber_tarefa`](../../agentes_sim/agente_sim/servidor.py#L163) |
| [`acoes`](../../agentes_sim/agente_sim/modelos.py#L156) (156–157) | — | [`servidor._padroes_efetivos`](../../agentes_sim/agente_sim/servidor.py#L293), [`servidor.console`](../../agentes_sim/agente_sim/servidor.py#L304) |

#### [`agentes_sim/agente_sim/servidor.py`](../../agentes_sim/agente_sim/servidor.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`cartao`](../../agentes_sim/agente_sim/servidor.py#L53) (53–55) | — | [`servidor.registrar`](../../agentes_sim/agente_sim/servidor.py#L63), [`servidor.ver_cartao`](../../agentes_sim/agente_sim/servidor.py#L212) |
| [`modo`](../../agentes_sim/agente_sim/servidor.py#L58) (58–59) | — | [`servidor._contexto_cabecalho`](../../agentes_sim/agente_sim/servidor.py#L288), [`servidor.api_config`](../../agentes_sim/agente_sim/servidor.py#L267), [`servidor.api_estado`](../../agentes_sim/agente_sim/servidor.py#L282), [`servidor.cartao`](../../agentes_sim/agente_sim/servidor.py#L53), [`servidor.receber_tarefa`](../../agentes_sim/agente_sim/servidor.py#L163), [`servidor.saude`](../../agentes_sim/agente_sim/servidor.py#L206), [`servidor.sinal`](../../agentes_sim/agente_sim/servidor.py#L78) |
| [`registrar`](../../agentes_sim/agente_sim/servidor.py#L63) (63–75) | — | [`servidor.laco_cadastro`](../../agentes_sim/agente_sim/servidor.py#L92) |
| [`sinal`](../../agentes_sim/agente_sim/servidor.py#L78) (78–89) | — | [`servidor.laco_cadastro`](../../agentes_sim/agente_sim/servidor.py#L92) |
| [`laco_cadastro`](../../agentes_sim/agente_sim/servidor.py#L92) (92–111) | Cadastra no A0 (tenta a cada 10 s se o A0 estiver fora) e manda o sinal de vida a cada 60 s. | [`servidor.ciclo`](../../agentes_sim/agente_sim/servidor.py#L115) |
| [`ciclo`](../../agentes_sim/agente_sim/servidor.py#L115) (115–122) | — | — |
| [`_autorizado`](../../agentes_sim/agente_sim/servidor.py#L133) (133–139) | — | [`servidor.receber_tarefa`](../../agentes_sim/agente_sim/servidor.py#L163) |
| [`_erros`](../../agentes_sim/agente_sim/servidor.py#L142) (142–143) | — | [`servidor.api_enviar`](../../agentes_sim/agente_sim/servidor.py#L256), [`servidor.console_enviar`](../../agentes_sim/agente_sim/servidor.py#L350), [`servidor.receber_tarefa`](../../agentes_sim/agente_sim/servidor.py#L163) |
| [`_baixar_arquivo`](../../agentes_sim/agente_sim/servidor.py#L146) (146–159) | A1: baixa o anexo pelo link temporário e confere o sha256 (prova que o link funciona). | [`servidor.receber_tarefa`](../../agentes_sim/agente_sim/servidor.py#L163) |
| [`receber_tarefa`](../../agentes_sim/agente_sim/servidor.py#L163) (163–202) | `POST /tarefas` | — |
| [`saude`](../../agentes_sim/agente_sim/servidor.py#L206) (206–208) | `GET /saude` | — |
| [`ver_cartao`](../../agentes_sim/agente_sim/servidor.py#L212) (212–213) | `GET /cartao` | — |
| [`enviar_resultado`](../../agentes_sim/agente_sim/servidor.py#L217) (217–237) | Monta (do modelo ou do JSON editado), valida e envia o RESULTADO ao A0 (forma assíncrona). | [`servidor.api_enviar`](../../agentes_sim/agente_sim/servidor.py#L256), [`servidor.console_enviar`](../../agentes_sim/agente_sim/servidor.py#L350) |
| [`api_tarefas`](../../agentes_sim/agente_sim/servidor.py#L242) (242–243) | `GET /api/tarefas` | — |
| [`api_tarefa`](../../agentes_sim/agente_sim/servidor.py#L247) (247–252) | `GET /api/tarefas/{id_mensagem}` | — |
| [`api_enviar`](../../agentes_sim/agente_sim/servidor.py#L256) (256–263) | `POST /api/tarefas/{id_mensagem}/enviar` | — |
| [`api_config`](../../agentes_sim/agente_sim/servidor.py#L267) (267–278) | `POST /api/config` | — |
| [`api_estado`](../../agentes_sim/agente_sim/servidor.py#L282) (282–284) | `GET /api/estado` | — |
| [`_contexto_cabecalho`](../../agentes_sim/agente_sim/servidor.py#L288) (288–290) | — | [`servidor.console`](../../agentes_sim/agente_sim/servidor.py#L304), [`servidor.parcial_cabecalho`](../../agentes_sim/agente_sim/servidor.py#L311) |
| [`_padroes_efetivos`](../../agentes_sim/agente_sim/servidor.py#L293) (293–295) | — | [`servidor.console`](../../agentes_sim/agente_sim/servidor.py#L304) |
| [`_opcoes_variantes`](../../agentes_sim/agente_sim/servidor.py#L298) (298–300) | — | [`servidor.console`](../../agentes_sim/agente_sim/servidor.py#L304) |
| [`console`](../../agentes_sim/agente_sim/servidor.py#L304) (304–307) | `GET /` | — |
| [`parcial_cabecalho`](../../agentes_sim/agente_sim/servidor.py#L311) (311–312) | `GET /parcial/cabecalho` | [`servidor.console_atraso`](../../agentes_sim/agente_sim/servidor.py#L374), [`servidor.console_modo`](../../agentes_sim/agente_sim/servidor.py#L366), [`servidor.console_recadastrar`](../../agentes_sim/agente_sim/servidor.py#L386) |
| [`parcial_tarefas`](../../agentes_sim/agente_sim/servidor.py#L316) (316–317) | `GET /parcial/tarefas` | [`servidor.console_limpar`](../../agentes_sim/agente_sim/servidor.py#L394) |
| [`parcial_detalhe`](../../agentes_sim/agente_sim/servidor.py#L321) (321–331) | `GET /parcial/tarefas/{id_mensagem}` | [`servidor.console_enviar`](../../agentes_sim/agente_sim/servidor.py#L350) |
| [`parcial_corpo`](../../agentes_sim/agente_sim/servidor.py#L335) (335–338) | `GET /parcial/corpo/{id_mensagem}` | — |
| [`ver_arquivo`](../../agentes_sim/agente_sim/servidor.py#L342) (342–346) | `GET /tarefas/{id_mensagem}/arquivo` | — |
| [`console_enviar`](../../agentes_sim/agente_sim/servidor.py#L350) (350–362) | `POST /parcial/tarefas/{id_mensagem}/enviar` | — |
| [`console_modo`](../../agentes_sim/agente_sim/servidor.py#L366) (366–370) | `POST /parcial/modo` | — |
| [`console_atraso`](../../agentes_sim/agente_sim/servidor.py#L374) (374–376) | `POST /parcial/atraso` | — |
| [`console_variante`](../../agentes_sim/agente_sim/servidor.py#L380) (380–382) | `POST /parcial/variante` | — |
| [`console_recadastrar`](../../agentes_sim/agente_sim/servidor.py#L386) (386–390) | `POST /parcial/recadastrar` | — |
| [`console_limpar`](../../agentes_sim/agente_sim/servidor.py#L394) (394–396) | `POST /parcial/limpar` | — |


### Inicialização do banco e dados fictícios

#### [`servicos/dados_ficticios/configuracao_inicial.py`](../../servicos/dados_ficticios/configuracao_inicial.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`parametros`](../../servicos/dados_ficticios/configuracao_inicial.py#L116) (116–130) | — | [`configuracao_inicial.aplicar`](../../servicos/dados_ficticios/configuracao_inicial.py#L133) |
| [`aplicar`](../../servicos/dados_ficticios/configuracao_inicial.py#L133) (133–183) | — | [`semear.executar`](../../servicos/dados_ficticios/semear.py#L143) |
| [`aplicar.ins`](../../servicos/dados_ficticios/configuracao_inicial.py#L138) (138–142) | — | — |

#### [`servicos/dados_ficticios/gerador.py`](../../servicos/dados_ficticios/gerador.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`dt`](../../servicos/dados_ficticios/gerador.py#L76) (76–77) | — | [`gerador.Gerador.beneficios_bem_estar`](../../servicos/dados_ficticios/gerador.py#L663), [`gerador.Gerador.novo_atestado`](../../servicos/dados_ficticios/gerador.py#L444), [`gerador.Gerador.pessoas`](../../servicos/dados_ficticios/gerador.py#L174), [`gerador.Gerador.profissionais`](../../servicos/dados_ficticios/gerador.py#L402), [`gerador.Gerador.usuarios`](../../servicos/dados_ficticios/gerador.py#L273) |
| [`Gerador`](../../servicos/dados_ficticios/gerador.py#L80) (80–827) | Classe | [`semear.gerar_e_gravar`](../../servicos/dados_ficticios/semear.py#L128) |
| [`Gerador.__init__`](../../servicos/dados_ficticios/gerador.py#L81) (81–93) | — | — |
| [`Gerador.novo_id`](../../servicos/dados_ficticios/gerador.py#L96) (96–98) | — | [`gerador.Gerador.alerta`](../../servicos/dados_ficticios/gerador.py#L712), [`gerador.Gerador.alertas`](../../servicos/dados_ficticios/gerador.py#L729), [`gerador.Gerador.beneficios_bem_estar`](../../servicos/dados_ficticios/gerador.py#L663), [`gerador.Gerador.epis`](../../servicos/dados_ficticios/gerador.py#L623), [`gerador.Gerador.ferias`](../../servicos/dados_ficticios/gerador.py#L304), [`gerador.Gerador.novo_atestado`](../../servicos/dados_ficticios/gerador.py#L444), [`gerador.Gerador.sst`](../../servicos/dados_ficticios/gerador.py#L568) |
| [`Gerador.add`](../../servicos/dados_ficticios/gerador.py#L100) (100–102) | — | [`gerador.Gerador.alerta`](../../servicos/dados_ficticios/gerador.py#L712), [`gerador.Gerador.alertas`](../../servicos/dados_ficticios/gerador.py#L729), [`gerador.Gerador.beneficios_bem_estar`](../../servicos/dados_ficticios/gerador.py#L663), [`gerador.Gerador.epis`](../../servicos/dados_ficticios/gerador.py#L623), [`gerador.Gerador.estrutura`](../../servicos/dados_ficticios/gerador.py#L111), [`gerador.Gerador.ferias`](../../servicos/dados_ficticios/gerador.py#L304), [`gerador.Gerador.novo_atestado`](../../servicos/dados_ficticios/gerador.py#L444), [`gerador.Gerador.pessoas`](../../servicos/dados_ficticios/gerador.py#L174), [`gerador.Gerador.profissionais`](../../servicos/dados_ficticios/gerador.py#L402), [`gerador.Gerador.sst`](../../servicos/dados_ficticios/gerador.py#L568), [`gerador.Gerador.usuarios`](../../servicos/dados_ficticios/gerador.py#L273) |
| [`Gerador.livre`](../../servicos/dados_ficticios/gerador.py#L104) (104–105) | — | [`gerador.Gerador._um_atestado_natural`](../../servicos/dados_ficticios/gerador.py#L485), [`gerador.Gerador.ferias`](../../servicos/dados_ficticios/gerador.py#L304) |
| [`Gerador.ativo_em`](../../servicos/dados_ficticios/gerador.py#L107) (107–108) | — | [`gerador.Gerador._um_atestado_natural`](../../servicos/dados_ficticios/gerador.py#L485), [`gerador.Gerador.ponto`](../../servicos/dados_ficticios/gerador.py#L536), [`gerador.Gerador.sst`](../../servicos/dados_ficticios/gerador.py#L568) |
| [`Gerador.estrutura`](../../servicos/dados_ficticios/gerador.py#L111) (111–171) | — | [`gerador.Gerador.gerar`](../../servicos/dados_ficticios/gerador.py#L811) |
| [`Gerador.pessoas`](../../servicos/dados_ficticios/gerador.py#L174) (174–270) | — | [`gerador.Gerador.gerar`](../../servicos/dados_ficticios/gerador.py#L811) |
| [`Gerador.usuarios`](../../servicos/dados_ficticios/gerador.py#L273) (273–301) | — | [`gerador.Gerador.gerar`](../../servicos/dados_ficticios/gerador.py#L811) |
| [`Gerador.ferias`](../../servicos/dados_ficticios/gerador.py#L304) (304–399) | — | [`gerador.Gerador.gerar`](../../servicos/dados_ficticios/gerador.py#L811) |
| [`Gerador.profissionais`](../../servicos/dados_ficticios/gerador.py#L402) (402–416) | — | [`gerador.Gerador.gerar`](../../servicos/dados_ficticios/gerador.py#L811) |
| [`Gerador._profissional`](../../servicos/dados_ficticios/gerador.py#L418) (418–426) | — | [`gerador.Gerador.novo_atestado`](../../servicos/dados_ficticios/gerador.py#L444) |
| [`Gerador._clinica`](../../servicos/dados_ficticios/gerador.py#L428) (428–432) | — | [`gerador.Gerador.novo_atestado`](../../servicos/dados_ficticios/gerador.py#L444) |
| [`Gerador._dias`](../../servicos/dados_ficticios/gerador.py#L434) (434–442) | — | [`gerador.Gerador._um_atestado_natural`](../../servicos/dados_ficticios/gerador.py#L485) |
| [`Gerador.novo_atestado`](../../servicos/dados_ficticios/gerador.py#L444) (444–469) | — | [`gerador.Gerador._um_atestado_natural`](../../servicos/dados_ficticios/gerador.py#L485), [`gerador.Gerador.atestados_plantados`](../../servicos/dados_ficticios/gerador.py#L508) |
| [`Gerador.atestados_naturais`](../../servicos/dados_ficticios/gerador.py#L471) (471–483) | — | [`gerador.Gerador.gerar`](../../servicos/dados_ficticios/gerador.py#L811) |
| [`Gerador._um_atestado_natural`](../../servicos/dados_ficticios/gerador.py#L485) (485–506) | — | [`gerador.Gerador.atestados_naturais`](../../servicos/dados_ficticios/gerador.py#L471) |
| [`Gerador.atestados_plantados`](../../servicos/dados_ficticios/gerador.py#L508) (508–533) | — | [`gerador.Gerador.gerar`](../../servicos/dados_ficticios/gerador.py#L811) |
| [`Gerador.ponto`](../../servicos/dados_ficticios/gerador.py#L536) (536–565) | Marcações dos últimos 6 meses (até ontem). Devolve tuplas para COPY (volume grande). | [`gerador.Gerador.gerar`](../../servicos/dados_ficticios/gerador.py#L811) |
| [`Gerador.sst`](../../servicos/dados_ficticios/gerador.py#L568) (568–621) | — | [`gerador.Gerador.gerar`](../../servicos/dados_ficticios/gerador.py#L811) |
| [`Gerador.epis`](../../servicos/dados_ficticios/gerador.py#L623) (623–660) | — | [`gerador.Gerador.gerar`](../../servicos/dados_ficticios/gerador.py#L811) |
| [`Gerador.beneficios_bem_estar`](../../servicos/dados_ficticios/gerador.py#L663) (663–709) | — | [`gerador.Gerador.gerar`](../../servicos/dados_ficticios/gerador.py#L811) |
| [`Gerador.alerta`](../../servicos/dados_ficticios/gerador.py#L712) (712–727) | — | [`gerador.Gerador.alertas`](../../servicos/dados_ficticios/gerador.py#L729) |
| [`Gerador.alertas`](../../servicos/dados_ficticios/gerador.py#L729) (729–802) | — | [`gerador.Gerador.gerar`](../../servicos/dados_ficticios/gerador.py#L811) |
| [`Gerador.historico_a0`](../../servicos/dados_ficticios/gerador.py#L805) (805–808) | — | [`gerador.Gerador.gerar`](../../servicos/dados_ficticios/gerador.py#L811) |
| [`Gerador.gerar`](../../servicos/dados_ficticios/gerador.py#L811) (811–827) | — | — |

#### [`servicos/dados_ficticios/historico_a0.py`](../../servicos/dados_ficticios/historico_a0.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`svg_atestado`](../../servicos/dados_ficticios/historico_a0.py#L32) (32–44) | Imagem fictícia de atestado (sem doença, sem CID) para o anexo dos casos do histórico. | [`historico_a0.HistoricoA0.caso`](../../servicos/dados_ficticios/historico_a0.py#L114) |
| [`HistoricoA0`](../../servicos/dados_ficticios/historico_a0.py#L47) (47–433) | Classe | [`gerador.Gerador.historico_a0`](../../servicos/dados_ficticios/gerador.py#L805) |
| [`HistoricoA0.__init__`](../../servicos/dados_ficticios/historico_a0.py#L48) (48–51) | — | — |
| [`HistoricoA0.uid`](../../servicos/dados_ficticios/historico_a0.py#L53) (53–54) | — | [`historico_a0.HistoricoA0.tarefa`](../../servicos/dados_ficticios/historico_a0.py#L57) |
| [`HistoricoA0.tarefa`](../../servicos/dados_ficticios/historico_a0.py#L57) (57–78) | — | [`historico_a0.HistoricoA0.percorrer`](../../servicos/dados_ficticios/historico_a0.py#L225) |
| [`HistoricoA0.saida`](../../servicos/dados_ficticios/historico_a0.py#L80) (80–83) | — | [`historico_a0.HistoricoA0.caixa_rh`](../../servicos/dados_ficticios/historico_a0.py#L353), [`historico_a0.HistoricoA0.entregas_avulsas`](../../servicos/dados_ficticios/historico_a0.py#L398), [`historico_a0.HistoricoA0.percorrer`](../../servicos/dados_ficticios/historico_a0.py#L225) |
| [`HistoricoA0.entregar`](../../servicos/dados_ficticios/historico_a0.py#L85) (85–102) | — | [`historico_a0.HistoricoA0.caixa_rh`](../../servicos/dados_ficticios/historico_a0.py#L353), [`historico_a0.HistoricoA0.entregas_avulsas`](../../servicos/dados_ficticios/historico_a0.py#L398), [`historico_a0.HistoricoA0.percorrer`](../../servicos/dados_ficticios/historico_a0.py#L225) |
| [`HistoricoA0.gerar`](../../servicos/dados_ficticios/historico_a0.py#L105) (105–112) | — | — |
| [`HistoricoA0.caso`](../../servicos/dados_ficticios/historico_a0.py#L114) (114–223) | — | [`historico_a0.HistoricoA0.gerar`](../../servicos/dados_ficticios/historico_a0.py#L105) |
| [`HistoricoA0.percorrer`](../../servicos/dados_ficticios/historico_a0.py#L225) (225–323) | Escreve as transições e o tráfego do caminho até o estado final. | [`historico_a0.HistoricoA0.caso`](../../servicos/dados_ficticios/historico_a0.py#L114) |
| [`HistoricoA0.percorrer.trans`](../../servicos/dados_ficticios/historico_a0.py#L232) (232–239) | — | — |
| [`HistoricoA0.percorrer.registrado`](../../servicos/dados_ficticios/historico_a0.py#L241) (241–251) | — | — |
| [`HistoricoA0.conversa`](../../servicos/dados_ficticios/historico_a0.py#L325) (325–350) | — | [`historico_a0.HistoricoA0.caso`](../../servicos/dados_ficticios/historico_a0.py#L114) |
| [`HistoricoA0.conversa.msg`](../../servicos/dados_ficticios/historico_a0.py#L329) (329–333) | — | — |
| [`HistoricoA0.caixa_rh`](../../servicos/dados_ficticios/historico_a0.py#L353) (353–396) | — | [`historico_a0.HistoricoA0.gerar`](../../servicos/dados_ficticios/historico_a0.py#L105) |
| [`HistoricoA0.entregas_avulsas`](../../servicos/dados_ficticios/historico_a0.py#L398) (398–422) | — | [`historico_a0.HistoricoA0.gerar`](../../servicos/dados_ficticios/historico_a0.py#L105) |
| [`HistoricoA0.acessos`](../../servicos/dados_ficticios/historico_a0.py#L424) (424–433) | — | [`historico_a0.HistoricoA0.gerar`](../../servicos/dados_ficticios/historico_a0.py#L105) |

#### [`servicos/dados_ficticios/semear.py`](../../servicos/dados_ficticios/semear.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`_cursor`](../../servicos/dados_ficticios/semear.py#L45) (45–46) | — | [`semear.copiar`](../../servicos/dados_ficticios/semear.py#L56) |
| [`_tipos`](../../servicos/dados_ficticios/semear.py#L49) (49–53) | — | [`semear.gravar_tabela`](../../servicos/dados_ficticios/semear.py#L65) |
| [`copiar`](../../servicos/dados_ficticios/semear.py#L56) (56–62) | — | [`semear.gerar_e_gravar`](../../servicos/dados_ficticios/semear.py#L128), [`semear.gravar_tabela`](../../servicos/dados_ficticios/semear.py#L65) |
| [`gravar_tabela`](../../servicos/dados_ficticios/semear.py#L65) (65–75) | — | [`semear.gerar_e_gravar`](../../servicos/dados_ficticios/semear.py#L128) |
| [`gravar_tabela.conv`](../../servicos/dados_ficticios/semear.py#L72) (72–73) | — | — |
| [`acertar_sequencias`](../../servicos/dados_ficticios/semear.py#L78) (78–85) | — | [`semear.gerar_e_gravar`](../../servicos/dados_ficticios/semear.py#L128) |
| [`indicadores`](../../servicos/dados_ficticios/semear.py#L88) (88–119) | apoio.indicador_setor: absenteísmo mensal por setor (mesma regra da visão vw_absenteismo_mensal). | [`semear.gerar_e_gravar`](../../servicos/dados_ficticios/semear.py#L128) |
| [`contagens`](../../servicos/dados_ficticios/semear.py#L122) (122–125) | — | [`semear.executar`](../../servicos/dados_ficticios/semear.py#L143) |
| [`gerar_e_gravar`](../../servicos/dados_ficticios/semear.py#L128) (128–140) | — | [`semear.executar`](../../servicos/dados_ficticios/semear.py#L143) |
| [`executar`](../../servicos/dados_ficticios/semear.py#L143) (143–161) | — | [`__main__.main`](../../servicos/db_init/__main__.py#L45), [`restaurar.restaurar`](../../servicos/db_init/restaurar.py#L34) |
| [`limpar`](../../servicos/dados_ficticios/semear.py#L164) (164–170) | Apaga os dados fictícios (restauração). Mantém configuracao (assuntos, agentes, integrações...). | [`restaurar.restaurar`](../../servicos/db_init/restaurar.py#L34) |

#### [`servicos/dados_ficticios/util.py`](../../servicos/dados_ficticios/util.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`pascoa`](../../servicos/dados_ficticios/util.py#L10) (10–22) | Domingo de Páscoa (algoritmo de Meeus/Jones/Butcher). | [`util.feriados`](../../servicos/dados_ficticios/util.py#L25) |
| [`feriados`](../../servicos/dados_ficticios/util.py#L25) (25–41) | — | [`util.Calendario.__init__`](../../servicos/dados_ficticios/util.py#L45) |
| [`Calendario`](../../servicos/dados_ficticios/util.py#L44) (44–67) | Classe | [`gerador.Gerador.__init__`](../../servicos/dados_ficticios/gerador.py#L81) |
| [`Calendario.__init__`](../../servicos/dados_ficticios/util.py#L45) (45–47) | — | — |
| [`Calendario.util`](../../servicos/dados_ficticios/util.py#L49) (49–50) | — | [`util.Calendario.anterior_util`](../../servicos/dados_ficticios/util.py#L64), [`util.Calendario.proximo_util`](../../servicos/dados_ficticios/util.py#L59), [`util.Calendario.somar_uteis`](../../servicos/dados_ficticios/util.py#L52) |
| [`Calendario.somar_uteis`](../../servicos/dados_ficticios/util.py#L52) (52–57) | — | — |
| [`Calendario.proximo_util`](../../servicos/dados_ficticios/util.py#L59) (59–62) | — | — |
| [`Calendario.anterior_util`](../../servicos/dados_ficticios/util.py#L64) (64–67) | — | — |
| [`cpf_ficticio`](../../servicos/dados_ficticios/util.py#L70) (70–79) | CPF com dígitos verificadores válidos (formato), gerado ao acaso — fictício. | [`gerador.Gerador.pessoas`](../../servicos/dados_ficticios/gerador.py#L174) |
| [`cpf_valido`](../../servicos/dados_ficticios/util.py#L82) (82–90) | — | — |
| [`sem_acento`](../../servicos/dados_ficticios/util.py#L93) (93–94) | — | [`gerador.Gerador.gerar`](../../servicos/dados_ficticios/gerador.py#L811), [`util.slug`](../../servicos/dados_ficticios/util.py#L97) |
| [`slug`](../../servicos/dados_ficticios/util.py#L97) (97–98) | — | [`gerador.Gerador.pessoas`](../../servicos/dados_ficticios/gerador.py#L174), [`gerador.Gerador.usuarios`](../../servicos/dados_ficticios/gerador.py#L273) |
| [`somar_anos`](../../servicos/dados_ficticios/util.py#L101) (101–105) | — | [`gerador.Gerador.ferias`](../../servicos/dados_ficticios/gerador.py#L304), [`gerador.Gerador.pessoas`](../../servicos/dados_ficticios/gerador.py#L174) |
| [`somar_meses`](../../servicos/dados_ficticios/util.py#L108) (108–113) | — | [`gerador.Gerador.alertas`](../../servicos/dados_ficticios/gerador.py#L729), [`gerador.Gerador.atestados_naturais`](../../servicos/dados_ficticios/gerador.py#L471), [`gerador.Gerador.ferias`](../../servicos/dados_ficticios/gerador.py#L304), [`gerador.Gerador.ponto`](../../servicos/dados_ficticios/gerador.py#L536), [`gerador.Gerador.sst`](../../servicos/dados_ficticios/gerador.py#L568), [`semear.indicadores`](../../servicos/dados_ficticios/semear.py#L88) |
| [`br`](../../servicos/dados_ficticios/util.py#L116) (116–117) | — | [`gerador.Gerador.alertas`](../../servicos/dados_ficticios/gerador.py#L729), [`historico_a0.HistoricoA0.caso`](../../servicos/dados_ficticios/historico_a0.py#L114), [`historico_a0.HistoricoA0.percorrer.registrado`](../../servicos/dados_ficticios/historico_a0.py#L241) |

#### [`servicos/db_init/__main__.py`](../../servicos/db_init/__main__.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`esperar_banco`](../../servicos/db_init/__main__.py#L22) (22–31) | — | [`__main__.main`](../../servicos/db_init/__main__.py#L45) |
| [`definir_data_referencia`](../../servicos/db_init/__main__.py#L34) (34–42) | Grava SINERGIA_DATA_REFERENCIA no banco (sinergia.hoje) para as visões usarem o mesmo 'hoje'. | [`__main__.main`](../../servicos/db_init/__main__.py#L45) |
| [`main`](../../servicos/db_init/__main__.py#L45) (45–57) | — | — |

#### [`servicos/db_init/migrar.py`](../../servicos/db_init/migrar.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`MigracaoAlterada`](../../servicos/db_init/migrar.py#L21) (21–22) | Classe | [`migrar.aplicar`](../../servicos/db_init/migrar.py#L40) |
| [`_hash`](../../servicos/db_init/migrar.py#L25) (25–26) | — | [`migrar.aplicar`](../../servicos/db_init/migrar.py#L40) |
| [`_executar_arquivo`](../../servicos/db_init/migrar.py#L29) (29–30) | — | [`migrar.aplicar`](../../servicos/db_init/migrar.py#L40) |
| [`executar_sql`](../../servicos/db_init/migrar.py#L33) (33–37) | Executa um script com vários comandos pelo cursor do psycopg, sem parâmetros | [`migrar._executar_arquivo`](../../servicos/db_init/migrar.py#L29) |
| [`aplicar`](../../servicos/db_init/migrar.py#L40) (40–60) | — | [`__main__.main`](../../servicos/db_init/__main__.py#L45) |

#### [`servicos/db_init/papeis.py`](../../servicos/db_init/papeis.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`criar_papeis`](../../servicos/db_init/papeis.py#L22) (22–36) | — | [`__main__.main`](../../servicos/db_init/__main__.py#L45) |

#### [`servicos/db_init/restaurar.py`](../../servicos/db_init/restaurar.py)

| Símbolo e linhas | Rota ou propósito declarado | Chamado diretamente por |
|---|---|---|
| [`fazer_backup`](../../servicos/db_init/restaurar.py#L23) (23–31) | — | [`restaurar.restaurar`](../../servicos/db_init/restaurar.py#L34) |
| [`restaurar`](../../servicos/db_init/restaurar.py#L34) (34–47) | — | [`admin.restaurar`](../../servicos/a0/web/admin.py#L393) |

