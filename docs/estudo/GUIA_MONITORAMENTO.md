# Monitoramento pelo terminal

O monitor lê as tabelas que o A0 já mantém e os logs existentes de LLM. Ele expõe metadados selecionados para estudo e diagnóstico. JSON, CSV e saída contínua usam a mesma projeção. Payloads, mensagens, dados de anexos, nomes, endereços, tokens, chaves e texto livre de erros ficam fora da saída.

## Conexão e permissões

Execute a partir da raiz. O monitor usa a configuração libpq. Use `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER` e um `PGPASSFILE` privado ou `PGSERVICE` configurado. Nenhum script carrega os arquivos `.env` do projeto ou busca senha administrativa automaticamente.

```bash
export PGHOST=127.0.0.1 PGPORT=5432 PGDATABASE=sinergia
export PGUSER=nome_do_papel_de_leitura
# Configure PGPASSFILE ou PGSERVICE antes da primeira consulta.
make monitor-agentes
```

Substitua o nome ilustrativo por um papel autorizado e configurado. O projeto atual fornece `rh_consulta` para visões de relatório. Esse papel não cobre as tabelas operacionais do monitor. As conexões do monitor aplicam somente leitura e timeout de 5 s e recusam superusuário. Na demonstração, `a0_orquestrador` cobre as consultas com a sessão em modo somente leitura, mas tem privilégios próprios de escrita. Para uso recorrente, proponho um papel separado com `USAGE` apenas nos schemas necessários e `SELECT` limitado às tabelas e colunas das consultas. Por exemplo, conceda acesso às colunas de estado e tempo em `configuracao.vw_agente`, sem conceder acesso global à visão, que também expõe campos sensíveis. Tráfego precisa ler `tarefa_agente.resultado` para extrair metadados. Se o papel precisar ficar impedido de ler o envelope bruto, crie uma visão com a projeção e conceda acesso só à visão. A criação de papel ou visão depende de autorização adicional.

O comando de LLM usa o acesso local ao Docker. Quem opera o Docker pode ter privilégios amplos no host. Restrinja esse comando aos operadores autorizados. A saída do script filtra os campos do log e mantém só um booleano de erro. A rotação de logs limita o histórico observado.

Fontes: `scripts/monitoramento/monitor.py` (`conectar`, `consultar`, `ler_llm`), [dicionário do banco](DICIONARIO_BANCO.md#matriz-de-permissões) e [manual de conexões](MANUAL_CONEXOES.md).

## Comandos

| Fonte | Uso | Filtros |
|---|---|---|
| `trafego` | Metadados de TAREFA e RESULTADO, status, modo, horário, expiração e eventos conhecidos. | `--agente`, `--acao`, `--estado` atual do caso, `--status` da tarefa, `--caso`, `--mensagem` UUID de tarefa ou de resultado. |
| `casos` | Transições, inclusive recusadas, e estado atual. | `--caso`, `--estado`, `--agente` que moveu. |
| `agentes` | Situação de aprovação, online, último sinal e modo de conexão. | `--agente`, `--status`. |
| `conversas` | Metadados das mensagens dos chats do funcionário e RH, com método de classificação quando previsto. | `--conversa`, `--caso`. |
| `humanas` | Metadados das mensagens na caixa do RH. | `--id-conversa-humana`, `--caso`. |
| `entregas` | Canal, status, tentativas e horários. | `--caso`, `--status`. |
| `decisoes` | Tipos de decisões persistidas e indicação de uso de LLM. | `--caso`. |
| `checkpoints` | Metadados de checkpoint do namespace principal associado à conversa. | `--conversa`. |
| `historico` | Caso, transições, tarefas, entregas, conversas associadas, decisões e linha do tempo em JSON. | `--caso` obrigatório. |
| `llm` | Metadados reconhecidos dos logs de chamadas já existentes. | `--limite` conta linhas de log examinadas, incluindo linhas de outros componentes. |

```bash
make monitor-trafego ARGS='--seguir --agente A1 --intervalo 1'
make monitor-casos ARGS='--caso 42'
make monitor-agentes ARGS='--seguir'

uv run --locked --extra app python scripts/monitoramento/monitor.py trafego \
  --acao a3.verificar_caso --status RESPONDIDA --limite 30 --formato csv > trafego.csv
uv run --locked --extra app python scripts/monitoramento/monitor.py historico --caso 42 > caso-42.json
uv run --locked --extra app python scripts/monitoramento/monitor.py llm --seguir --limite 200
uv run --locked --extra app python scripts/monitoramento/monitor.py checkpoints --conversa 12
```

Escolha IDs existentes no seu ambiente. Os relatórios são impressos na saída padrão. Redirecionar com `>` cria ou sobrescreve o arquivo indicado. Utilize permissões locais apropriadas para guardar exportações. O CSV inclui objetos serializados em JSON nas colunas de TAREFA e RESULTADO. JSON formatado é o padrão em consultas pontuais. `--formato jsonl` produz um objeto por linha. No modo `--seguir`, o primeiro lote é a janela inicial e os lotes seguintes emitem apenas linhas novas ou alteradas comparadas à consulta anterior. A janela padrão tem até 50 registros, configurável por `--limite`. Aplique filtro por caso ou UUID para acompanhar alterações de uma tarefa mais antiga. Sair da janela ou do filtro significa que o registro deixa de aparecer.

Exemplo ilustrativo de uma linha em modo contínuo:

```json
{"agente":"A2","status":"APROVADO","online":true,"ultimo_sinal":"2026-11-24 13:10:00+00:00","modo":"DOCKER_LOCAL","esquema":"http"}
```

Para rastrear um caso, comece em `linha_do_tempo` e use os IDs para voltar às seções detalhadas. Os conjuntos consultados diretamente pelo ID do caso estão separados da conversa mais ampla associada, que pode incluir outros assuntos. Mensagens e entregas sem vínculo SQL ao caso só aparecem quando o vínculo de conversa está disponível ou em uma consulta independente. Para eventos persistidos nos resultados, veja `trafego[].resultado.eventos`.

## Limites de observação

- A consulta contínua observa o estado confirmado a cada intervalo. Uma tarefa que recebe 200 entre duas consultas pode aparecer diretamente como `RESPONDIDA`. Tentativas individuais de rede e transições intermediárias da própria linha não são capturadas por essa fonte.
- `online` é calculado em `configuracao.vw_agente` pela janela de sinal de vida. Uma sonda HTTP separada confirma se o endereço responde agora.
- Checkpoints mostram estados persistidos, passo e encadeamento, quando disponível. O monitor evita desserializar blobs. A fonte atual não oferece um evento confiável por execução de nó nem tempos de início e fim.
- O A0 registra chamadas do LLM em log e em janela de memória. O monitor de log depende desse formato e do histórico retido. As decisões no banco são outra fonte e não equivalem a todas as chamadas.
- Uma instrumentação futura pode registrar apenas identificador de execução, nó, início/fim, duração e categoria de erro. Uma visão administrativa para o tráfego ou um registro persistente por tentativa HTTP também são extensões possíveis. A implementação exige aprovação específica e revisão dos campos e retenção.

Fontes: `servicos/a0/web/admin_agentes.py` (`_consulta_trafego`, 108–126), `servicos/a0/llm.py` (`_registrar`, 79–83), `servicos/a0/grafo/conversa.py` (`iniciar`, 360–372), `db/migracoes/0005_configuracao.sql:54–57`.
