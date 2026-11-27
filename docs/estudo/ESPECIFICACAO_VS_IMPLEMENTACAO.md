# Especificação v4.0 e implementação

A comparação é preliminar. O `CLAUDE.md:4` registra que o texto completo da v4.0 foi entregue no prompt original. A busca da Fase 0 na árvore e no histórico Git disponível encontrou referências à especificação, sem localizar o texto integral. As afirmações sobre a intenção original abaixo vêm do [registro de decisões](../DECISOES.md). As afirmações sobre o comportamento atual vêm do código da revisão `1e7a9b6`.

## Diferenças ou adaptações registradas

| Decisão registrada | Implementação observada | Consequência para estudo e modificação |
|---|---|---|
| **D-0.1** — A especificação previa um workspace `uv`. | Um `pyproject.toml` central empacota seis pacotes, com extras `app` e `agente`, e um `uv.lock` (`pyproject.toml:11–56`). | Dependências são declaradas na raiz. Alterar um extra pode exigir rebuild da imagem correspondente. |
| **D-1.1** — Privilégios são mantidos à parte da versão de esquema. | `db/permissoes.sql` é reaplicado no fluxo de inicialização em `servicos/db_init/__main__.py` (`main`, a partir da linha 45). | A concessão efetiva depende tanto do objeto criado pela migração quanto da reaplicação de permissões. |
| **D-1.3** — Status online calculado em visão. | `configuracao.vw_agente` calcula `online` a partir do último sinal e de uma janela de 150 segundos (`db/migracoes/0005_configuracao.sql:53–57`). | Trate aprovação, último sinal e saúde HTTP como observações diferentes. |
| **D-2.3** — Restauração preserva configuração. | `servicos/db_init/restaurar.py` (`restaurar`, a partir da linha 34) define o escopo da reposição de dados de demonstração. | Estude o backup, a invalidação de sessões e os efeitos no histórico antes de usar o procedimento. |
| **D-3.1** — Modelos simulados podem acompanhar a decisão do RH ou a intenção. | As variantes são escolhidas pelo simulador em `agentes_sim/agente_sim/modelos.py`. Os JSON por agente funcionam como modelos de resultado. | Um agente real precisa implementar a lógica de domínio e respeitar os mesmos envelopes. |
| **D-4.1** — A interface foi entregue sem Alpine.js. | Comportamentos próprios estão em `servicos/a0/static/js/sinergia.js`, com HTMX, Jinja2 e Tailwind no frontend. | Alterações de interface devem considerar a CSP e seletores usados pelo JavaScript local. |
| **D-4.2** — O núcleo adotou despacho síncrono e trabalho em segundo plano. | O cliente REST usa `despachar` em `servicos/a0/agentes/cliente.py:59`. O processador agenda reações em `servicos/a0/casos/processador.py` (`aplicar`, 155–162). | Estude separadamente o tempo de resposta da rota, o aceite HTTP 202 e o callback. |
| **D-4.4 e D-5.3** — Resultado tardio ou recebido depois que a conversa avançou tem tratamento explícito. | `servicos/a0/agentes/resultados.py` (`receber`, a partir de 26), `servicos/a0/casos/processador.py` (`resultado_assincrono`, a partir de 229) e `servicos/a0/grafo/conversa.py` (`aplicar_fora_do_grafo`, a partir de 422). | Inclua atraso, repetição e substituição da espera nos cenários de compatibilidade de agentes reais. |
| **D-8.3** — Observabilidade do LLM usa memória e log, com rastros de decisão no banco. | `servicos/a0/llm.py` limita `CHAMADAS` a 50 registros e registra metadados em `_registrar` (linhas 29 e 79–83). | A janela em memória reinicia com o processo. O monitor precisa explicitar a fonte e a retenção de cada dado. |
| **D-9.1** — Playwright era opcional e ficou fora da suíte. | `Makefile` (`teste-tela`) informa isso. `testes/e2e/test_roteiros.py` usa a interface HTTP para os roteiros 1 a 9 e uma verificação adicional do formulário. | Os testes HTTP e os roteiros manuais exercitam superfícies diferentes do sistema. |

A documentação antiga do banco também reúne [colunas acrescentadas à especificação](../BANCO.md#colunas-acrescentadas-à-especificação). A conferência integral de colunas, tipos e restrições fica para o dicionário do banco com as migrações e o catálogo real.

## Extensões identificadas na documentação de construção

O registro de decisões deixa OCR, RAG e processamento de domínio para os agentes reais. Também registra Judge, canais externos, A2A, multiempresa, autenticação externa e HTTPS obrigatório como extensões. O protocolo em operação é REST `sinergia/1`. O banco limita o cadastro às identidades A1, A2 e A3 e oferece configuração de HTTP ou HTTPS por agente.

Fontes: [pontos de extensão](../DECISOES.md#pontos-de-extensão-fora-desta-construção), `db/migracoes/0005_configuracao.sql:26–52` e `pacotes/sinergia_contratos/envelope.py` (`Tarefa`, linha 96, e `Resultado`, linha 111).

Com acesso à v4.0, a comparação pode ser ampliada requisito a requisito, registrando a seção original, a evidência no código, a cobertura de teste e o impacto de cada diferença.
