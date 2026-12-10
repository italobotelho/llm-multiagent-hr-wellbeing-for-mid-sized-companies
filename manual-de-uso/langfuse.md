# Manual de uso do Langfuse no Sinergia

## Acesso e investigação de traces

Acesse `http://127.0.0.1:3000`, entre com sua conta e selecione o projeto Sinergia existente. Abra **Tracing**, selecione o período e o ambiente e abra uma trace. Na linha do tempo, expanda a entrada do A0 e o despacho para encontrar as observações filhas. Compare a duração da raiz com a dos filhos pela linha do tempo. Operações aninhadas podem compartilhar o mesmo intervalo.

Use **Observations** para filtrar por tipo e nome da operação. A instrumentação candidata acrescenta os metadados `sistema`, `agente` e `implantacao`. O A3 aparece como simulado. Para registros anteriores, procure os prefixos A0–A3 nos nomes. O identificador da sessão representa uma conversa pseudonimizada. A atualização da pseudonimização muda o identificador das conversas nas traces novas.

Para investigar um erro, filtre pelo nível `ERROR`, abra a observação e compare-a com o estado final da raiz. A classificação pode indicar uma classe Python ou código HTTP. Os dados do colaborador e o texto livre da exceção ficam fora da telemetria.

## Teste rápido

1. Abra o [portal Sinergia](http://127.0.0.1:8000) e entre com uma conta de demonstração.
2. No chat de colaborador, envie uma pergunta genérica sobre um assunto da base, como “Como funciona a pausa de alongamento?”. Use somente informações fictícias.
3. Abra o [Langfuse](http://127.0.0.1:3000), selecione o projeto Sinergia e, em **Tracing**, escolha a última hora. Abra a trace mais recente do seu teste.
4. Expanda **A0 · conversa** e o despacho se a solicitação acionar um agente. Em um fluxo encaminhado ao A2 que execute a busca, procure **A2 · RAG busca híbrida** e **A2 · montar contexto RAG**. Pode haver um breve atraso entre o envio e a exibição da trace.
5. Se houver uma chamada real à Groq, abra a observação de tipo `GENERATION` para conferir modelo e tokens. Um fluxo local ou simulado pode ter trace completa sem geração nem custo.

## Dashboards do Sinergia

Na tela **Dashboards** do projeto Sinergia, abra um dos cinco dashboards publicados:

| Dashboard | O que consultar |
|---|---|
| **SINERGIA: VISÃO GERAL** | Observações raiz, gerações, tokens, custo estimado e erros de observação |
| **SINERGIA: MONITORAMENTO POR AGENTE** | Compare execução principal, duração e erros de A0–A3. Gerações, tokens e custos usam o identificador de agente da instrumentação nova |
| **SINERGIA: TOKENS E CUSTOS** | Séries por período, consumo por modelo e por operação, custo médio por geração |
| **SINERGIA: DESEMPENHO E ERROS** | P50, P95, P99, durações por operação e falhas por modelo e operação |
| **SINERGIA: RAG DO A2** | Busca, montagem de contexto, buscas vazias e erros |

Os arquivos nativos ficam na [pasta de dashboards](../observabilidade/langfuse/dashboards/). Para reaplicar a publicação local em uma operação aprovada, execute `.venv/bin/python observabilidade/langfuse/publicar_dashboards.py` na raiz. O comando confere e reutiliza os painéis correspondentes. Use o seletor de tempo e ambiente. Se o painel exigir filtros mais específicos, abra **Observations** e selecione nome, tipo, nível ou modelo.

Para calcular a taxa técnica de um agente, divida os erros de sua operação principal pelo número de execuções da mesma operação, no mesmo período. O total de erros de observações inclui tentativas recuperadas e pode ser maior que o total de atendimentos que terminam em falha.

## Tokens, USD e latência

Em **Observations**, filtre por `GENERATION`. Veja o modelo, tokens de entrada e saída e duração. Em **Dashboards**, agregue as gerações por período e modelo. Conte cada geração uma vez. Spans de orquestração, de RAG e de OCR medem etapas, sem representar chamadas adicionais ao modelo. Um agente sem uso de LLM não terá registros de geração desse tipo. Uma geração sem dados de uso informa ausência de dados.

Em **Project Settings → Models**, confirme o identificador exato e a tarifa do provedor antes de adicionar ou atualizar uma definição. O Langfuse usa o preço por token para calcular o custo de uma geração ingerida a partir dos dados de uso. Divida a tarifa por milhão por 1.000.000 para cadastrar uma tarifa unitária. O custo calculado é uma estimativa comercial em USD. A cobrança efetiva depende do plano do provedor e do uso de cache.

## RAG do A2

Em **Observations**, filtre o tipo `RETRIEVER` e o nome **A2 · RAG busca híbrida**. A saída da revisão inclui contagens de documentos e trechos, busca vazia e scores dos trechos selecionados. Uma seleção vazia tem score ausente. A observação **A2 · montar contexto RAG** mede a montagem dos trechos enviados ao modelo. O score é a classificação híbrida da implementação do recuperador, influenciada pela combinação dos sinais e pela estratégia de seleção. Leia-o como uma medida do ranqueamento.

## Operação e diagnóstico

Na raiz do repositório, execute os comandos abaixo para administrar a instalação existente durante uma manutenção autorizada. Pare os serviços em ordem de dependência e mantenha os volumes.

```bash
langfuse_compose() {
  docker compose --project-name sinergia2-obs --env-file observabilidade/.env \
    -f observabilidade/docker-compose.yml "$@"
}
langfuse_compose ps
curl -fsS http://127.0.0.1:3000/api/public/health
langfuse_compose logs --tail=50 langfuse-web langfuse-worker
# Durante uma manutenção autorizada
langfuse_compose stop langfuse-web langfuse-worker
langfuse_compose up -d langfuse-web langfuse-worker
langfuse_compose restart langfuse-web langfuse-worker
```

Se a interface responder e uma trace esperada não aparecer, confirme projeto, ambiente, período, amostragem, modo efetivo do agente e a presença das chaves no processo. Consulte os logs localmente e preserve segredos ao compartilhar diagnósticos. Se o serviço ficar indisponível, confirme que o aplicativo continua respondendo e investigue o exportador e o worker.

Veja a [documentação técnica](../tools-agent-ops.md#12-langfuse--revisão-da-observabilidade-dos-agentes) para arquitetura, testes, dashboards candidatos e reversão.
