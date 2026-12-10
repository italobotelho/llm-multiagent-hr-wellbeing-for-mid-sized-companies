# Banco de dados

PostgreSQL 16, banco `sinergia`, contêiner `db` (porta `127.0.0.1:5432`). Migrações em `db/migracoes/NNNN_*.sql`,
aplicadas em ordem por `python -m db_init` (ou `python -m db_init.migrar`), registradas em `public.migracao_aplicada`
com o sha256 — arquivo alterado depois de aplicado é erro. As permissões ficam em `db/permissoes.sql`, reaplicado
inteiro a cada execução do db-init (revoga tudo e concede de novo: o arquivo é a fonte única da verdade).

## Schemas

| Schema | Quem grava | Conteúdo |
|---|---|---|
| `cadastro` | carga; A0 só em `usuario`, `usuario_setor`, `profissional_saude`, `clinica`, `parametro_sistema` e nas colunas de contato de `colaborador` | Empresa, pessoas, ponto, férias, SST, benefícios, feriados, parâmetros, listas de referência |
| `afastamento` | A1 (`a1-sinergia` via `a1_recepcao`) | Atestados, arquivos, campos, divergências, baixa física, `resultado_a1` (sem CID no núcleo) |
| `bem_estar` | A2 (`a2_bem_estar` ativo via `DATABASE_URL` no Compose) | Pausas, preferências, lembretes, `recomendacao_beneficio` (reservada) |
| `apoio` | A3 (`a3_apoio`, simulador atual não grava); A2 insere em `solicitacao_epi` (alinhada na migração `0010`) | Alertas, histórico, avisos, EPIs, indicadores |
| `orquestracao` | A0 | Casos, transições, conversas, tráfego (`tarefa_agente`), `chamada_llm` (migração `0010`), entregas, caixa do RH, sessões, auditoria |
| `configuracao` | A0 | Assuntos, agentes, códigos de registro, integrações, modelos de mensagem, jobs, histórico |
| `relatorio` | ninguém (visões) | Agregados com grupo mínimo |
| `langgraph` | A0 | Checkpoints do LangGraph (criados pelo próprio A0 no primeiro start) |

## Diagrama (principais relações)

```mermaid
erDiagram
  area ||--o{ setor : tem
  setor ||--o{ colaborador : lota
  cargo ||--o{ colaborador : ocupa
  colaborador ||--o| usuario : acessa
  usuario ||--o{ usuario_setor : "gestor vê"
  colaborador ||--o{ registro_ponto : marca
  colaborador ||--o{ periodo_aquisitivo : adquire
  colaborador ||--o{ ferias : goza
  cargo ||--o{ cargo_epi : exige
  cargo ||--o{ cargo_treinamento : exige
  colaborador ||--o{ exame_colaborador : faz
  colaborador ||--o{ atestado : apresenta
  profissional_saude ||--o{ atestado : emite
  atestado ||--o{ atestado_divergencia : tem
  atestado ||--o| baixa_fisica : original
  colaborador ||--o{ entrega_epi : recebe
  colaborador ||--o{ solicitacao_epi : pede
  colaborador ||--o{ alerta : gera
  colaborador ||--o{ caso : abre
  caso ||--o{ caso_transicao : percorre
  caso ||--o{ tarefa_agente : dispara
  conversa ||--o{ mensagem : contém
  usuario ||--o{ entrega : recebe
  conversa_humana ||--o{ mensagem_humana : contém
```

## Matriz de acesso (papéis)

S = SELECT, I/U/D = INSERT/UPDATE/DELETE, T = TRUNCATE. Testada em `testes/banco/test_permissoes.py`.

