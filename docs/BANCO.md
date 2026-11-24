# Banco de dados

PostgreSQL 16, banco `sinergia`, contêiner `db` (porta `127.0.0.1:5432`). Migrações em `db/migracoes/NNNN_*.sql`,
aplicadas em ordem por `python -m db_init` (ou `python -m db_init.migrar`), registradas em `public.migracao_aplicada`
com o sha256 — arquivo alterado depois de aplicado é erro. As permissões ficam em `db/permissoes.sql`, reaplicado
inteiro a cada execução do db-init (revoga tudo e concede de novo: o arquivo é a fonte única da verdade).

## Schemas

| Schema | Quem grava | Conteúdo |
|---|---|---|
| `cadastro` | carga; A0 só em `usuario`, `usuario_setor`, `profissional_saude`, `clinica`, `parametro_sistema` e nas colunas de contato de `colaborador` | Empresa, pessoas, ponto, férias, SST, benefícios, feriados, parâmetros, listas de referência |
| `afastamento` | A1 (futuro) | Atestados, arquivos, campos, divergências, baixa física (sem CID) |
| `bem_estar` | A2 (futuro) | Pausas, preferências, lembretes, recomendações |
| `apoio` | A3 (futuro); A2 só insere em `solicitacao_epi` | Alertas, histórico, avisos, EPIs, indicadores |
| `orquestracao` | A0 | Casos, transições, conversas, tráfego (`tarefa_agente`), entregas, caixa do RH, sessões, auditoria |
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
| `a0_orquestrador` | S; IUD em usuario, usuario_setor, profissional_saude, clinica, parametro_sistema; U só em `colaborador(email, email_confirmado_em, telefone, preferencia_aviso)` | S | S | S | SIUD (só I em caso_transicao, log_acesso) | SIUD (só I em historico) | S | dono (CREATE) |
| `a1_recepcao` | S | SIUD | — | — | — | — | — | — |
| `a2_bem_estar` | S | — | SIUD | S+I só em solicitacao_epi | — | — | — | — |
| `a3_apoio` | S | S | S | SIUD (só I em alerta_historico) | — | — | S | — |
| `rh_consulta` | — | — | — | — | — | — | S (`statement_timeout` 5 s) | — |
| `carga_dados` | SIUD | SIUD | SIUD | SIUD | SIUD | SIUD | — | — |
| `manutencao` | SIUDT | SIUDT | SIUDT | SIUDT | SIUDT | SIUDT | S | SIUDT |

Todos com senha `SENHA_PAPEIS` (`1234` em desenvolvimento). Nenhum é superusuário. O superusuário `admin` só é usado
pelo db-init (papéis, schemas, permissões) e pelo Adminer.

## Tabelas só inserção

`orquestracao.caso_transicao`, `orquestracao.log_acesso`, `configuracao.historico`, `apoio.alerta_historico`:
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

## Dados fictícios e padrões plantados

Ver a seção "Padrões plantados" abaixo (preenchida na Fase 2).
