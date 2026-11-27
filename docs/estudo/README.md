# Estudo do SinergIA 2

Guia para entender e modificar o sistema existente, com o código da revisão `1e7a9b6` como referência. As linhas dos arquivos correspondem a essa revisão. As observações operacionais retratam o ambiente inspecionado na Fase 0.

## Documentos disponíveis

| Documento | Quando consultar |
|---|---|
| [Arquitetura geral](ARQUITETURA_GERAL.md) | Para localizar processos, componentes, conexões, volumes e fluxos síncronos e assíncronos. |
| [Dicionário de arquivos](DICIONARIO_ARQUIVOS.md) | Para localizar o arquivo responsável, encontrar símbolos, entradas, rotas, consumidores e formas de testar. |
| [Especificação e implementação](ESPECIFICACAO_VS_IMPLEMENTACAO.md) | Para entender as mudanças registradas e identificar onde o texto original v4.0 é necessário. |
| [Dicionário do banco](DICIONARIO_BANCO.md) | Para consultar o esquema real, privilégios, referências no código e consultas de estudo. |
| [Manual de conexões](MANUAL_CONEXOES.md) | Para conectar pelo Ubuntu, pela rede Docker ou por uma topologia remota planejada. |
| [Manual do orquestrador A0](MANUAL_ORQUESTRADOR_A0.md) | Para entender roteamento, o LangGraph, a comunicação, as transações e as entregas. |
| [Mapa de funções](MAPA_FUNCOES.md) | Para seguir pontos de entrada e localizar símbolos e seus chamadores. |
| [Comunicação entre A0 e A2-sinergia](COMUNICACAO_A0_A2_SINERGIA.md) | Para entender URLs e portas Docker, cadastro, despacho, alternativas de protocolo e instalação em hosts distintos. |
| [Protocolo dos agentes](PROTOCOLO_AGENTES.md) | Para conferir envelopes, campos, ações, autenticação e respostas HTTP. |
| [Guia dos agentes reais](GUIA_AGENTES_REAIS.md) | Para desenvolver cada agente e planejar a troca de um simulado em etapas. |
| [A2 mínimo executável](../../scripts/exemplos/agente_minimo/README.md) | Para praticar registro, deduplicação, HTTP 200 e callback após HTTP 202. |
| [Guia de monitoramento](GUIA_MONITORAMENTO.md) | Para observar tráfego, casos, entregas e agentes pelo terminal. |
| [Roteiros rastreados](ROTEIROS_RASTREADOS.md) | Para seguir os 14 cenários pela interface, pelos agentes e pelo banco. |
| [Sondas e testes de protocolo](../../scripts/README.md) | Para verificar conectividade, permissões, roteamento e envelopes. |
| [Guia de desenvolvimento](GUIA_DESENVOLVIMENTO.md) | Para editar, testar, depurar, reconstruir serviços e voltar a uma revisão. |
| [Segurança e backup](SEGURANCA_BACKUP.md) | Para preparar cópias e ensaiar recuperação em destino separado. |

## Três percursos práticos

1. **Da ausência ao acompanhamento.** Leia o [roteiro 1 rastreado](ROTEIROS_RASTREADOS.md#1-formulário-sem-divergência), depois siga `registrar_ausencia` em [servicos/a0/web/funcionario.py:154](../../servicos/a0/web/funcionario.py#L154) e `aplicar` em [servicos/a0/casos/processador.py:113](../../servicos/a0/casos/processador.py#L113). Confira o evento `atestado.registrado` na tabela `EVENTOS` em [servicos/a0/casos/eventos.py:72](../../servicos/a0/casos/eventos.py#L72). Esse caminho permite estudar estados e despachos mesmo antes de entrar no LangGraph.
2. **Da conversa à retomada.** Comece por `chat_mensagem` em [servicos/a0/web/funcionario.py:100](../../servicos/a0/web/funcionario.py#L100), leia o [grafo do A0](MANUAL_ORQUESTRADOR_A0.md#3-langgraph) e siga `construir` e `retomar_se_esperando` em [servicos/a0/grafo/conversa.py:337](../../servicos/a0/grafo/conversa.py#L337). O par `thread_id` e identificador da tarefa ajuda a entender qual execução pode ser retomada.
3. **Do simulado ao agente mínimo.** Consulte o [protocolo dos agentes](PROTOCOLO_AGENTES.md), escolha uma [TAREFA de exemplo](../../testes/tarefas_exemplo/) e siga `receber_tarefa` em [agentes_sim/agente_sim/servidor.py:163](../../agentes_sim/agente_sim/servidor.py#L163). Explore primeiro a validação local do envelope. A aprovação, a troca de agente e o envio de uma tarefa devem ser praticados em um ambiente de testes separado.

## Referências operacionais

- [Como rodar](../COMO_RODAR.md), [agentes simulados](../AGENTES_SIMULADOS.md) e [roteiro manual](../ROTEIRO_DE_TESTE.md).
- [A0](../A0.md), [banco](../BANCO.md), [frontend](../FRONTEND.md) e [decisões de construção](../DECISOES.md).