| Papel | cadastro | afastamento | bem_estar | apoio | orquestracao | configuracao | relatorio | langgraph |
|---|---|---|---|---|---|---|---|---|
| `a0_orquestrador` | S; IUD em usuario, usuario_setor, profissional_saude, clinica, parametro_sistema; U só em `colaborador(email, email_confirmado_em, telefone, preferencia_aviso)` | S (exceto `resultado_a1`, comentada na migração `0011`) | S | S | SIUD (só I em caso_transicao, log_acesso, chamada_llm) | SIUD (só I em historico) | S | dono (CREATE) |
| `a1_recepcao` | S | SIUD | — | — | — | — | — | — |
| `a2_bem_estar` | S | S (`id_atestado`, `id_colaborador`, `inicio`, `fim`, `situacao_validacao` de `atestado`) | SIUD | S+I só em solicitacao_epi | — | — | — | — |
| `a3_apoio` | S | S | S | SIUD (só I em alerta_historico) | — | — | S | — |
| `rh_consulta` | — | — | — | — | — | — | S (`statement_timeout` 5 s) | — |
| `carga_dados` | SIUD | SIUD | SIUD | SIUD | SIUD | SIUD | — | — |
| `manutencao` | SIUDT | SIUDT | SIUDT | SIUDT | SIUDT | SIUDT | S | SIUDT |

Todos com senha `SENHA_PAPEIS` (`1234` em desenvolvimento). Nenhum é superusuário. O superusuário `admin` só é usado
pelo db-init (papéis, schemas, permissões) e pelo Adminer.

## Tabelas só inserção

`orquestracao.caso_transicao`, `orquestracao.log_acesso`, `orquestracao.chamada_llm`, `configuracao.historico`, `apoio.alerta_historico`:
o trigger `public.somente_insercao()` recusa UPDATE e DELETE (até do superusuário). `TRUNCATE` (restauração da demo)
não dispara o trigger.

## Visões de `relatorio` e grupo mínimo

Toda contagem sai como `<x>` (NULL se 0 < x < `grupo_minimo_agregado`) e `<x>_exib` (texto, "menos de 5").
As visões trazem `nivel` = `EMPRESA`, `AREA` ou `SETOR` (GROUPING SETS): o dashboard escolhe o nível do filtro
em vez de somar grupos protegidos.

| Visão | Linhas |
|---|---|
| `vw_situacao_colaborador` | ativos, afastados hoje, de férias hoje |
| `vw_absenteismo_mensal` | 18 meses: colaboradores, dias úteis, dias perdidos, absenteísmo %, atestados |
| `vw_atestados_status` | por mês, tipo, situação de validação, origem |
| `vw_casos_estado` | casos por estado |
| `vw_alertas_abertos` | por regra A3.x, prioridade e destino |
| `vw_alertas_resumo` | total de alertas abertos (migração 0007) |
| `vw_ferias_proximas` | mês atual e os dois seguintes |
| `vw_sst_pendencias` | exames vencidos/vencendo, treinamentos, EPIs |
| `vw_fila_validacao_rh` | casos em `EM_VALIDACAO_RH` por tipo de divergência |
| `vw_entregas_status` | mensagens por mês, canal, tipo e status |

"Hoje" nas visões é `public.hoje_sistema()`: usa `SINERGIA_DATA_REFERENCIA` (o db-init grava em `sinergia.hoje`
com `ALTER DATABASE`) ou a data atual em America/Sao_Paulo.

## Colunas acrescentadas à especificação

- `orquestracao.caso`: `id_atestado`, `id_conversa`, `motivo_decisao_rh`.
- `orquestracao.caso_transicao.aceita` (registra a transição proibida recusada).
- `orquestracao.tarefa_agente`: `aplicada_em` (idempotência), `expira_em`.
- `orquestracao.entrega`: `tipo`, `id_caso`, `obrigatoria`, `sensivel`, `autor`, `erro`, `enviada_em`.
- `orquestracao.conversa_humana`: `id_solicitante`, `origem`, `lida_rh`, `lida_solicitante`; `mensagem_humana.do_rh`.
- `configuracao.agente`: `cadastrado_em`; `online` é calculado na visão `configuracao.vw_agente` (sinal nos últimos 150 s).
- `configuracao.codigo_registro`: `reutilizavel`, `usado_por`; `configuracao.job`: `descricao`, `tipo`, `chama_agente`.

