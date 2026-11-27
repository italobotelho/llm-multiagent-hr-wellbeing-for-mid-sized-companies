# A2 mínimo para estudo

Este exemplo implementa somente `a2.responder`, com uma resposta fictícia, usando o contrato do repositório. Demonstra autenticação, resposta 200, aceite 202, reenvio idempotente e callback manual. O armazenamento é um SQLite local. O exemplo não consulta o PostgreSQL, não responde perguntas de domínio e não mantém um worker automático de callbacks.

## Preparar e iniciar

Use o Python 3.12 do projeto e um A0 de testes separado. Os comandos abaixo partem da raiz. Confira o endereço do A0 de teste e o endereço anunciado ao A0. Se o A0 de teste estiver em um contêiner, `127.0.0.1` como host de anúncio só serve se o agente estiver no mesmo namespace de rede. Use um nome ou IP alcançável a partir do contêiner.

```bash
export A0_URL=http://127.0.0.1:18000
export AGENTE_HOST=127.0.0.1
export AGENTE_PORTA=8112
export AGENTE_BANCO=dados/agente-minimo.sqlite3
export AGENTE_MODO=sincrono

uv run --extra agente uvicorn   --app-dir scripts/exemplos/agente_minimo agente:criar_app   --factory --host 0.0.0.0 --port "$AGENTE_PORTA"
```

Use os mesmos valores de ambiente nos terminais que executam os comandos abaixo. `.env.example` é uma lista de configuração sugerida. O exemplo lê variáveis do processo.

## Registrar e aprovar

No A0 isolado, gere um código restrito ao A2. Em Bash, leia o código sem eco e forneça-o só ao comando de registro:

```bash
read -rs AGENTE_CODIGO_REGISTRO
AGENTE_CODIGO_REGISTRO="$AGENTE_CODIGO_REGISTRO"   uv run --extra agente python scripts/exemplos/agente_minimo/agente.py registrar
unset AGENTE_CODIGO_REGISTRO
```

Aprove o A2 no painel. Em outro terminal, envie sinais periódicos. O comando termina se falhar a comunicação ou autenticação. Em um serviço real, use supervisão e política de reconexão.

```bash
uv run --extra agente python scripts/exemplos/agente_minimo/agente.py sinal --intervalo 60
curl -fsS http://127.0.0.1:8112/saude
curl -fsS http://127.0.0.1:8112/cartao
```

No painel isolado, envie a tarefa de teste `a2.responder` após a aprovação. O tráfego registra 200 e um RESULTADO. Um reenvio da mesma TAREFA recebe o mesmo UUID de RESULTADO. O mesmo UUID de TAREFA com conteúdo diferente recebe 409.

## Ensaiar HTTP 202 e retorno

Em um exercício separado, reinicie o processo deste exemplo com `AGENTE_MODO=assincrono`, mantendo o arquivo de SQLite. Use o mesmo modo no processo de sinais. Envie uma **nova** tarefa de teste. Depois que o A0 mostrar `AGUARDANDO`, copie o UUID da TAREFA no painel de tráfego e envie o resultado persistido:

```bash
read -r ID_TAREFA
uv run --extra agente python scripts/exemplos/agente_minimo/agente.py callback "$ID_TAREFA"
```

O callback reutiliza o mesmo RESULTADO em reenvios, inclusive se a primeira confirmação se perder. Um erro no envio mantém o recibo disponível. O exemplo grava no SQLite um token e os resultados fictícios. Use um diretório privado, mantenha o arquivo fora do Git e não reutilize esse armazenamento com dados pessoais. O modo de uma tarefa já registrada permanece o mesmo após reinício.

## Onde mudar para evoluir

- [`agente.py:109`](agente.py#L109), `responder` é o ponto de extensão para o handler da ação.
- [`agente.py:78`](agente.py#L78), `Armazem.receber` demonstra a atomicidade do recibo para o exemplo. Um agente que grava no PostgreSQL precisa que a idempotência cubra também a escrita de domínio, conforme o [guia de agentes reais](../../../docs/estudo/GUIA_AGENTES_REAIS.md#persistência-e-idempotência).
- [`agente.py:165`](agente.py#L165), `registrar`, `sinal` e `enviar_callback` mostram as rotas do A0.
