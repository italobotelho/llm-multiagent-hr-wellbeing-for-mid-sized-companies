# Protocolo dos agentes — sinergia/1

Contrato efetivamente usado pelo A0 na revisão `1e7a9b6`. Os modelos Pydantic são compartilhados entre o A0 e os simuladores. Os [schemas JSON](../contratos/) descrevem a estrutura exportada. A validação Python acrescenta regras de negócio sobre ação, identidade, evento e erro.

## Mensagens, campos e correlação

| Campo | TAREFA | RESULTADO |
|---|---|---|
| `protocolo` | Literal `sinergia/1`, com default | Mesmo literal e default |
| `tipo` | Literal `TAREFA`, com default | Literal `RESULTADO`, com default |
| `id_mensagem` | UUID da TAREFA | UUID próprio do RESULTADO |
| `acao` | Obrigatória, do catálogo | Obrigatória, do catálogo. Repita a ação da TAREFA. |
| `origem`, `destino` | Obrigatórios. A0 → dono da ação | Obrigatórios. Dono da ação → A0 |
| `correlacao` | Objeto com `id_caso`, `thread_id` e `id_tarefa` opcionais | Copie da TAREFA. O A0 usa a tarefa registrada para correlacionar a aplicação. |
| `contexto` | Obrigatório. Inclui `perfil` e `data_hora` obrigatórios, `id_colaborador` opcional e `canal` com default `portal` | — |
| `registro_inicial` | Opcional, dados de abertura ou apresentação | — |
| `payload` | Objeto livre, vazio por default | Objeto livre, vazio por default |
| `em_resposta_a` | — | Obrigatório. UUID da TAREFA. |
| `status` | — | Obrigatório. `OK`, `PRECISA_HUMANO` ou `ERRO`. |
| `estado_proposto` | — | Opcional. Um estado conhecido. A0 decide se a transição é permitida. |
| `saidas`, `eventos` | — | Coleções opcionais, vazias por default. |
| `decisao` | — | Opcional. Motivo, modelo, confiança e indicação de uso de LLM. |
| `erro` | — | Exigido por Pydantic quando `status=ERRO`. Requer `codigo` e `mensagem`; `reprocessavel` tem default falso. |

Envie os UUIDs explicitamente. O modelo aceita omissão e gera UUID novo por default, o que impediria a deduplicação de um reenvio de JSON incompleto. `resultado_para` copia ação e correlação, preenche origem e destino e usa o UUID da TAREFA em `em_resposta_a`. Gere o resultado uma vez e reutilize a versão persistida.

Os modelos de envelope recusam campos extras. `payload`, `registro_inicial` e `Evento.dados` admitem chaves de domínio. O JSON Schema sozinho não executa `model_validator`. Por exemplo, é a validação Python que verifica o agente correspondente à ação e exige `erro` quando o resultado tem status `ERRO`. Um agente real deve validar também o payload de cada ação, data/hora ISO 8601 com fuso e requisitos de domínio antes de persistir.

Fontes: `pacotes/sinergia_contratos/envelope.py` (`_Base` a `Erro`, linhas 22–77, `_Envelope`, `Tarefa`, `Resultado`, 80–129, `nova_tarefa` e `resultado_para`, 132–142), `pacotes/sinergia_contratos/exportar.py` (`main`, 12–18).

## Rotas, autenticação e respostas HTTP

| Serviço | Rota | Entrada e resposta |
|---|---|---|
| Agente | `GET /saude` | Saúde local. O simulador informa identidade, versão, modo e pendências. |
| Agente | `GET /cartao` | Identidade, versão, `sinergia/1`, transporte `REST` e ações anunciadas. |
| Agente | `POST /tarefas` | Bearer e TAREFA. HTTP 200 com RESULTADO ou 202 com aceite e UUID da TAREFA. |
| A0 | `POST /agentes/registrar` | `codigo_registro`, `cartao` e `endereco{esquema,host,porta}`. Devolve identidade, situação e token. Requer aprovação subsequente. |
| A0 | `POST /agentes/{agente}/sinal` | Bearer, versão, modo e pendências. Devolve a situação. |
| A0 | `POST /agentes/resultados` | Bearer de agente aprovado e envelope RESULTADO. Registra o resultado e aplica ou retoma. |
| A0 | `GET /arquivos/{id_arquivo}?token=…` | Link temporário assinado. O parâmetro assinado é uma credencial distinta do Bearer. |

O A0 valida o Bearer de callback e compara a origem do RESULTADO e o destino da TAREFA com a identidade autenticada. Busca a tarefa por `em_resposta_a`. Se já estiver `RESPONDIDA`, devolve `{ok: true, repetido: true}` para o mesmo UUID de RESULTADO, ou 409 para outro. Também pode retornar 401 (token inválido), 403 (agente sem aprovação ou identidade incompatível), 404 (tarefa desconhecida) ou 422 (JSON ou envelope inválido). No caminho síncrono, o A0 valida o modelo e verifica a correlação do UUID. Em ambos os caminhos, mantenha ação, origem, destino e correlação coerentes.