## Dados fictícios

Gerador em `servicos/dados_ficticios/` (executado pelo db-init com o papel `carga_dados`). Semente `SEED=42`; datas
relativas ao "hoje" do sistema. Idempotente: se `cadastro.empresa` já tem linha, nada é gerado de novo (só a
configuração inicial que faltar é gravada, sem sobrescrever o painel). `make restaurar-demo` faz backup
(`pg_dump` com `manutencao` no volume `backups`) e recria tudo, preservando o schema `configuracao`.

Volumes gerados (aprox.): 400 colaboradores (380 ativos), 418 usuários, ~2 500 atestados em 18 meses
(absenteísmo médio ~3,4%, pico em maio–julho), ~41 000 marcações de ponto (6 meses), ~6 500 entregas de EPI,
30 casos do A0, ~100 tarefas no tráfego, ~190 entregas, 10 conversas na caixa do RH, 60 alertas.

Todos os usuários começam com a senha `1234` — o seed calcula **um** hash Argon2id e usa em todos (só desenvolvimento).

### Ids fixos

| O quê | Ids de colaborador (matrícula = 10000 + id) |
|---|---|
| Funcionário dos roteiros (sem casos, Montagem e Pintura, avisos por e-mail, aviso de privacidade pendente) | 2 (`10002`) |
| Reservados (sem eventos aleatórios nos últimos 60 dias) | 1–140 |
| Casos do histórico do A0 | 21, 22, 101–128 (ver `CASOS_A0` em `gerador.py`) |
| Fila do RH (`EM_VALIDACAO_RH`) | 101 profissional fora da lista · 102 clínica desconhecida · 103 nome diferente · 104 valor confirmado difere · 105 baixa confiança corrigida |
| Escalados | 21 e 22 (divergência de ponto), 106 (sem conferência em 72 h) |
| Caixa do RH | 131 (mensagem sensível, prioridade alta), 132–137, `gestor`, `tst`, `auditor` |

### Padrões plantados (seção 7.3)

| Regra | O que foi plantado | Ids |
|---|---|---|
| A3.1 | Ponto marcado durante o afastamento (3 dias de atestado com ponto) | colaboradores 21, 22, 23 · atestados 1, 2, 3 |
| A3.2 | 4 atestados do setor Soldagem nos últimos 7 dias | colaboradores 31–34 · atestados 4–7 |
| A3.3 | 6 períodos concessivos vencendo em 10–50 dias sem férias | colaboradores 41–46 |
| A3.3 | Setor Expedição com > 30% de férias no mês seguinte (9 de 23) | setor 11 |
| A3.4 | EPI obrigatório nunca entregue (5) e troca vencida (5) | colaboradores 51–55 e 56–60 |
| A3.4 | CA vencendo em 5, 12 e 25 dias | EPIs 3, 7, 12 |
| A3.4 | 3 solicitações de EPI abertas há 26, 50 e 75 h | colaboradores 61–63 · solicitações 26–28 |
| A3.5 | 5 originais vencidos sem baixa física | colaboradores 71–75 · atestados 8–12 |
| A3.6 | Afastamento passando do 16º dia (25 dias desde hoje − 17) | colaborador 81 · atestado 13 |
| A3.6 | 30 dias de afastamento, já terminado, sem exame de retorno | colaborador 82 · atestado 14 |
| A3.7 | 2 alertas abertos há mais de 48 h sem nenhuma resposta | alertas 26 e 27 (das solicitações de 50 e 75 h) |

Também há alertas **abertos** de todas as regras (A3.1 a A3.7) e 25 alertas antigos já resolvidos. Os testes
(`make teste-dados`) conferem cada padrão por SQL.
