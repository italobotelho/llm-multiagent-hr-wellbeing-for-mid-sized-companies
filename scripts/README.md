# Ferramentas de estudo

Execute os comandos a partir da raiz com o Python do projeto. Use o [manual de conexões](../docs/estudo/MANUAL_CONEXOES.md) para escolher host, papel e porta. Credenciais vêm de configuração privada. Os comandos imprimem metadados e diagnósticos sem corpos HTTP completos.

## Monitoramento

`scripts/monitoramento/monitor.py` faz consultas somente leitura e pode exibir resultados em JSON, JSON por linha ou CSV. Os alvos `make monitor-trafego`, `make monitor-casos` e `make monitor-agentes` repassam `ARGS`. Veja fontes, filtros e exemplos no [guia de monitoramento](../docs/estudo/GUIA_MONITORAMENTO.md).

## Sondas de leitura e validação local

`scripts/testes/sondas.py` fornece comandos independentes. Para os comandos PostgreSQL, configure a conexão libpq antes de rodar:

```bash
uv run --locked --extra app python scripts/testes/sondas.py banco
uv run --locked --extra app python scripts/testes/sondas.py permissoes relatorio.vw_casos_estado
uv run --locked --extra app python scripts/testes/sondas.py http http://127.0.0.1:8000
uv run --locked --extra app python scripts/testes/sondas.py http http://127.0.0.1:8101 --agente A1
uv run --locked --extra app python scripts/testes/sondas.py porta 127.0.0.1 5432
uv run --locked --extra app python scripts/testes/sondas.py validar tarefa testes/tarefas_exemplo/a2.responder.json
uv run --locked --extra app python scripts/testes/sondas.py roteamento 'Posso dividir minhas férias?'
docker compose ps
```

`permissoes` consulta privilégios efetivos de tabela ou visão para o papel conectado, sem enviar INSERT, UPDATE ou DELETE. Privilégios por coluna e efeitos de triggers exigem a conferência do [catálogo](../docs/estudo/DICIONARIO_BANCO.md). `roteamento` carrega os assuntos por SELECT e usa o classificador do A0 com fallback local, sem criar conversa nem chamar Groq. `--anexo` simula a presença de um arquivo. A ferramenta não envia bytes. `--botao ID` verifica a classificação do assunto na biblioteca. Use a sonda HTTP da perspectiva da máquina ou da rede Docker que precisa alcançar o destino. Uma porta TCP aberta por si só não confirma a identidade do serviço.

Exemplo de resposta da sonda de cartão:

```json
{"rota":"/cartao","http":200,"agente":"A1","protocolo":"sinergia/1"}
```

## Testes que escrevem dados

**Use uma instância isolada.** `scripts/testes/protocolo_escrita.py` envia POST real com um arquivo JSON validado pelo contrato. Informe explicitamente a URL de teste e confirme `--ambiente-isolado`. A ferramenta depende dessa declaração e não inspeciona se a URL está isolada. Forneça o token por prompt sem eco ou pela variável `SINERGIA_TOKEN` em ambiente privado.

```bash
uv run --locked --extra app python scripts/testes/protocolo_escrita.py tarefa \
  http://127.0.0.1:18102 testes/tarefas_exemplo/a2.responder.json --esperar 200 --ambiente-isolado
uv run --locked --extra app python scripts/testes/protocolo_escrita.py tarefa \
  http://127.0.0.1:18102 /caminho/tarefa-assincrona.json --esperar 202 --ambiente-isolado
uv run --locked --extra app python scripts/testes/protocolo_escrita.py callback \
  http://127.0.0.1:18000 /caminho/resultado.json --ambiente-isolado
```

As portas ilustram um ambiente descartável. Um envio direto gravado só no agente não cria automaticamente a linha de TAREFA no A0. Para testar o callback, crie uma tarefa que **partiu desse A0** pelo painel de teste isolado, espere `AGUARDANDO` e use JSON de RESULTADO correspondente, com `em_resposta_a` igual ao UUID recebido e token desse agente. Reenvie o mesmo JSON para observar `"repetido": true`. Para ensaios distintos, gere um UUID de TAREFA próprio. Um exemplo de teste de painel deixa tráfego, mesmo quando o A0 pula a aplicação ao caso. A validação de `--esperar` é feita depois do POST.

Para testar o ciclo com o agente mínimo e armazenamento separado, siga o [exemplo A2](exemplos/agente_minimo/README.md). O [protocolo](../docs/estudo/PROTOCOLO_AGENTES.md) explica os UUIDs e campos de resposta.