No cliente A0, timeout síncrono e prazo assíncrono vêm do cadastro do agente. Os defaults do banco são 60 s e 120 min, respectivamente. Falhas de transporte podem gerar até duas repetições adicionais pelo padrão, com o mesmo UUID. HTTP 200 com envelope `status=ERRO` é uma resposta de negócio. HTTP de erro no transporte ou corpo inválido produz falha de despacho. Um HTTP 202 deve significar que a tarefa foi aceita de forma durável. Só envie o callback após o A0 registrar o aceite para evitar corrida com a atualização local de status. Em produção, use uma fila persistente e trate possíveis entregas fora de ordem.

O simulador aceita o cabeçalho `X-Sinergia-Teste: 1` sem Bearer antes da aprovação. O [exemplo mínimo](../../scripts/exemplos/agente_minimo/README.md) exige token em todo despacho. O painel de tarefa de teste deixa tráfego e usa `thread_id` iniciado por `teste:`, excluído da aplicação a casos no A0. Um agente real que grava dados deve implementar separação explícita para esse fluxo ou restringir o ensaio a instância isolada.

Fontes: `servicos/a0/api/agentes.py` (`registrar`, `sinal`, `receber_resultado` e `baixar_arquivo`, linhas 25–74), `servicos/a0/agentes/resultados.py` (`receber`, 26–57), `servicos/a0/agentes/cliente.py` (`despachar`, 59–122), `servicos/a0/casos/processador.py` (`aplicar`, 113–121), `agentes_sim/agente_sim/servidor.py` (`_autorizado`, 133–139, e `receber_tarefa`, 162–202).

## Catálogo e amostras

Os 15 JSON de TAREFA estão em [testes/tarefas_exemplo](../../testes/tarefas_exemplo/). Os payloads abaixo são chaves úteis para localizar o contrato de domínio. Quando o catálogo contém um valor ilustrativo, use uma tarefa real de teste para verificar formato e opcionalidade.

| Agente | Ação | Entradas ou objetivo |
|---|---|---|
| A1 | `a1.conversar` | Texto e histórico resumido. |
| A1 | `a1.processar_documento` | Anexo por URL temporária, MIME e SHA-256. |
| A1 | `a1.confirmar` | Dados confirmados e campos corrigidos. |
| A1 | `a1.registrar_formulario` | Formulário e anexo opcional. |
| A1 | `a1.aplicar_decisao_rh` | Identificador de atestado, decisão, motivo e pedido de inclusão em referência. |
| A1 | `a1.registrar_baixa_fisica` | Atestado, recebedor e data/hora. |
| A2 | `a2.responder` | Pergunta, intenção F1–F5, subtipo quando aplicável, perfil e contexto. |
| A2 | `a2.gerar_lembretes` | Janela de tempo. |
| A2 | `a2.recomendar_beneficios` | Competência. |
| A3 | `a3.abrir_acompanhamento` | Caso, atestado, período, origem e situação de validação. |
| A3 | `a3.avisar_evento` | Tipo de aviso, referências e motivo. |
| A3 | `a3.verificar_caso` | Caso, colaborador e período para conferência. |
| A3 | `a3.rotina_diaria` | Data de referência. |
| A3 | `a3.consultar_dados` | Pergunta e perfil RH. |
| A3 | `a3.consultar_alertas` | Perfil RH e filtros. |

Fonte: `pacotes/sinergia_contratos/catalogo.py` (`ACOES`, linhas 9–39, e `acoes_do_agente`, a partir de 48), [catálogo exportado](../contratos/catalogo.json).

### Saídas e eventos

Cada saída tem destinatário `para`, título e texto. Pode indicar tipo, nível de detalhe, fontes, canais sugeridos, horário e sensibilidade. O A0 decide como publicar. Para funcionário, associe o `id_colaborador` correto. Para RH/TST e outros perfis, confirme o tratamento de destinatários no A0. Uma saída sensível não segue por e-mail.

Os eventos admitidos são `atestado.registrado`, `atestado.em_validacao_rh`, `atestado.decisao_rh`, `atestado.invalido`, `atestado.baixa_registrada`, `solicitacao_epi.aberta`, `prazo_legal`, `alerta.sem_resposta` e `mensagem_rh.nova`. Só emita um evento após confirmar o efeito correspondente no serviço de origem. Um registro válido pode disparar duas chamadas do A0 ao A3. O [manual do A0](MANUAL_ORQUESTRADOR_A0.md#5-casos-estados-e-eventos) detalha a tabela de reações.

Fontes: `pacotes/sinergia_contratos/envelope.py` (`Para`, `Saida` e `Evento`, linhas 39–64), `servicos/a0/casos/eventos.py` (`EVENTOS`, 72–91), `servicos/a0/entrega/servico.py` (`destinatarios`, 28–38, e `enfileirar`, 72–109).
