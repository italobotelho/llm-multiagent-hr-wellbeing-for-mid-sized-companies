# Manual de uso do monitoramento Sinergia

## Acesso

| Ferramenta | Endereço local | Uso |
|---|---|---|
| Grafana | `http://127.0.0.1:3001` | Dashboards e investigação por período |
| Prometheus | `http://127.0.0.1:9090` | Consultas PromQL, targets e regras |
| Sinergia | `http://127.0.0.1:8000` ou `http://<IP-LAN>:8000` | Aplicação e verificação do fluxo normal |

No Grafana, entre com sua conta e abra **Dashboards → SinergIA 2**. Grafana e Prometheus usam endereços locais. Blackbox, cAdvisor e Node Exporter são consultados pelo Prometheus na rede Docker.

## Monitoramento operacional

Abra **SINERGIA — MONITORAMENTO OPERACIONAL** em `http://127.0.0.1:3001/d/sinergia-operacional`. Selecione o período no canto superior direito e use os filtros de agente, serviço e contêiner. O dashboard atualiza a cada 30 segundos.

1. Compare **Saúde HTTP** com **Coleta de métricas**. A primeira mede a resposta da aplicação na rota `/saude`. A segunda mede a coleta na porta interna `9464`. O A3 é simulado.
2. Escolha o agente e examine o gráfico de códigos HTTP junto com o volume. A taxa de erro usa respostas 5xx. A rota de saúde fica fora dos gráficos HTTP.
3. Compare latência média e P95. P95 de 2 s indica que cerca de 95% das requisições observadas concluíram em até 2 s. A latência é HTTP. Os timeouts exibidos são falhas finais de despacho do A0, quando essa instrumentação está implantada.
4. Em **Infraestrutura Docker**, 100% de CPU equivale a um núcleo. A memória do contêiner usa o conjunto de trabalho e o limite reportado. Leituras e escritas dependem das métricas que Docker e o kernel disponibilizam.
5. Em **Alertas operacionais**, localize a regra e confirme seu estado no Prometheus em `/alerts`. Uma regra pendente já ultrapassou o limite e aguarda o tempo configurado. Uma regra ativa já cumpriu esse tempo.

Um painel sem dados pode indicar ausência de tráfego, um filtro sem correspondência ou um target indisponível. Confira o intervalo e a página `/targets` antes de interpretar o resultado.

## Indicadores de negócio

**SINERGIA — INDICADORES DE NEGÓCIO** requer a fonte `PostgreSQL Sinergia` e o complemento de provisionamento correspondente. A fonte está ativa e usa TLS com uma conta exclusiva de leitura. Acesse em `http://127.0.0.1:3001/d/sinergia-negocio`.

Selecione período e granularidade. Os filtros de área, setor e cargo se aplicam à distribuição de colaboradores. Os filtros de agente e categoria se aplicam às tarefas. Os cards de cadastro e as tabelas acumuladas representam o histórico disponível, independentemente do período selecionado. A atualização ocorre a cada cinco minutos.

Mensagens de autoria de pessoas representam a atividade de chat. Casos do A0 e tarefas A1–A3 têm unidades distintas. Grupos pequenos são suprimidos nos recortes protegidos. Uma lacuna pode representar supressão ou falta de dados. RAG e OCR aparecem com notas de cobertura.

## Usuários e frequência de uso

**SINERGIA — USUÁRIOS E FREQUÊNCIA DE USO** usa a mesma fonte PostgreSQL do dashboard de negócio. Acesse em `http://127.0.0.1:3001/d/sinergia-usuarios`.

- **Contas cadastradas** mostra o total atual e, quando publicáveis, as contas habilitadas e desabilitadas.
- **Quantidade atual por perfil** apresenta ADMIN, RH, COLABORADOR, GESTOR, TST e AUDITOR. Contagens pequenas podem aparecer em branco. Uma segunda contagem também pode ser ocultada para proteger o valor que seria dedutível pelo total.
- **Cadastros por mês** usa a data de criação da conta. **Logins bem-sucedidos** usa a auditoria e distingue eventos de contas distintas.
- **Usuários e mensagens por período** conta atividade de chat em granularidade diária, semanal ou mensal. **Frequência de uso** agrupa contas por número de mensagens no histórico inteiro.

O seletor de período vale para as séries temporais. O quadro por perfil e a distribuição histórica são acumulados. O perfil exibido corresponde ao cadastro atual.

## Operação dos serviços

Execute na raiz do repositório. O comando seleciona o projeto existente e seus volumes. O arquivo privado `observabilidade/.env.grafana-postgresql` já contém a credencial necessária para o provisionamento. Mantenha-o com permissão `0600` e fora do Git.

```bash
monitoramento() {
  docker compose --project-name sinergia2-obs --env-file observabilidade/.env \
    --env-file observabilidade/.env.grafana-postgresql \
    -f observabilidade/docker-compose.yml \
    -f observabilidade/docker-compose.monitoramento.yml \
    -f observabilidade/docker-compose.grafana-postgresql.yml "$@"
}

monitoramento config --quiet
monitoramento ps
monitoramento stop grafana prometheus cadvisor blackbox node-exporter
monitoramento up -d --no-deps blackbox node-exporter cadvisor prometheus grafana
monitoramento logs --tail=50 grafana prometheus cadvisor blackbox node-exporter
```

Após iniciar, aguarde os healthchecks e pelo menos dois ciclos de coleta. Execute:

```bash
curl -fsS http://127.0.0.1:3001/api/health
curl -fsS http://127.0.0.1:9090/-/ready
curl -fsS http://127.0.0.1:8000/saude
```

No Prometheus, abra `/targets` e confirme os quatro scrapes de agentes, as quatro sondas de saúde e os exporters. Na tela de consulta, use `probe_success{job="sinergia-saude"}`, `up` e `node_load1`. Consulte `/rules` para conferir a avaliação dos alertas. Se precisar reverter, siga o procedimento do [guia técnico](../tools-agent-ops.md#114-ativação-aprovada-e-reversão).

## Langfuse

Consulte o [manual de uso do Langfuse](langfuse.md) para navegar pelas traces, filtrar observações por agente e acompanhar tokens, custo estimado e RAG.
