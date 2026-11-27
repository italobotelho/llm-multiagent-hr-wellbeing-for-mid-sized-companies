# Dicionário do banco de dados

Levantamento do PostgreSQL 16.16 em execução, cruzado com as migrações e o código da revisão `1e7a9b6`. As consultas de inventário usaram o catálogo do PostgreSQL em modo somente leitura. Os nomes, tipos, restrições, índices e triggers são os observados na instância. Os exemplos de estudo evitam envelopes completos, dados pessoais e segredos.

## Índice

| Schema | Tabelas | Visões | Índices | Finalidade |
|---|---:|---:|---:|---|
| [cadastro](#schema-cadastro) | 24 | 0 | 47 | Empresa, pessoas, ponto, benefícios e referências. |
| [afastamento](#schema-afastamento) | 5 | 0 | 9 | Atestados, campos, divergências, anexos e baixa física. |
| [bem_estar](#schema-bem_estar) | 4 | 0 | 7 | Pausas, preferências, lembretes e recomendações. |
| [apoio](#schema-apoio) | 6 | 0 | 10 | Alertas, EPIs, avisos e indicadores. |
| [orquestracao](#schema-orquestracao) | 14 | 0 | 29 | Casos, tarefas, conversas, entregas, sessões e auditoria. |
| [configuracao](#schema-configuracao) | 7 | 1 | 11 | Regras, agentes, integrações e agendamentos. |
| [relatorio](#schema-relatorio) | 0 | 10 | 0 | Visões para painel e consulta agregada. |
| [langgraph](#schema-langgraph) | 4 | 0 | 7 | Checkpoints da conversa do funcionário. |
| [public](#schema-public) | 1 | 0 | 1 | Histórico das migrações da aplicação. |

Veja também [papéis](#matriz-de-permissões), [consultas de estudo](#consultas-de-estudo), [migrações e carga](#migrações-e-dados-fictícios), [backup](#backup-e-recuperação), [funções SQL](#funções-sql) e [sequências](#sequências).

## Matriz de permissões

**S** = SELECT, **I** = INSERT, **U** = UPDATE, **D** = DELETE, **T** = TRUNCATE. A matriz resume as operações de tabela. As fichas usam A0–A3 para os papéis de serviço, Carga para `carga_dados`, Manutenção para `manutencao` e RH para `rh_consulta`. Privilégios de dono, schema, sequência e por coluna têm efeitos adicionais. Nos quatro históricos sujeitos a trigger, U e D podem constar no catálogo e ainda assim são recusados na execução.

| Papel | cadastro | afastamento | bem_estar | apoio | orquestracao | configuracao | relatorio | langgraph |
|---|---|---|---|---|---|---|---|---|
| `a0_orquestrador` | S, mais acessos delimitados abaixo | S | S | S | SIUD, sujeito a trigger | SIUD, sujeito a trigger | S | Dono das tabelas, CREATE no schema |
| `a1_recepcao` | S | SIUD | — | — | — | — | — | — |
| `a2_bem_estar` | S | — | SIUD | S e I em `solicitacao_epi` | — | — | — | — |
| `a3_apoio` | S | S | S | SIUD, sujeito a trigger | — | — | S | — |
| `rh_consulta` | — | — | — | — | — | — | S | — |
| `carga_dados` | SIUD | SIUD | SIUD | SIUD | SIUD | SIUD | — | — |
| `manutencao` | SIUDT | SIUDT | SIUDT | SIUDT | SIUDT | SIUDT | S | SIUDT |

- No `cadastro`, o A0 também tem IUD em `usuario`, `usuario_setor`, `profissional_saude`, `clinica` e `parametro_sistema`, e UPDATE de `colaborador` nas colunas `email`, `email_confirmado_em`, `telefone` e `preferencia_aviso`.
- Em `public`, A0 e Manutenção podem ler `migracao_aplicada`. A criação e o registro de migrações ocorrem pela conta administrativa no inicializador.
- As quatro tabelas de histórico com proteção contra UPDATE e DELETE são `apoio.alerta_historico`, `orquestracao.caso_transicao`, `orquestracao.log_acesso` e `configuracao.historico`. O trigger `public.somente_insercao()` protege alterações por linha. Exercícios de restauração podem executar TRUNCATE, que tem privilégio e semântica próprios.
- As sequências necessárias às inserções têm concessões próprias. O A2 tem concessão específica na sequência de `apoio.solicitacao_epi`. O papel de carga pode ajustar sequências dos schemas que semeia. O papel de manutenção também tem concessões em `langgraph`.
- `rh_consulta` tem timeout de cinco segundos configurado pelo inicializador de papéis. Use as visões para estudo. A conta administrativa fica restrita ao provisionamento e à administração.

Fontes: `db/permissoes.sql:24–77`, `servicos/db_init/papeis.py` (`criar_papeis`, a partir da linha 22), `db/migracoes/0001_schemas.sql:23–30`.

### Escrita atual e responsabilidade dos agentes reais

| Dados | Escrita implementada |
|---|---|
| `cadastro` | Carga inicial, além de alterações operacionais do A0 em contas, referência e contato, dentro dos privilégios acima. |
| `afastamento` | Carga e manutenção da demonstração. Escrita operacional prevista para o A1 real. |
| `bem_estar` | Carga e manutenção da demonstração. Escrita operacional prevista para o A2 real. |
| `apoio` | Carga e manutenção da demonstração. Escrita operacional prevista para o A3 real e inserções de solicitações de EPI pelo A2 real. |
| `orquestracao` | Escrita do A0 e histórico fictício. `avaliacao_judge` está reservada para o Judge. |
| `configuracao` | Inicialização, administração, registro e sinal de agentes, auditoria e atualização de jobs. |
| `relatorio` | Visões derivadas das tabelas. Os dashboards escolhem o nível de agrupamento em vez de somar resultados protegidos. |
| `langgraph` | Escrita pela biblioteca de checkpoint sob o papel do A0. O identificador de thread correlaciona a conversa com o estado do grafo sem uma FK declarada. |

Os agentes simulados gravam no próprio SQLite. Um RESULTADO do simulador pode alterar um caso pelo A0, sem representar uma escrita do agente em uma tabela de domínio. A ficha de cada objeto mostra referências Python pelo nome qualificado. Elas incluem menções, consultas e escritas indiretas via helpers. Use o símbolo e o intervalo para conferir a operação concreta. Tabelas identificadas dinamicamente na carga e objetos acessados pela biblioteca do LangGraph exigem seguir os pontos de entrada descritos adiante.

Fontes: `agentes_sim/agente_sim/armazem.py` (`Armazem`, a partir da linha 24), `servicos/a0/casos/processador.py` (`aplicar`, linhas 113–164), `servicos/a0/grafo/conversa.py` (`iniciar`, 360–372, e `_config`, 389–390).

## Consultas de estudo

Todos os exemplos podem rodar em `BEGIN READ ONLY`. Use apenas um papel autorizado para o exercício e encerre com `ROLLBACK`. Consulte o [manual de conexões](MANUAL_CONEXOES.md) para iniciar o cliente.

**Visões agregadas**, com `rh_consulta`.

```sql
BEGIN READ ONLY;
SELECT nivel, count(*)
FROM relatorio.vw_casos_estado
GROUP BY nivel
ORDER BY nivel;
ROLLBACK;
```

O `count(*)` acima conta linhas da visão. Para estudar os valores de negócio, consulte as colunas agregadas e suas versões de exibição na ficha da visão. Um agregado protegido pode aparecer como NULL no campo numérico e com rótulo no campo de exibição.

**Tarefas e estados**, em sessão autorizada a ler as tabelas operacionais. Substitua o identificador pelo caso de estudo. O exemplo com `WHERE` evita mostrar envelopes completos.

```sql
BEGIN READ ONLY;
SELECT id_tarefa_agente, acao, destino, status, enviada_em
FROM orquestracao.tarefa_agente
WHERE id_caso = 42
ORDER BY id_tarefa_agente;

SELECT de, para, quem_moveu, aceita, ocorrido_em
FROM orquestracao.caso_transicao
WHERE id_caso = 42
ORDER BY id_transicao;
ROLLBACK;
```

**Agentes e migrações**, com um papel que tenha acesso aos dois objetos.

```sql
BEGIN READ ONLY;
SELECT agente, situacao, online
FROM configuracao.vw_agente
ORDER BY agente;

SELECT arquivo, aplicada_em
FROM public.migracao_aplicada
ORDER BY arquivo;
ROLLBACK;
```

Exemplo fictício de recorte do roteiro 1. Use-o para reconhecer o encadeamento, sem presumir que o caso 42 exista na base atual.

| Caso ilustrativo | Ação | Destino | Status |
|---:|---|---|---|
| 42 | `a1.registrar_formulario` | A1 | `RESPONDIDA` |
| 42 | `a3.abrir_acompanhamento` | A3 | `RESPONDIDA` |
| 42 | `a3.verificar_caso` | A3 | `RESPONDIDA` |

Fonte: `testes/e2e/test_roteiros.py` (`test_roteiro_1_formulario_sem_divergencia`, linhas 42–51).

## Migrações e dados fictícios

`db-init` espera o PostgreSQL, prepara papéis, aplica os arquivos SQL na ordem do nome e reaplica `db/permissoes.sql`. Cada arquivo aplicado recebe um registro com SHA-256 em `public.migracao_aplicada`. O migrador recusa um arquivo conhecido cujo conteúdo tenha mudado. Para evoluir o esquema, crie uma nova migração numerada e valide em banco descartável, incluindo os privilégios dos novos objetos.

| Migração | Escopo |
|---|---|
| [0001_schemas.sql](../../db/migracoes/0001_schemas.sql) | Schemas e funções comuns. |
| [0002_cadastro.sql](../../db/migracoes/0002_cadastro.sql) | Cadastro e referências. |
| [0003_agentes.sql](../../db/migracoes/0003_agentes.sql) | Afastamento, bem-estar e apoio. |
| [0004_orquestracao.sql](../../db/migracoes/0004_orquestracao.sql) | Orquestração, sessão e auditoria de acesso. |
| [0005_configuracao.sql](../../db/migracoes/0005_configuracao.sql) | Configuração, agentes, integrações e histórico. |
| [0006_relatorio.sql](../../db/migracoes/0006_relatorio.sql) | Funções e visões agregadas. |
| [0007_relatorio_resumo_alertas.sql](../../db/migracoes/0007_relatorio_resumo_alertas.sql) | Visão de resumo dos alertas. |

O gerador usa uma semente configurável e o relógio de referência do projeto. Gera linhas em memória, preserva IDs fixos de referência e grava com COPY em ordem de dependências. Depois, ajusta as sequências. Se `cadastro.empresa` já tem dados, o inicializador pula a geração e ainda aplica configurações iniciais que faltam. Os padrões plantados para estudar ponto, originais, férias, EPIs e alertas estão na documentação existente e nos testes de dados.

Fontes: `servicos/db_init/__main__.py` (`definir_data_referencia` e `main`, linhas 34–57), `servicos/db_init/migrar.py` (`aplicar`, 40–60), `servicos/dados_ficticios/semear.py` (`copiar`, 56–62, `gerar_e_gravar`, 128–140, e `executar`, 143–161), [IDs e padrões fictícios](../BANCO.md#dados-fictícios).

## Backup e recuperação

O backup embutido chama `pg_dump -Fc --no-owner --no-privileges` com o papel `manutencao` e grava um arquivo no volume de backups. Esse arquivo cobre o banco. Para recuperar a aplicação completa, planeje também os anexos no volume de arquivos, a configuração externa que permite abrir material cifrado, e o reprovisionamento de papéis e privilégios. O armazenamento local dos simuladores tem volume próprio e pode ser necessário para preservar o histórico e a configuração deles.

Para ensaiar a recuperação, comece com `pg_restore --list arquivo.dump` em uma cópia protegida do backup. Prepare uma instância de destino descartável, com permissões, serviços e volumes próprios. Decida se o destino receberá o dump completo em banco vazio ou uma restauração de dados sobre esquema compatível. Compare o catálogo, permissões, checkpoints e anexos após a restauração. No formato custom do dump embutido, informe `--no-owner` na restauração quando for reprovisionar a propriedade no destino. Confira explicitamente os donos dos objetos LangGraph e as permissões efetivas antes de iniciar o A0. Veja [segurança e backup](SEGURANCA_BACKUP.md) para o procedimento completo.

A operação **Restaurar dados de demonstração** faz backup, limpa os schemas de dados e gera a carga fictícia. Preserva a configuração prevista pelo código e invalida as sessões apagadas com os dados. A limpeza e a recarga ocorrem em transações distintas. Uma falha depois da limpeza exige recuperação a partir do backup ou nova carga. Esse fluxo é distinto de restaurar os dados de um dump histórico. Use apenas em ambiente autorizado. O [procedimento de recuperação](SEGURANCA_BACKUP.md#recuperar-em-destino-isolado) detalha a validação em banco separado.

Fontes: `servicos/db_init/restaurar.py` (`fazer_backup` e `restaurar`, linhas 23–47), `servicos/dados_ficticios/semear.py` (`executar`, 143–161, e `limpar`, 164–170).

## Como ler o inventário

As fichas abaixo preservam a ordem e os tipos das colunas no catálogo. As restrições mostram PKs, FKs, UNIQUE e CHECK. As definições de índices indicam método, colunas, expressões e predicados quando houver. Triggers internos de integridade referencial são representados pelas próprias FKs. Para colunas de visões, a nulabilidade é a indicada pelo catálogo.


## Schema `cadastro`

Diagrama das chaves estrangeiras declaradas nas tabelas deste schema. As tabelas de destino externas aparecem pelo nome qualificado.

```mermaid
erDiagram
  cadastro__empresa ||--o{ cadastro__area : "id_empresa"
  cadastro__cargo ||--o{ cadastro__cargo_epi : "id_cargo"
  cadastro__epi ||--o{ cadastro__cargo_epi : "id_epi"
  cadastro__cargo ||--o{ cadastro__cargo_treinamento : "id_cargo"
  cadastro__treinamento ||--o{ cadastro__cargo_treinamento : "id_treinamento"
  cadastro__municipio o|--o{ cadastro__clinica : "id_municipio"
  cadastro__cargo ||--o{ cadastro__colaborador : "id_cargo"
  cadastro__municipio o|--o{ cadastro__colaborador : "id_municipio"
  cadastro__setor ||--o{ cadastro__colaborador : "id_setor"
  cadastro__beneficio ||--o{ cadastro__colaborador_beneficio : "id_beneficio"
  cadastro__colaborador ||--o{ cadastro__colaborador_beneficio : "id_colaborador"
  cadastro__colaborador ||--o{ cadastro__colaborador_treinamento : "id_colaborador"
  cadastro__treinamento ||--o{ cadastro__colaborador_treinamento : "id_treinamento"
  cadastro__municipio ||--o{ cadastro__empresa : "id_municipio"
  cadastro__colaborador ||--o{ cadastro__exame_colaborador : "id_colaborador"
  cadastro__colaborador ||--o{ cadastro__ferias : "id_colaborador"
  cadastro__periodo_aquisitivo o|--o{ cadastro__ferias : "id_periodo"
  cadastro__colaborador ||--o{ cadastro__periodo_aquisitivo : "id_colaborador"
  cadastro__colaborador ||--o{ cadastro__registro_ponto : "id_colaborador"
  cadastro__area ||--o{ cadastro__setor : "id_area"
  cadastro__colaborador o|--o{ cadastro__setor : "id_gestor"
  cadastro__colaborador o|--o| cadastro__usuario : "id_colaborador"
  cadastro__setor ||--o{ cadastro__usuario_setor : "id_setor"
  cadastro__usuario ||--o{ cadastro__usuario_setor : "id_usuario"
  cadastro__colaborador ||--o{ cadastro__vacinacao_colaborador : "id_colaborador"
```

### `cadastro.area`

Áreas da empresa (agrupam setores).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:22`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/dashboard.py` — `tela_dashboard` (170–190).
- `servicos/a0/web/funcionario.py` — `_colaborador` (39–42).
- `servicos/a0/web/rh.py` — `ficha` (302–328).
- `servicos/dados_ficticios/gerador.py` — `estrutura` (111–171).
- `servicos/dados_ficticios/semear.py` — `módulo` (28).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_area` | `integer` | Não | Identidade BY DEFAULT | — |
| `id_empresa` | `integer` | Não | — | — |
| `nome` | `text` | Não | — | — |

**Restrições**

- `area_id_empresa_fkey` — `FOREIGN KEY (id_empresa) REFERENCES cadastro.empresa(id_empresa)`
- `area_nome_key` — `UNIQUE (nome)`
- `area_pkey` — `PRIMARY KEY (id_area)`

**Índices**

- `CREATE UNIQUE INDEX area_pkey ON cadastro.area USING btree (id_area)`
- `CREATE UNIQUE INDEX area_nome_key ON cadastro.area USING btree (nome)`

### `cadastro.beneficio`

Benefícios genéricos (sem marcas reais).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:218`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/rh.py` — `ficha` (302–328).
- `servicos/dados_ficticios/gerador.py` — `estrutura` (111–171).
- `servicos/dados_ficticios/semear.py` — `módulo` (31).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_beneficio` | `integer` | Não | Identidade BY DEFAULT | — |
| `nome` | `text` | Não | — | — |
| `categoria` | `text` | Não | — | — |
| `descricao` | `text` | Não | — | — |
| `custo_mensal` | `numeric(10,2)` | Não | `0` | Custo para o colaborador (0 = gratuito). |
| `elegibilidade` | `text` | Sim | — | — |

**Restrições**

- `beneficio_nome_key` — `UNIQUE (nome)`
- `beneficio_pkey` — `PRIMARY KEY (id_beneficio)`

**Índices**

- `CREATE UNIQUE INDEX beneficio_pkey ON cadastro.beneficio USING btree (id_beneficio)`
- `CREATE UNIQUE INDEX beneficio_nome_key ON cadastro.beneficio USING btree (nome)`

### `cadastro.cargo`

Cargos, com o grau de risco (1 a 4, NR-4) que define EPIs e treinamentos.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:38`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/funcionario.py` — `_colaborador` (39–42).
- `servicos/a0/web/rh.py` — `tela_colaboradores` (278–298), `ficha` (302–328).
- `servicos/a0/web/rh_fila.py` — `_caso` (39–47).
- `servicos/dados_ficticios/gerador.py` — `estrutura` (111–171).
- `servicos/dados_ficticios/semear.py` — `módulo` (28).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_cargo` | `integer` | Não | Identidade BY DEFAULT | — |
| `nome` | `text` | Não | — | — |
| `cbo` | `text` | Sim | — | — |
| `grau_risco` | `smallint` | Não | — | — |

**Restrições**

- `cargo_grau_risco_check` — `CHECK (grau_risco >= 1 AND grau_risco <= 4)`
- `cargo_nome_key` — `UNIQUE (nome)`
- `cargo_pkey` — `PRIMARY KEY (id_cargo)`

**Índices**

- `CREATE UNIQUE INDEX cargo_pkey ON cadastro.cargo USING btree (id_cargo)`
- `CREATE UNIQUE INDEX cargo_nome_key ON cadastro.cargo USING btree (nome)`

### `cadastro.cargo_epi`

EPIs obrigatórios por cargo.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:163`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/rh.py` — `ficha` (302–328).
- `servicos/dados_ficticios/gerador.py` — `estrutura` (111–171).
- `servicos/dados_ficticios/semear.py` — `módulo` (30).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_cargo` | `integer` | Não | — | — |
| `id_epi` | `integer` | Não | — | — |
| `quantidade` | `smallint` | Não | `1` | — |

**Restrições**

- `cargo_epi_id_cargo_fkey` — `FOREIGN KEY (id_cargo) REFERENCES cadastro.cargo(id_cargo)`
- `cargo_epi_id_epi_fkey` — `FOREIGN KEY (id_epi) REFERENCES cadastro.epi(id_epi)`
- `cargo_epi_pkey` — `PRIMARY KEY (id_cargo, id_epi)`

**Índices**

- `CREATE UNIQUE INDEX cargo_epi_pkey ON cadastro.cargo_epi USING btree (id_cargo, id_epi)`

### `cadastro.cargo_treinamento`

Treinamentos obrigatórios por cargo.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:201`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/dados_ficticios/gerador.py` — `estrutura` (111–171).
- `servicos/dados_ficticios/semear.py` — `módulo` (31).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_cargo` | `integer` | Não | — | — |
| `id_treinamento` | `integer` | Não | — | — |

**Restrições**

- `cargo_treinamento_id_cargo_fkey` — `FOREIGN KEY (id_cargo) REFERENCES cadastro.cargo(id_cargo)`
- `cargo_treinamento_id_treinamento_fkey` — `FOREIGN KEY (id_treinamento) REFERENCES cadastro.treinamento(id_treinamento)`
- `cargo_treinamento_pkey` — `PRIMARY KEY (id_cargo, id_treinamento)`

**Índices**

- `CREATE UNIQUE INDEX cargo_treinamento_pkey ON cadastro.cargo_treinamento USING btree (id_cargo, id_treinamento)`

### `cadastro.clinica`

Lista de referência do RH: clínicas conhecidas.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:271`.

**Acesso efetivo por objeto** A0 **SIUD** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/rh.py` — `tela_referencias` (139–144), `salvar_clinica` (175–188), `ativar_clinica` (192–196).
- `servicos/a0/web/rh_fila.py` — `_adicionar_a_lista` (72–94).
- `servicos/dados_ficticios/gerador.py` — `profissionais` (402–416).
- `servicos/dados_ficticios/semear.py` — `módulo` (32), `gerar_e_gravar` (128–140).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_clinica` | `integer` | Não | Identidade BY DEFAULT | — |
| `nome` | `text` | Não | — | — |
| `cnpj` | `character(14)` | Sim | — | — |
| `id_municipio` | `integer` | Sim | — | — |
| `ativo` | `boolean` | Não | `true` | — |
| `incluido_por` | `text` | Não | `'carga'::text` | — |
| `incluido_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `clinica_id_municipio_fkey` — `FOREIGN KEY (id_municipio) REFERENCES cadastro.municipio(id_municipio)`
- `clinica_nome_key` — `UNIQUE (nome)`
- `clinica_pkey` — `PRIMARY KEY (id_clinica)`

**Índices**

- `CREATE UNIQUE INDEX clinica_pkey ON cadastro.clinica USING btree (id_clinica)`
- `CREATE UNIQUE INDEX clinica_nome_key ON cadastro.clinica USING btree (nome)`

### `cadastro.colaborador`

Colaboradores (fictícios). Matrícula = 10000 + id.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:46`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Privilégios por coluna** `email`, `email_confirmado_em`, `telefone`, `preferencia_aviso`. Veja a matriz no início.

**Referências Python**

- `servicos/a0/agendador/jobs.py` — `job_confirmacoes` (30–64).
- `servicos/a0/chat_rh/servico.py` — `_propor_acao` (100–125).
- `servicos/a0/entrega/servico.py` — `destinatarios` (28–38), `enviar_email` (144–172).
- `servicos/a0/grafo/conversa.py` — `conversar` (393–401).
- `servicos/a0/web/admin.py` — `criar_usuario` (64–87).
- `servicos/a0/web/funcionario.py` — `módulo` (4), `_colaborador` (39–42), `salvar_contato` (237–247), `confirmar_email` (270–296).
- `servicos/a0/web/rh.py` — `inicio_rh` (36–50), `tela_casos` (55–68), `tela_alertas` (116–134), `tela_colaboradores` (278–298), `ficha` (302–328).
- `servicos/a0/web/rh_fila.py` — `_fila` (30–36), `_caso` (39–47), `avisar_nova_mensagem_rh` (176–188).
- `servicos/dados_ficticios/gerador.py` — `pessoas` (174–270).
- `servicos/dados_ficticios/semear.py` — `módulo` (28).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_colaborador` | `integer` | Não | Identidade BY DEFAULT | — |
| `matricula` | `integer` | Não | — | — |
| `nome` | `text` | Não | — | — |
| `cpf` | `character(11)` | Não | — | CPF fictício com dígitos verificadores válidos, só dígitos. Nunca exposto em visões. |
| `data_nascimento` | `date` | Não | — | — |
| `sexo` | `character(1)` | Não | — | — |
| `id_setor` | `integer` | Não | — | — |
| `id_cargo` | `integer` | Não | — | — |
| `data_admissao` | `date` | Não | — | — |
| `situacao` | `text` | Não | `'ATIVO'::text` | — |
| `data_desligamento` | `date` | Sim | — | — |
| `jornada_inicio` | `time without time zone` | Não | — | Início do turno (06, 07, 08 ou 14h). |
| `jornada_fim` | `time without time zone` | Não | — | — |
| `dependentes` | `smallint` | Não | `0` | — |
| `id_municipio` | `integer` | Sim | — | — |
| `email` | `text` | Sim | — | — |
| `email_confirmado_em` | `timestamp with time zone` | Sim | — | Quando o e-mail atual foi confirmado; sem confirmação não se envia e-mail. |
| `telefone` | `text` | Sim | — | — |
| `preferencia_aviso` | `text` | Não | `'PAINEL'::text` | PAINEL = só no painel; PAINEL_EMAIL = painel e e-mail. |

**Restrições**

- `colaborador_check` — `CHECK ((situacao = 'DESLIGADO'::text) = (data_desligamento IS NOT NULL))`
- `colaborador_check1` — `CHECK (data_desligamento IS NULL OR data_desligamento >= data_admissao)`
- `colaborador_cpf_key` — `UNIQUE (cpf)`
- `colaborador_dependentes_check` — `CHECK (dependentes >= 0)`
- `colaborador_id_cargo_fkey` — `FOREIGN KEY (id_cargo) REFERENCES cadastro.cargo(id_cargo)`
- `colaborador_id_municipio_fkey` — `FOREIGN KEY (id_municipio) REFERENCES cadastro.municipio(id_municipio)`
- `colaborador_id_setor_fkey` — `FOREIGN KEY (id_setor) REFERENCES cadastro.setor(id_setor)`
- `colaborador_matricula_key` — `UNIQUE (matricula)`
- `colaborador_pkey` — `PRIMARY KEY (id_colaborador)`
- `colaborador_preferencia_aviso_check` — `CHECK (preferencia_aviso = ANY (ARRAY['PAINEL'::text, 'PAINEL_EMAIL'::text]))`
- `colaborador_sexo_check` — `CHECK (sexo = ANY (ARRAY['F'::bpchar, 'M'::bpchar]))`
- `colaborador_situacao_check` — `CHECK (situacao = ANY (ARRAY['ATIVO'::text, 'DESLIGADO'::text]))`

**Índices**

- `CREATE UNIQUE INDEX colaborador_pkey ON cadastro.colaborador USING btree (id_colaborador)`
- `CREATE UNIQUE INDEX colaborador_matricula_key ON cadastro.colaborador USING btree (matricula)`
- `CREATE UNIQUE INDEX colaborador_cpf_key ON cadastro.colaborador USING btree (cpf)`
- `CREATE INDEX colaborador_id_setor_idx ON cadastro.colaborador USING btree (id_setor)`
- `CREATE INDEX colaborador_situacao_idx ON cadastro.colaborador USING btree (situacao)`

### `cadastro.colaborador_beneficio`

Adesões aos benefícios.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:229`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/rh.py` — `ficha` (302–328).
- `servicos/dados_ficticios/gerador.py` — `beneficios_bem_estar` (663–709).
- `servicos/dados_ficticios/semear.py` — `módulo` (31).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_colaborador` | `integer` | Não | — | — |
| `id_beneficio` | `integer` | Não | — | — |
| `aderido_em` | `date` | Não | — | — |
| `cancelado_em` | `date` | Sim | — | — |

**Restrições**

- `colaborador_beneficio_id_beneficio_fkey` — `FOREIGN KEY (id_beneficio) REFERENCES cadastro.beneficio(id_beneficio)`
- `colaborador_beneficio_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `colaborador_beneficio_pkey` — `PRIMARY KEY (id_colaborador, id_beneficio)`

**Índices**

- `CREATE UNIQUE INDEX colaborador_beneficio_pkey ON cadastro.colaborador_beneficio USING btree (id_colaborador, id_beneficio)`

### `cadastro.colaborador_treinamento`

Treinamentos realizados.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:208`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/rh.py` — `ficha` (302–328).
- `servicos/dados_ficticios/gerador.py` — `sst` (568–621).
- `servicos/dados_ficticios/semear.py` — `módulo` (31).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_colaborador_treinamento` | `integer` | Não | Identidade BY DEFAULT | — |
| `id_colaborador` | `integer` | Não | — | — |
| `id_treinamento` | `integer` | Não | — | — |
| `data_realizacao` | `date` | Não | — | — |
| `data_vencimento` | `date` | Sim | — | — |

**Restrições**

- `colaborador_treinamento_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `colaborador_treinamento_id_treinamento_fkey` — `FOREIGN KEY (id_treinamento) REFERENCES cadastro.treinamento(id_treinamento)`
- `colaborador_treinamento_pkey` — `PRIMARY KEY (id_colaborador_treinamento)`

**Índices**

- `CREATE UNIQUE INDEX colaborador_treinamento_pkey ON cadastro.colaborador_treinamento USING btree (id_colaborador_treinamento)`
- `CREATE INDEX colaborador_treinamento_id_colaborador_idx ON cadastro.colaborador_treinamento USING btree (id_colaborador)`

### `cadastro.empresa`

Empresa (única nesta versão): Metalúrgica Horizonte S.A.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:12`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/dados_ficticios/gerador.py` — `estrutura` (111–171).
- `servicos/dados_ficticios/semear.py` — `módulo` (3), `módulo` (28), `executar` (143–161).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_empresa` | `integer` | Não | Identidade BY DEFAULT | — |
| `razao_social` | `text` | Não | — | — |
| `nome_fantasia` | `text` | Não | — | — |
| `cnpj` | `character(14)` | Não | — | CNPJ fictício, só dígitos. |
| `id_municipio` | `integer` | Não | — | — |

**Restrições**

- `empresa_cnpj_key` — `UNIQUE (cnpj)`
- `empresa_id_municipio_fkey` — `FOREIGN KEY (id_municipio) REFERENCES cadastro.municipio(id_municipio)`
- `empresa_pkey` — `PRIMARY KEY (id_empresa)`

**Índices**

- `CREATE UNIQUE INDEX empresa_pkey ON cadastro.empresa USING btree (id_empresa)`
- `CREATE UNIQUE INDEX empresa_cnpj_key ON cadastro.empresa USING btree (cnpj)`

### `cadastro.epi`

Equipamentos de proteção individual (NR-6).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:151`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/rh.py` — `ficha` (302–328).
- `servicos/dados_ficticios/gerador.py` — `estrutura` (111–171), `alertas` (729–802).
- `servicos/dados_ficticios/semear.py` — `módulo` (29).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_epi` | `integer` | Não | Identidade BY DEFAULT | — |
| `nome` | `text` | Não | — | — |
| `ca` | `text` | Não | — | Certificado de Aprovação (fictício). |
| `validade_ca` | `date` | Não | — | — |
| `vida_util_dias` | `integer` | Não | — | Intervalo de troca recomendado. |
| `nr` | `text` | Sim | — | — |

**Restrições**

- `epi_nome_key` — `UNIQUE (nome)`
- `epi_pkey` — `PRIMARY KEY (id_epi)`
- `epi_vida_util_dias_check` — `CHECK (vida_util_dias > 0)`

**Índices**

- `CREATE UNIQUE INDEX epi_pkey ON cadastro.epi USING btree (id_epi)`
- `CREATE UNIQUE INDEX epi_nome_key ON cadastro.epi USING btree (nome)`

### `cadastro.exame_colaborador`

Exames ocupacionais (ASO, NR-7). Sem diagnóstico.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:171`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/rh.py` — `ficha` (302–328).
- `servicos/dados_ficticios/gerador.py` — `sst` (568–621).
- `servicos/dados_ficticios/semear.py` — `módulo` (30).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_exame` | `integer` | Não | Identidade BY DEFAULT | — |
| `id_colaborador` | `integer` | Não | — | — |
| `tipo` | `text` | Não | — | — |
| `data_realizacao` | `date` | Não | — | — |
| `data_vencimento` | `date` | Sim | — | — |
| `resultado` | `text` | Não | — | — |

**Restrições**

- `exame_colaborador_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `exame_colaborador_pkey` — `PRIMARY KEY (id_exame)`
- `exame_colaborador_resultado_check` — `CHECK (resultado = ANY (ARRAY['APTO'::text, 'APTO_COM_RESTRICAO'::text, 'INAPTO'::text]))`
- `exame_colaborador_tipo_check` — `CHECK (tipo = ANY (ARRAY['ADMISSIONAL'::text, 'PERIODICO'::text, 'RETORNO_TRABALHO'::text, 'MUDANCA_RISCO'::text, 'DEMISSIONAL'::text]))`

**Índices**

- `CREATE UNIQUE INDEX exame_colaborador_pkey ON cadastro.exame_colaborador USING btree (id_exame)`
- `CREATE INDEX exame_colaborador_id_colaborador_data_vencimento_idx ON cadastro.exame_colaborador USING btree (id_colaborador, data_vencimento)`

### `cadastro.feriado`

Feriados (Campinas/SP) usados no cálculo de dias úteis.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:238`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/dados_ficticios/gerador.py` — `estrutura` (111–171).
- `servicos/dados_ficticios/semear.py` — `módulo` (32).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `data` | `date` | Não | — | — |
| `nome` | `text` | Não | — | — |
| `tipo` | `text` | Não | — | — |

**Restrições**

- `feriado_pkey` — `PRIMARY KEY (data)`
- `feriado_tipo_check` — `CHECK (tipo = ANY (ARRAY['NACIONAL'::text, 'ESTADUAL'::text, 'MUNICIPAL'::text]))`

**Índices**

- `CREATE UNIQUE INDEX feriado_pkey ON cadastro.feriado USING btree (data)`

### `cadastro.ferias`

Férias programadas e gozadas.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:138`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/entrega/servico.py` — `motivo_espera` (51–69).
- `servicos/a0/web/rh.py` — `tela_colaboradores` (278–298), `ficha` (302–328).
- `servicos/dados_ficticios/gerador.py` — `ferias` (304–399).
- `servicos/dados_ficticios/semear.py` — `módulo` (29).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_ferias` | `integer` | Não | Identidade BY DEFAULT | — |
| `id_colaborador` | `integer` | Não | — | — |
| `id_periodo` | `integer` | Sim | — | — |
| `inicio` | `date` | Não | — | — |
| `fim` | `date` | Não | — | — |
| `dias` | `smallint` | Não | — | — |
| `situacao` | `text` | Não | — | — |

**Restrições**

- `ferias_check` — `CHECK (fim >= inicio)`
- `ferias_dias_check` — `CHECK (dias > 0)`
- `ferias_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `ferias_id_periodo_fkey` — `FOREIGN KEY (id_periodo) REFERENCES cadastro.periodo_aquisitivo(id_periodo)`
- `ferias_pkey` — `PRIMARY KEY (id_ferias)`
- `ferias_situacao_check` — `CHECK (situacao = ANY (ARRAY['PROGRAMADA'::text, 'EM_GOZO'::text, 'CONCLUIDA'::text, 'CANCELADA'::text]))`

**Índices**

- `CREATE UNIQUE INDEX ferias_pkey ON cadastro.ferias USING btree (id_ferias)`
- `CREATE INDEX ferias_inicio_fim_idx ON cadastro.ferias USING btree (inicio, fim)`

### `cadastro.municipio`

Municípios usados nos cadastros (fictícios ou de referência).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:3`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/rh.py` — `ficha` (302–328).
- `servicos/dados_ficticios/gerador.py` — `estrutura` (111–171).
- `servicos/dados_ficticios/semear.py` — `módulo` (28).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_municipio` | `integer` | Não | Identidade BY DEFAULT | — |
| `nome` | `text` | Não | — | — |
| `uf` | `character(2)` | Não | — | — |
| `codigo_ibge` | `character(7)` | Sim | — | — |

**Restrições**

- `municipio_codigo_ibge_key` — `UNIQUE (codigo_ibge)`
- `municipio_nome_uf_key` — `UNIQUE (nome, uf)`
- `municipio_pkey` — `PRIMARY KEY (id_municipio)`

**Índices**

- `CREATE UNIQUE INDEX municipio_pkey ON cadastro.municipio USING btree (id_municipio)`
- `CREATE UNIQUE INDEX municipio_codigo_ibge_key ON cadastro.municipio USING btree (codigo_ibge)`
- `CREATE UNIQUE INDEX municipio_nome_uf_key ON cadastro.municipio USING btree (nome, uf)`

### `cadastro.parametro_sistema`

Parâmetros editáveis no painel do admin (grupo mínimo, bloqueio de login, prazos...).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:245`.

**Acesso efetivo por objeto** A0 **SIUD** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/parametros.py` — `módulo` (1), `_todos` (17–21).
- `servicos/a0/web/admin.py` — `salvar_parametro` (310–328).
- `servicos/dados_ficticios/configuracao_inicial.py` — `aplicar` (133–183).
- `servicos/dados_ficticios/semear.py` — `contagens` (122–125).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `chave` | `text` | Não | — | — |
| `valor` | `text` | Não | — | — |
| `tipo` | `text` | Não | — | — |
| `grupo` | `text` | Não | — | — |
| `descricao` | `text` | Não | — | — |
| `atualizado_em` | `timestamp with time zone` | Não | `now()` | — |
| `atualizado_por` | `text` | Sim | — | — |

**Restrições**

- `parametro_sistema_pkey` — `PRIMARY KEY (chave)`
- `parametro_sistema_tipo_check` — `CHECK (tipo = ANY (ARRAY['TEXTO'::text, 'INTEIRO'::text, 'DECIMAL'::text, 'BOOLEANO'::text]))`

**Índices**

- `CREATE UNIQUE INDEX parametro_sistema_pkey ON cadastro.parametro_sistema USING btree (chave)`

**Triggers de aplicação**

- `CREATE TRIGGER parametro_atualizado_em BEFORE UPDATE ON cadastro.parametro_sistema FOR EACH ROW EXECUTE FUNCTION tocar_atualizado_em()`

### `cadastro.periodo_aquisitivo`

Períodos aquisitivos de férias (12 meses) e o limite do período concessivo.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:124`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/rh.py` — `ficha` (302–328).
- `servicos/dados_ficticios/gerador.py` — `ferias` (304–399), `alertas` (729–802).
- `servicos/dados_ficticios/semear.py` — `módulo` (29).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_periodo` | `integer` | Não | Identidade BY DEFAULT | — |
| `id_colaborador` | `integer` | Não | — | — |
| `inicio` | `date` | Não | — | — |
| `fim` | `date` | Não | — | — |
| `limite_concessivo` | `date` | Não | — | Data até a qual as férias precisam ser gozadas (CLT art. 134). |
| `dias_direito` | `smallint` | Não | `30` | — |
| `dias_gozados` | `smallint` | Não | `0` | — |

**Restrições**

- `periodo_aquisitivo_check` — `CHECK (fim > inicio)`
- `periodo_aquisitivo_check1` — `CHECK (limite_concessivo > fim)`
- `periodo_aquisitivo_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `periodo_aquisitivo_id_colaborador_inicio_key` — `UNIQUE (id_colaborador, inicio)`
- `periodo_aquisitivo_pkey` — `PRIMARY KEY (id_periodo)`

**Índices**

- `CREATE UNIQUE INDEX periodo_aquisitivo_pkey ON cadastro.periodo_aquisitivo USING btree (id_periodo)`
- `CREATE UNIQUE INDEX periodo_aquisitivo_id_colaborador_inicio_key ON cadastro.periodo_aquisitivo USING btree (id_colaborador, inicio)`

### `cadastro.profissional_saude`

Lista de referência do RH: médicos e dentistas conhecidos. Atestado de profissional fora da lista gera divergência.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:258`.

**Acesso efetivo por objeto** A0 **SIUD** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/rh.py` — `módulo` (5), `tela_referencias` (139–144), `salvar_profissional` (148–163), `ativar_profissional` (167–171), `importar_csv` (200–221).
- `servicos/a0/web/rh_fila.py` — `módulo` (6), `_adicionar_a_lista` (72–94).
- `servicos/dados_ficticios/gerador.py` — `profissionais` (402–416).
- `servicos/dados_ficticios/semear.py` — `módulo` (32).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_profissional` | `integer` | Não | Identidade BY DEFAULT | — |
| `nome` | `text` | Não | — | — |
| `conselho` | `text` | Não | — | — |
| `numero` | `text` | Não | — | — |
| `uf` | `character(2)` | Não | — | — |
| `ativo` | `boolean` | Não | `true` | — |
| `incluido_por` | `text` | Não | `'carga'::text` | — |
| `incluido_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `profissional_saude_conselho_check` — `CHECK (conselho = ANY (ARRAY['CRM'::text, 'CRO'::text, 'OUTRO'::text]))`
- `profissional_saude_conselho_numero_uf_key` — `UNIQUE (conselho, numero, uf)`
- `profissional_saude_pkey` — `PRIMARY KEY (id_profissional)`

**Índices**

- `CREATE UNIQUE INDEX profissional_saude_pkey ON cadastro.profissional_saude USING btree (id_profissional)`
- `CREATE UNIQUE INDEX profissional_saude_conselho_numero_uf_key ON cadastro.profissional_saude USING btree (conselho, numero, uf)`

### `cadastro.registro_ponto`

Marcações de ponto (4 por dia útil). Ausência de linha = falta.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:111`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/dados_ficticios/semear.py` — `contagens` (122–125), `gerar_e_gravar` (128–140).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_registro` | `bigint` | Não | Identidade BY DEFAULT | — |
| `id_colaborador` | `integer` | Não | — | — |
| `data` | `date` | Não | — | — |
| `entrada` | `time without time zone` | Sim | — | — |
| `saida_almoco` | `time without time zone` | Sim | — | — |
| `volta_almoco` | `time without time zone` | Sim | — | — |
| `saida` | `time without time zone` | Sim | — | — |

**Restrições**

- `registro_ponto_id_colaborador_data_key` — `UNIQUE (id_colaborador, data)`
- `registro_ponto_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `registro_ponto_pkey` — `PRIMARY KEY (id_registro)`

**Índices**

- `CREATE UNIQUE INDEX registro_ponto_pkey ON cadastro.registro_ponto USING btree (id_registro)`
- `CREATE UNIQUE INDEX registro_ponto_id_colaborador_data_key ON cadastro.registro_ponto USING btree (id_colaborador, data)`
- `CREATE INDEX registro_ponto_data_idx ON cadastro.registro_ponto USING btree (data)`

### `cadastro.setor`

Setores; cada um tem um gestor (colaborador).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:29`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/admin.py` — `_usuarios` (34–46), `tela_usuarios` (50–52), `form_usuario` (91–97).
- `servicos/a0/web/dashboard.py` — `tela_dashboard` (170–190).
- `servicos/a0/web/funcionario.py` — `_colaborador` (39–42).
- `servicos/a0/web/rh.py` — `tela_casos` (55–68), `tela_alertas` (116–134), `tela_colaboradores` (278–298), `ficha` (302–328).
- `servicos/a0/web/rh_fila.py` — `_fila` (30–36), `_caso` (39–47).
- `servicos/dados_ficticios/gerador.py` — `estrutura` (111–171), `pessoas` (174–270), `usuarios` (273–301).
- `servicos/dados_ficticios/semear.py` — `módulo` (28), `indicadores` (88–119).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_setor` | `integer` | Não | Identidade BY DEFAULT | — |
| `id_area` | `integer` | Não | — | — |
| `nome` | `text` | Não | — | — |
| `id_gestor` | `integer` | Sim | — | Colaborador gestor do setor. |

**Restrições**

- `setor_id_area_fkey` — `FOREIGN KEY (id_area) REFERENCES cadastro.area(id_area)`
- `setor_id_gestor_fkey` — `FOREIGN KEY (id_gestor) REFERENCES cadastro.colaborador(id_colaborador) DEFERRABLE INITIALLY DEFERRED`
- `setor_nome_key` — `UNIQUE (nome)`
- `setor_pkey` — `PRIMARY KEY (id_setor)`

**Índices**

- `CREATE UNIQUE INDEX setor_pkey ON cadastro.setor USING btree (id_setor)`
- `CREATE UNIQUE INDEX setor_nome_key ON cadastro.setor USING btree (nome)`

### `cadastro.treinamento`

Treinamentos (NR-6, NR-10, NR-12, NR-35...). validade_meses nulo = não vence.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:192`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/rh.py` — `ficha` (302–328).
- `servicos/dados_ficticios/gerador.py` — `estrutura` (111–171).
- `servicos/dados_ficticios/semear.py` — `módulo` (30).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_treinamento` | `integer` | Não | Identidade BY DEFAULT | — |
| `nome` | `text` | Não | — | — |
| `nr` | `text` | Sim | — | — |
| `carga_horaria_h` | `smallint` | Não | — | — |
| `validade_meses` | `smallint` | Sim | — | — |

**Restrições**

- `treinamento_nome_key` — `UNIQUE (nome)`
- `treinamento_pkey` — `PRIMARY KEY (id_treinamento)`

**Índices**

- `CREATE UNIQUE INDEX treinamento_pkey ON cadastro.treinamento USING btree (id_treinamento)`
- `CREATE UNIQUE INDEX treinamento_nome_key ON cadastro.treinamento USING btree (nome)`

### `cadastro.usuario`

Usuários do frontend. Funcionários entram com a matrícula.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:81`.

**Acesso efetivo por objeto** A0 **SIUD** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/agendador/jobs.py` — `job_confirmacoes` (30–64).
- `servicos/a0/autenticacao/rotas.py` — `módulo` (3), `entrar` (43–77), `aceitar_privacidade` (97–102), `trocar_senha` (111–130).
- `servicos/a0/autenticacao/sessao.py` — `carregar` (27–43).
- `servicos/a0/casos/processador.py` — `_abrir_conversa_rh` (64–72), `tarefa_expirada` (244–261).
- `servicos/a0/entrega/servico.py` — `destinatarios` (28–38), `entregar_simples` (118–132), `enviar_email` (144–172).
- `servicos/a0/web/admin.py` — `módulo` (5), `_usuarios` (34–46), `_admins_ativos` (59–60), `criar_usuario` (64–87), `form_usuario` (91–97), `editar_usuario` (101–126), `desbloquear` (130–134), `redefinir_senha` (138–143).
- `servicos/a0/web/mensagens.py` — `_conversa` (36–42).
- `servicos/a0/web/rh_fila.py` — `_caixa` (136–142), `_conversa_rh` (145–152), `nova_rh` (217–229).
- `servicos/dados_ficticios/gerador.py` — `usuarios` (273–301).
- `servicos/dados_ficticios/semear.py` — `módulo` (29).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_usuario` | `integer` | Não | Identidade BY DEFAULT | — |
| `login` | `text` | Não | — | — |
| `nome_exibicao` | `text` | Não | — | — |
| `perfil` | `text` | Não | — | — |
| `id_colaborador` | `integer` | Sim | — | — |
| `senha_hash` | `text` | Não | — | Argon2id. |
| `ativo` | `boolean` | Não | `true` | — |
| `trocar_senha` | `boolean` | Não | `false` | Se verdadeiro, o usuário só vê a tela de troca de senha. |
| `aceitou_privacidade_em` | `timestamp with time zone` | Sim | — | — |
| `falhas_login` | `smallint` | Não | `0` | — |
| `bloqueado_ate` | `timestamp with time zone` | Sim | — | Bloqueio temporário após falhas seguidas de login. |
| `criado_em` | `timestamp with time zone` | Não | `now()` | — |
| `atualizado_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `usuario_check` — `CHECK (perfil <> 'COLABORADOR'::text OR id_colaborador IS NOT NULL)`
- `usuario_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `usuario_id_colaborador_key` — `UNIQUE (id_colaborador)`
- `usuario_login_key` — `UNIQUE (login)`
- `usuario_perfil_check` — `CHECK (perfil = ANY (ARRAY['COLABORADOR'::text, 'RH'::text, 'GESTOR'::text, 'TST'::text, 'AUDITOR'::text, 'ADMIN'::text]))`
- `usuario_pkey` — `PRIMARY KEY (id_usuario)`

**Índices**

- `CREATE UNIQUE INDEX usuario_pkey ON cadastro.usuario USING btree (id_usuario)`
- `CREATE UNIQUE INDEX usuario_login_key ON cadastro.usuario USING btree (login)`
- `CREATE UNIQUE INDEX usuario_id_colaborador_key ON cadastro.usuario USING btree (id_colaborador)`

**Triggers de aplicação**

- `CREATE TRIGGER usuario_atualizado_em BEFORE UPDATE ON cadastro.usuario FOR EACH ROW EXECUTE FUNCTION tocar_atualizado_em()`

### `cadastro.usuario_setor`

Setores que cada gestor enxerga.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:104`.

**Acesso efetivo por objeto** A0 **SIUD** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/autenticacao/sessao.py` — `carregar` (27–43).
- `servicos/a0/web/admin.py` — `_usuarios` (34–46), `criar_usuario` (64–87), `form_usuario` (91–97), `editar_usuario` (101–126).
- `servicos/dados_ficticios/gerador.py` — `usuarios` (273–301).
- `servicos/dados_ficticios/semear.py` — `módulo` (29).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_usuario` | `integer` | Não | — | — |
| `id_setor` | `integer` | Não | — | — |

**Restrições**

- `usuario_setor_id_setor_fkey` — `FOREIGN KEY (id_setor) REFERENCES cadastro.setor(id_setor)`
- `usuario_setor_id_usuario_fkey` — `FOREIGN KEY (id_usuario) REFERENCES cadastro.usuario(id_usuario) ON DELETE CASCADE`
- `usuario_setor_pkey` — `PRIMARY KEY (id_usuario, id_setor)`

**Índices**

- `CREATE UNIQUE INDEX usuario_setor_pkey ON cadastro.usuario_setor USING btree (id_usuario, id_setor)`

### `cadastro.vacinacao_colaborador`

Vacinas (campanhas da empresa).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0002_cadastro.sql:182`.

**Acesso efetivo por objeto** A0 **S** · A1 **S** · A2 **S** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/dados_ficticios/gerador.py` — `sst` (568–621).
- `servicos/dados_ficticios/semear.py` — `módulo` (30).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_vacinacao` | `integer` | Não | Identidade BY DEFAULT | — |
| `id_colaborador` | `integer` | Não | — | — |
| `vacina` | `text` | Não | — | — |
| `dose` | `text` | Não | — | — |
| `data_aplicacao` | `date` | Não | — | — |
| `data_proxima` | `date` | Sim | — | — |

**Restrições**

- `vacinacao_colaborador_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `vacinacao_colaborador_pkey` — `PRIMARY KEY (id_vacinacao)`

**Índices**

- `CREATE UNIQUE INDEX vacinacao_colaborador_pkey ON cadastro.vacinacao_colaborador USING btree (id_vacinacao)`


## Schema `afastamento`

Diagrama das chaves estrangeiras declaradas nas tabelas deste schema. As tabelas de destino externas aparecem pelo nome qualificado.

```mermaid
erDiagram
  cadastro__colaborador ||--o{ afastamento__atestado : "id_colaborador"
  cadastro__profissional_saude o|--o{ afastamento__atestado : "id_profissional"
  afastamento__atestado ||--o{ afastamento__atestado_arquivo : "id_atestado"
  afastamento__atestado ||--o{ afastamento__atestado_campo : "id_atestado"
  afastamento__atestado ||--o{ afastamento__atestado_divergencia : "id_atestado"
  afastamento__atestado ||--o| afastamento__baixa_fisica : "id_atestado"
```

### `afastamento.atestado`

Atestados e declarações. Sem CID nesta versão (nunca se pede doença).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0003_agentes.sql:5`.

**Acesso efetivo por objeto** A0 **S** · A1 **SIUD** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/entrega/servico.py` — `motivo_espera` (51–69).
- `servicos/a0/web/funcionario.py` — `módulo` (5), `tela_atestados` (206–220).
- `servicos/a0/web/rh.py` — `tela_colaboradores` (278–298), `ficha` (302–328).
- `servicos/dados_ficticios/gerador.py` — `novo_atestado` (444–469), `alertas` (729–802).
- `servicos/dados_ficticios/historico_a0.py` — `caso` (114–223).
- `servicos/dados_ficticios/semear.py` — `módulo` (33), `indicadores` (88–119).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_atestado` | `integer` | Não | Identidade BY DEFAULT | — |
| `id_colaborador` | `integer` | Não | — | — |
| `tipo` | `text` | Não | — | — |
| `data_emissao` | `date` | Não | — | — |
| `inicio` | `date` | Não | — | — |
| `fim` | `date` | Não | — | — |
| `dias` | `smallint` | Não | — | — |
| `id_profissional` | `integer` | Sim | — | — |
| `profissional_texto` | `text` | Sim | — | Profissional como escrito no documento (ex.: "Dra. Ana Lima CRM-SP 123456"). |
| `clinica_texto` | `text` | Sim | — | — |
| `origem_registro` | `text` | Não | — | — |
| `situacao_validacao` | `text` | Não | — | — |
| `prazo_entrega_original` | `date` | Sim | — | Até quando o original em papel deve ser entregue ao RH. |
| `criado_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `atestado_check` — `CHECK (fim >= inicio)`
- `atestado_check1` — `CHECK (dias = (fim - inicio + 1))`
- `atestado_dias_check` — `CHECK (dias > 0)`
- `atestado_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `atestado_id_profissional_fkey` — `FOREIGN KEY (id_profissional) REFERENCES cadastro.profissional_saude(id_profissional)`
- `atestado_origem_registro_check` — `CHECK (origem_registro = ANY (ARRAY['CHAT'::text, 'FORMULARIO'::text, 'CARGA'::text]))`
- `atestado_pkey` — `PRIMARY KEY (id_atestado)`
- `atestado_situacao_validacao_check` — `CHECK (situacao_validacao = ANY (ARRAY['VALIDADO_AUTOMATICO'::text, 'EM_VALIDACAO_RH'::text, 'VALIDADO_RH'::text, 'REJEITADO'::text, 'CORRECAO_PEDIDA'::text]))`
- `atestado_tipo_check` — `CHECK (tipo = ANY (ARRAY['ATESTADO_MEDICO'::text, 'ATESTADO_ODONTOLOGICO'::text, 'DECLARACAO_COMPARECIMENTO'::text, 'ACOMPANHAMENTO_FAMILIAR'::text]))`

**Índices**

- `CREATE UNIQUE INDEX atestado_pkey ON afastamento.atestado USING btree (id_atestado)`
- `CREATE INDEX atestado_id_colaborador_inicio_idx ON afastamento.atestado USING btree (id_colaborador, inicio)`
- `CREATE INDEX atestado_inicio_fim_idx ON afastamento.atestado USING btree (inicio, fim)`

### `afastamento.atestado_arquivo`

Imagem/PDF do atestado; sha256 único impede o mesmo arquivo duas vezes.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0003_agentes.sql:31`.

**Acesso efetivo por objeto** A0 **S** · A1 **SIUD** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/dados_ficticios/historico_a0.py` — `caso` (114–223).
- `servicos/dados_ficticios/semear.py` — `módulo` (33).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_atestado_arquivo` | `integer` | Não | Identidade BY DEFAULT | — |
| `id_atestado` | `integer` | Não | — | — |
| `caminho` | `text` | Não | — | — |
| `mime` | `text` | Não | — | — |
| `sha256` | `character(64)` | Não | — | — |

**Restrições**

- `atestado_arquivo_id_atestado_fkey` — `FOREIGN KEY (id_atestado) REFERENCES afastamento.atestado(id_atestado) ON DELETE CASCADE`
- `atestado_arquivo_pkey` — `PRIMARY KEY (id_atestado_arquivo)`
- `atestado_arquivo_sha256_key` — `UNIQUE (sha256)`

**Índices**

- `CREATE UNIQUE INDEX atestado_arquivo_pkey ON afastamento.atestado_arquivo USING btree (id_atestado_arquivo)`
- `CREATE UNIQUE INDEX atestado_arquivo_sha256_key ON afastamento.atestado_arquivo USING btree (sha256)`

### `afastamento.atestado_campo`

Valor lido do documento, valor confirmado pelo funcionário e confiança, por campo.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0003_agentes.sql:40`.

**Acesso efetivo por objeto** A0 **S** · A1 **SIUD** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/dados_ficticios/semear.py` — `módulo` (33).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_atestado_campo` | `integer` | Não | Identidade BY DEFAULT | — |
| `id_atestado` | `integer` | Não | — | — |
| `campo` | `text` | Não | — | — |
| `valor_lido` | `text` | Sim | — | — |
| `valor_confirmado` | `text` | Sim | — | — |
| `confianca` | `numeric(4,3)` | Sim | — | — |
| `origem` | `text` | Não | — | — |

**Restrições**

- `atestado_campo_confianca_check` — `CHECK (confianca >= 0::numeric AND confianca <= 1::numeric)`
- `atestado_campo_id_atestado_campo_key` — `UNIQUE (id_atestado, campo)`
- `atestado_campo_id_atestado_fkey` — `FOREIGN KEY (id_atestado) REFERENCES afastamento.atestado(id_atestado) ON DELETE CASCADE`
- `atestado_campo_origem_check` — `CHECK (origem = ANY (ARRAY['LEITURA'::text, 'FUNCIONARIO'::text, 'FORMULARIO'::text, 'RH'::text]))`
- `atestado_campo_pkey` — `PRIMARY KEY (id_atestado_campo)`

**Índices**

- `CREATE UNIQUE INDEX atestado_campo_pkey ON afastamento.atestado_campo USING btree (id_atestado_campo)`
- `CREATE UNIQUE INDEX atestado_campo_id_atestado_campo_key ON afastamento.atestado_campo USING btree (id_atestado, campo)`

### `afastamento.atestado_divergencia`

Divergências que levam o atestado à validação do RH.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0003_agentes.sql:52`.

**Acesso efetivo por objeto** A0 **S** · A1 **SIUD** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/dados_ficticios/gerador.py` — `novo_atestado` (444–469).
- `servicos/dados_ficticios/historico_a0.py` — `caso` (114–223).
- `servicos/dados_ficticios/semear.py` — `módulo` (33).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_divergencia` | `integer` | Não | Identidade BY DEFAULT | — |
| `id_atestado` | `integer` | Não | — | — |
| `tipo` | `text` | Não | — | — |
| `campo` | `text` | Sim | — | — |
| `valor_documento` | `text` | Sim | — | — |
| `valor_informado` | `text` | Sim | — | — |
| `resolvida_por` | `text` | Sim | — | — |
| `resolvida_em` | `timestamp with time zone` | Sim | — | — |

**Restrições**

- `atestado_divergencia_id_atestado_fkey` — `FOREIGN KEY (id_atestado) REFERENCES afastamento.atestado(id_atestado) ON DELETE CASCADE`
- `atestado_divergencia_pkey` — `PRIMARY KEY (id_divergencia)`
- `atestado_divergencia_tipo_check` — `CHECK (tipo = ANY (ARRAY['PROFISSIONAL_FORA_DA_LISTA'::text, 'CLINICA_DESCONHECIDA'::text, 'NOME_DIFERENTE'::text, 'VALOR_CONFIRMADO_DIFERE'::text, 'BAIXA_CONFIANCA_CORRIGIDA'::text, 'COLABORADOR_INATIVO'::text]))`

**Índices**

- `CREATE UNIQUE INDEX atestado_divergencia_pkey ON afastamento.atestado_divergencia USING btree (id_divergencia)`

### `afastamento.baixa_fisica`

Recebimento do original em papel pelo RH.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0003_agentes.sql:65`.

**Acesso efetivo por objeto** A0 **S** · A1 **SIUD** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/funcionario.py` — `tela_atestados` (206–220).
- `servicos/a0/web/rh.py` — `ficha` (302–328).
- `servicos/dados_ficticios/gerador.py` — `novo_atestado` (444–469).
- `servicos/dados_ficticios/semear.py` — `módulo` (34).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_atestado` | `integer` | Não | — | — |
| `recebido_em` | `timestamp with time zone` | Não | — | — |
| `recebido_por` | `text` | Não | — | — |

**Restrições**

- `baixa_fisica_id_atestado_fkey` — `FOREIGN KEY (id_atestado) REFERENCES afastamento.atestado(id_atestado) ON DELETE CASCADE`
- `baixa_fisica_pkey` — `PRIMARY KEY (id_atestado)`

**Índices**

- `CREATE UNIQUE INDEX baixa_fisica_pkey ON afastamento.baixa_fisica USING btree (id_atestado)`


## Schema `bem_estar`

Diagrama das chaves estrangeiras declaradas nas tabelas deste schema. As tabelas de destino externas aparecem pelo nome qualificado.

```mermaid
erDiagram
  cadastro__colaborador ||--o{ bem_estar__lembrete : "id_colaborador"
  bem_estar__tipo_pausa o|--o{ bem_estar__lembrete : "id_tipo_pausa"
  cadastro__colaborador ||--o| bem_estar__preferencia_pausa : "id_colaborador"
  cadastro__beneficio ||--o{ bem_estar__recomendacao_beneficio : "id_beneficio"
  cadastro__colaborador ||--o{ bem_estar__recomendacao_beneficio : "id_colaborador"
```

### `bem_estar.lembrete`

Lembretes de pausa gerados; chave_origem evita duplicar.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0003_agentes.sql:91`.

**Acesso efetivo por objeto** A0 **S** · A2 **SIUD** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/dados_ficticios/gerador.py` — `beneficios_bem_estar` (663–709).
- `servicos/dados_ficticios/semear.py` — `módulo` (35).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_lembrete` | `bigint` | Não | Identidade BY DEFAULT | — |
| `id_colaborador` | `integer` | Não | — | — |
| `id_tipo_pausa` | `integer` | Sim | — | — |
| `agendado_para` | `timestamp with time zone` | Não | — | — |
| `chave_origem` | `text` | Não | — | — |
| `texto` | `text` | Não | — | — |
| `criado_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `lembrete_chave_origem_key` — `UNIQUE (chave_origem)`
- `lembrete_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `lembrete_id_tipo_pausa_fkey` — `FOREIGN KEY (id_tipo_pausa) REFERENCES bem_estar.tipo_pausa(id_tipo_pausa)`
- `lembrete_pkey` — `PRIMARY KEY (id_lembrete)`

**Índices**

- `CREATE UNIQUE INDEX lembrete_pkey ON bem_estar.lembrete USING btree (id_lembrete)`
- `CREATE UNIQUE INDEX lembrete_chave_origem_key ON bem_estar.lembrete USING btree (chave_origem)`

### `bem_estar.preferencia_pausa`

Preferências de lembrete de pausa por colaborador.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0003_agentes.sql:82`.

**Acesso efetivo por objeto** A0 **S** · A2 **SIUD** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/dados_ficticios/gerador.py` — `beneficios_bem_estar` (663–709).
- `servicos/dados_ficticios/semear.py` — `módulo` (35).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_colaborador` | `integer` | Não | — | — |
| `ativo` | `boolean` | Não | `true` | — |
| `intervalo_min` | `smallint` | Não | `120` | — |
| `tipos` | `integer[]` | Não | `'{}'::integer[]` | — |
| `atualizado_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `preferencia_pausa_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `preferencia_pausa_pkey` — `PRIMARY KEY (id_colaborador)`

**Índices**

- `CREATE UNIQUE INDEX preferencia_pausa_pkey ON bem_estar.preferencia_pausa USING btree (id_colaborador)`

### `bem_estar.recomendacao_beneficio`

Sugestões mensais de benefícios (competência = 1º dia do mês).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0003_agentes.sql:102`.

**Acesso efetivo por objeto** A0 **S** · A2 **SIUD** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/dados_ficticios/gerador.py` — `beneficios_bem_estar` (663–709).
- `servicos/dados_ficticios/semear.py` — `módulo` (35).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_recomendacao` | `bigint` | Não | Identidade BY DEFAULT | — |
| `id_colaborador` | `integer` | Não | — | — |
| `id_beneficio` | `integer` | Não | — | — |
| `competencia` | `date` | Não | — | — |
| `posicao` | `smallint` | Não | — | — |
| `probabilidade` | `numeric(4,3)` | Não | — | — |
| `explicacao` | `text` | Não | — | — |
| `resposta` | `text` | Sim | — | — |
| `respondido_em` | `timestamp with time zone` | Sim | — | — |

**Restrições**

- `recomendacao_beneficio_competencia_check` — `CHECK (EXTRACT(day FROM competencia) = 1::numeric)`
- `recomendacao_beneficio_id_beneficio_fkey` — `FOREIGN KEY (id_beneficio) REFERENCES cadastro.beneficio(id_beneficio)`
- `recomendacao_beneficio_id_colaborador_competencia_posicao_key` — `UNIQUE (id_colaborador, competencia, posicao)`
- `recomendacao_beneficio_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `recomendacao_beneficio_pkey` — `PRIMARY KEY (id_recomendacao)`
- `recomendacao_beneficio_posicao_check` — `CHECK (posicao >= 1 AND posicao <= 5)`
- `recomendacao_beneficio_probabilidade_check` — `CHECK (probabilidade >= 0::numeric AND probabilidade <= 1::numeric)`
- `recomendacao_beneficio_resposta_check` — `CHECK (resposta = ANY (ARRAY['ACEITA'::text, 'RECUSADA'::text]))`

**Índices**

- `CREATE UNIQUE INDEX recomendacao_beneficio_pkey ON bem_estar.recomendacao_beneficio USING btree (id_recomendacao)`
- `CREATE UNIQUE INDEX recomendacao_beneficio_id_colaborador_competencia_posicao_key ON bem_estar.recomendacao_beneficio USING btree (id_colaborador, competencia, posicao)`

### `bem_estar.tipo_pausa`

Tipos de pausa (alongamento, hidratação, descanso visual...).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0003_agentes.sql:73`.

**Acesso efetivo por objeto** A0 **S** · A2 **SIUD** · A3 **S** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/dados_ficticios/gerador.py` — `beneficios_bem_estar` (663–709).
- `servicos/dados_ficticios/semear.py` — `módulo` (35).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_tipo_pausa` | `integer` | Não | Identidade BY DEFAULT | — |
| `nome` | `text` | Não | — | — |
| `descricao` | `text` | Não | — | — |
| `duracao_min` | `smallint` | Não | — | — |
| `intervalo_min` | `smallint` | Não | — | — |

**Restrições**

- `tipo_pausa_nome_key` — `UNIQUE (nome)`
- `tipo_pausa_pkey` — `PRIMARY KEY (id_tipo_pausa)`

**Índices**

- `CREATE UNIQUE INDEX tipo_pausa_pkey ON bem_estar.tipo_pausa USING btree (id_tipo_pausa)`
- `CREATE UNIQUE INDEX tipo_pausa_nome_key ON bem_estar.tipo_pausa USING btree (nome)`


## Schema `apoio`

Diagrama das chaves estrangeiras declaradas nas tabelas deste schema. As tabelas de destino externas aparecem pelo nome qualificado.

```mermaid
erDiagram
  cadastro__colaborador o|--o{ apoio__alerta : "id_colaborador"
  cadastro__setor o|--o{ apoio__alerta : "id_setor"
  apoio__alerta ||--o{ apoio__alerta_historico : "id_alerta"
  cadastro__colaborador ||--o{ apoio__aviso : "id_colaborador"
  cadastro__colaborador ||--o{ apoio__entrega_epi : "id_colaborador"
  cadastro__epi ||--o{ apoio__entrega_epi : "id_epi"
  cadastro__setor ||--o{ apoio__indicador_setor : "id_setor"
  cadastro__colaborador ||--o{ apoio__solicitacao_epi : "id_colaborador"
  cadastro__epi o|--o{ apoio__solicitacao_epi : "id_epi"
```

### `apoio.alerta`

Alertas das regras A3.1 (ponto no afastamento) a A3.7 (alerta sem resposta).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0003_agentes.sql:117`.

**Acesso efetivo por objeto** A0 **S** · A3 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/rh.py` — `módulo` (5), `inicio_rh` (36–50), `tela_alertas` (116–134).
- `servicos/dados_ficticios/gerador.py` — `alerta` (712–727), `alertas` (729–802).
- `servicos/dados_ficticios/semear.py` — `módulo` (36).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_alerta` | `integer` | Não | Identidade BY DEFAULT | — |
| `codigo` | `text` | Não | — | — |
| `escopo` | `text` | Não | — | — |
| `id_colaborador` | `integer` | Sim | — | — |
| `id_setor` | `integer` | Sim | — | — |
| `motivo` | `text` | Não | — | — |
| `metrica_nome` | `text` | Sim | — | — |
| `metrica_valor` | `numeric` | Sim | — | — |
| `metrica_esperado` | `numeric` | Sim | — | — |
| `prioridade` | `text` | Não | — | — |
| `destino` | `text` | Não | — | — |
| `status` | `text` | Não | `'ABERTO'::text` | — |
| `chave_dedup` | `text` | Não | — | Evita abrir o mesmo alerta duas vezes (ex.: "A3.5:atestado:123"). |
| `criado_em` | `timestamp with time zone` | Não | `now()` | — |
| `atualizado_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `alerta_chave_dedup_key` — `UNIQUE (chave_dedup)`
- `alerta_check` — `CHECK (escopo <> 'COLABORADOR'::text OR id_colaborador IS NOT NULL)`
- `alerta_check1` — `CHECK (escopo <> 'SETOR'::text OR id_setor IS NOT NULL)`
- `alerta_codigo_check` — `CHECK (codigo = ANY (ARRAY['A3.1'::text, 'A3.2'::text, 'A3.3'::text, 'A3.4'::text, 'A3.5'::text, 'A3.6'::text, 'A3.7'::text]))`
- `alerta_destino_check` — `CHECK (destino = ANY (ARRAY['RH'::text, 'SESMT'::text, 'GESTOR'::text, 'TST'::text]))`
- `alerta_escopo_check` — `CHECK (escopo = ANY (ARRAY['COLABORADOR'::text, 'SETOR'::text, 'EMPRESA'::text]))`
- `alerta_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `alerta_id_setor_fkey` — `FOREIGN KEY (id_setor) REFERENCES cadastro.setor(id_setor)`
- `alerta_pkey` — `PRIMARY KEY (id_alerta)`
- `alerta_prioridade_check` — `CHECK (prioridade = ANY (ARRAY['BAIXA'::text, 'MEDIA'::text, 'ALTA'::text, 'CRITICA'::text]))`
- `alerta_status_check` — `CHECK (status = ANY (ARRAY['ABERTO'::text, 'EM_ANALISE'::text, 'RESOLVIDO'::text, 'DESCARTADO'::text]))`

**Índices**

- `CREATE UNIQUE INDEX alerta_pkey ON apoio.alerta USING btree (id_alerta)`
- `CREATE UNIQUE INDEX alerta_chave_dedup_key ON apoio.alerta USING btree (chave_dedup)`
- `CREATE INDEX alerta_status_codigo_idx ON apoio.alerta USING btree (status, codigo)`

**Triggers de aplicação**

- `CREATE TRIGGER alerta_atualizado_em BEFORE UPDATE ON apoio.alerta FOR EACH ROW EXECUTE FUNCTION tocar_atualizado_em()`

### `apoio.alerta_historico`

Mudanças de status dos alertas. Só inserção.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0003_agentes.sql:142`.

**Acesso efetivo por objeto** A0 **S** · A3 **SI** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/rh.py` — `tela_alertas` (116–134).
- `servicos/dados_ficticios/gerador.py` — `alerta` (712–727).
- `servicos/dados_ficticios/semear.py` — `módulo` (36).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_alerta_historico` | `bigint` | Não | Identidade BY DEFAULT | — |
| `id_alerta` | `integer` | Não | — | — |
| `status_de` | `text` | Sim | — | — |
| `status_para` | `text` | Não | — | — |
| `quem` | `text` | Não | — | — |
| `observacao` | `text` | Sim | — | — |
| `ocorrido_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `alerta_historico_id_alerta_fkey` — `FOREIGN KEY (id_alerta) REFERENCES apoio.alerta(id_alerta)`
- `alerta_historico_pkey` — `PRIMARY KEY (id_alerta_historico)`

**Índices**

- `CREATE UNIQUE INDEX alerta_historico_pkey ON apoio.alerta_historico USING btree (id_alerta_historico)`

**Triggers de aplicação**

- `CREATE TRIGGER alerta_historico_so_insercao BEFORE DELETE OR UPDATE ON apoio.alerta_historico FOR EACH ROW EXECUTE FUNCTION somente_insercao()`

### `apoio.aviso`

Avisos antes do prazo (exame vencendo, troca de EPI, entrega do original...).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0003_agentes.sql:155`.

**Acesso efetivo por objeto** A0 **S** · A3 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/dados_ficticios/gerador.py` — `alertas` (729–802).
- `servicos/dados_ficticios/semear.py` — `módulo` (36).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_aviso` | `bigint` | Não | Identidade BY DEFAULT | — |
| `id_colaborador` | `integer` | Não | — | — |
| `tipo` | `text` | Não | — | — |
| `prazo` | `date` | Sim | — | — |
| `chave_dedup` | `text` | Não | — | — |
| `titulo` | `text` | Não | — | — |
| `texto` | `text` | Não | — | — |
| `criado_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `aviso_chave_dedup_key` — `UNIQUE (chave_dedup)`
- `aviso_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `aviso_pkey` — `PRIMARY KEY (id_aviso)`

**Índices**

- `CREATE UNIQUE INDEX aviso_pkey ON apoio.aviso USING btree (id_aviso)`
- `CREATE UNIQUE INDEX aviso_chave_dedup_key ON apoio.aviso USING btree (chave_dedup)`

### `apoio.entrega_epi`

Entregas de EPI com a troca prevista.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0003_agentes.sql:167`.

**Acesso efetivo por objeto** A0 **S** · A3 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/web/rh.py` — `ficha` (302–328).
- `servicos/dados_ficticios/gerador.py` — `epis` (623–660).
- `servicos/dados_ficticios/semear.py` — `módulo` (36).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_entrega_epi` | `bigint` | Não | Identidade BY DEFAULT | — |
| `id_colaborador` | `integer` | Não | — | — |
| `id_epi` | `integer` | Não | — | — |
| `data_entrega` | `date` | Não | — | — |
| `data_troca_prevista` | `date` | Não | — | — |
| `quantidade` | `smallint` | Não | `1` | — |

**Restrições**

- `entrega_epi_check` — `CHECK (data_troca_prevista > data_entrega)`
- `entrega_epi_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `entrega_epi_id_epi_fkey` — `FOREIGN KEY (id_epi) REFERENCES cadastro.epi(id_epi)`
- `entrega_epi_pkey` — `PRIMARY KEY (id_entrega_epi)`

**Índices**

- `CREATE UNIQUE INDEX entrega_epi_pkey ON apoio.entrega_epi USING btree (id_entrega_epi)`
- `CREATE INDEX entrega_epi_id_colaborador_id_epi_idx ON apoio.entrega_epi USING btree (id_colaborador, id_epi)`

### `apoio.indicador_setor`

Indicadores mensais por setor (calculados pelo A3; na carga, pelo seed).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0003_agentes.sql:191`.

**Acesso efetivo por objeto** A0 **S** · A3 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/dados_ficticios/semear.py` — `módulo` (36), `indicadores` (88–119), `gerar_e_gravar` (128–140).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_setor` | `integer` | Não | — | — |
| `competencia` | `date` | Não | — | — |
| `absenteismo_pct` | `numeric(5,2)` | Não | — | — |
| `atestados` | `integer` | Não | — | — |
| `dias_perdidos` | `integer` | Não | — | — |

**Restrições**

- `indicador_setor_competencia_check` — `CHECK (EXTRACT(day FROM competencia) = 1::numeric)`
- `indicador_setor_id_setor_fkey` — `FOREIGN KEY (id_setor) REFERENCES cadastro.setor(id_setor)`
- `indicador_setor_pkey` — `PRIMARY KEY (id_setor, competencia)`

**Índices**

- `CREATE UNIQUE INDEX indicador_setor_pkey ON apoio.indicador_setor USING btree (id_setor, competencia)`

### `apoio.solicitacao_epi`

Pedidos de troca de EPI (o A2 abre a partir de um relato no chat).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0003_agentes.sql:179`.

**Acesso efetivo por objeto** A0 **S** · A2 **SI** · A3 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/dados_ficticios/gerador.py` — `epis` (623–660), `alertas` (729–802).
- `servicos/dados_ficticios/semear.py` — `módulo` (36).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_solicitacao` | `integer` | Não | Identidade BY DEFAULT | — |
| `id_colaborador` | `integer` | Não | — | — |
| `id_epi` | `integer` | Sim | — | — |
| `motivo` | `text` | Não | — | — |
| `descricao` | `text` | Sim | — | — |
| `status` | `text` | Não | `'ABERTA'::text` | — |
| `aberta_em` | `timestamp with time zone` | Não | `now()` | — |
| `atendida_em` | `timestamp with time zone` | Sim | — | — |

**Restrições**

- `solicitacao_epi_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `solicitacao_epi_id_epi_fkey` — `FOREIGN KEY (id_epi) REFERENCES cadastro.epi(id_epi)`
- `solicitacao_epi_motivo_check` — `CHECK (motivo = ANY (ARRAY['AVARIA'::text, 'PERDA'::text, 'TAMANHO'::text, 'OUTRO'::text]))`
- `solicitacao_epi_pkey` — `PRIMARY KEY (id_solicitacao)`
- `solicitacao_epi_status_check` — `CHECK (status = ANY (ARRAY['ABERTA'::text, 'ATENDIDA'::text, 'CANCELADA'::text]))`

**Índices**

- `CREATE UNIQUE INDEX solicitacao_epi_pkey ON apoio.solicitacao_epi USING btree (id_solicitacao)`


## Schema `orquestracao`

Diagrama das chaves estrangeiras declaradas nas tabelas deste schema. As tabelas de destino externas aparecem pelo nome qualificado.

```mermaid
erDiagram
  cadastro__usuario o|--o{ orquestracao__arquivo : "enviado_por"
  orquestracao__tarefa_agente o|--o{ orquestracao__avaliacao_judge : "id_tarefa_agente"
  orquestracao__arquivo o|--o{ orquestracao__caso : "id_arquivo"
  cadastro__colaborador ||--o{ orquestracao__caso : "id_colaborador"
  orquestracao__conversa o|--o{ orquestracao__caso : "id_conversa"
  orquestracao__caso ||--o{ orquestracao__caso_transicao : "id_caso"
  cadastro__usuario ||--o{ orquestracao__conversa : "id_usuario"
  orquestracao__caso o|--o{ orquestracao__conversa_humana : "id_caso"
  cadastro__usuario ||--o{ orquestracao__conversa_humana : "id_solicitante"
  orquestracao__caso o|--o{ orquestracao__decisao : "id_caso"
  cadastro__usuario ||--o{ orquestracao__entrega : "destinatario"
  orquestracao__caso o|--o{ orquestracao__entrega : "id_caso"
  cadastro__usuario o|--o{ orquestracao__log_acesso : "id_usuario"
  orquestracao__caso o|--o{ orquestracao__mensagem : "id_caso"
  orquestracao__conversa ||--o{ orquestracao__mensagem : "id_conversa"
  cadastro__usuario o|--o{ orquestracao__mensagem_humana : "id_autor"
  orquestracao__conversa_humana ||--o{ orquestracao__mensagem_humana : "id_conversa_humana"
  cadastro__usuario ||--o{ orquestracao__sessao : "id_usuario"
  orquestracao__caso o|--o{ orquestracao__tarefa_agente : "id_caso"
  cadastro__usuario ||--o{ orquestracao__verificacao_contato : "id_usuario"
```

### `orquestracao.arquivo`

Anexos recebidos pelo A0 (volume "arquivos"). Agentes baixam por link temporário.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0004_orquestracao.sql:4`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/api/agentes.py` — `baixar_arquivo` (65–74).
- `servicos/a0/arquivos.py` — `módulo` (1), `salvar` (23–40), `servir` (43–53).
- `servicos/a0/grafo/conversa.py` — `abrir_ou_carregar_caso` (180–214).
- `servicos/a0/web/funcionario.py` — `chat_arquivo` (138–144).
- `servicos/a0/web/rh_fila.py` — `_caso` (39–47).
- `servicos/dados_ficticios/historico_a0.py` — `caso` (114–223).
- `servicos/dados_ficticios/semear.py` — `módulo` (37).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_arquivo` | `integer` | Não | Identidade BY DEFAULT | — |
| `caminho` | `text` | Não | — | Caminho relativo à PASTA_ARQUIVOS. |
| `nome_original` | `text` | Não | — | — |
| `mime` | `text` | Não | — | — |
| `tamanho` | `integer` | Não | — | — |
| `sha256` | `character(64)` | Não | — | — |
| `enviado_por` | `integer` | Sim | — | — |
| `enviado_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `arquivo_enviado_por_fkey` — `FOREIGN KEY (enviado_por) REFERENCES cadastro.usuario(id_usuario)`
- `arquivo_pkey` — `PRIMARY KEY (id_arquivo)`
- `arquivo_tamanho_check` — `CHECK (tamanho > 0)`

**Índices**

- `CREATE UNIQUE INDEX arquivo_pkey ON orquestracao.arquivo USING btree (id_arquivo)`
- `CREATE INDEX arquivo_sha256_idx ON orquestracao.arquivo USING btree (sha256)`

### `orquestracao.avaliacao_judge`

Reservada para o Judge (fora desta fase).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0004_orquestracao.sql:227`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

O cruzamento estático não encontrou referência Python pelo nome qualificado. O uso pode ocorrer por SQL indireto ou em serviços futuros.

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_avaliacao` | `bigint` | Não | Identidade BY DEFAULT | — |
| `id_tarefa_agente` | `bigint` | Sim | — | — |
| `criterio` | `text` | Não | — | — |
| `nota` | `numeric(4,2)` | Sim | — | — |
| `comentario` | `text` | Sim | — | — |
| `modelo` | `text` | Sim | — | — |
| `criado_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `avaliacao_judge_id_tarefa_agente_fkey` — `FOREIGN KEY (id_tarefa_agente) REFERENCES orquestracao.tarefa_agente(id_tarefa_agente)`
- `avaliacao_judge_pkey` — `PRIMARY KEY (id_avaliacao)`

**Índices**

- `CREATE UNIQUE INDEX avaliacao_judge_pkey ON orquestracao.avaliacao_judge USING btree (id_avaliacao)`

### `orquestracao.caso`

Casos de atestado conduzidos pelo A0. Estado segue a máquina da seção 10.5.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0004_orquestracao.sql:31`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/agendador/jobs.py` — `job_confirmacoes` (30–64).
- `servicos/a0/casos/estados.py` — `mover` (45–59), `abrir` (62–73).
- `servicos/a0/casos/processador.py` — `módulo` (11), `caso` (32–33), `_atualizar_caso` (36–60), `_registrar_baixa` (195–201).
- `servicos/a0/chat_rh/servico.py` — `_propor_acao` (100–125).
- `servicos/a0/grafo/conversa.py` — `responder_a0` (125–177), `abrir_ou_carregar_caso` (180–214).
- `servicos/a0/web/funcionario.py` — `tela_inicio` (46–55), `_ctx_chat` (70–77), `chat_arquivo` (138–144), `registrar_ausencia` (154–201), `tela_atestados` (206–220).
- `servicos/a0/web/rh.py` — `módulo` (5), `inicio_rh` (36–50), `tela_casos` (55–68), `ficha` (302–328).
- `servicos/a0/web/rh_fila.py` — `módulo` (6), `_fila` (30–36), `_caso` (39–47), `anexo` (62–69), `decidir` (98–128).
- `servicos/a0/web/visual.py` — `contadores` (116–125).
- `servicos/dados_ficticios/historico_a0.py` — `caso` (114–223).
- `servicos/dados_ficticios/semear.py` — `módulo` (37).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_caso` | `integer` | Não | Identidade BY DEFAULT | — |
| `id_colaborador` | `integer` | Não | — | — |
| `tipo` | `text` | Não | `'ATESTADO'::text` | — |
| `origem` | `text` | Não | — | — |
| `estado` | `text` | Não | `'NOVO'::text` | — |
| `registro_inicial` | `jsonb` | Não | `'{}'::jsonb` | O que o A0 preencheu ao abrir o caso (vai em toda TAREFA do caso). |
| `dados_atestado` | `jsonb` | Sim | — | Último atestado devolvido pelo A1 (lido ou confirmado). |
| `divergencias` | `jsonb` | Não | `'[]'::jsonb` | Últimas divergências devolvidas pelo A1 (lista de objetos). |
| `situacao_validacao` | `text` | Sim | — | — |
| `id_atestado` | `integer` | Sim | — | Número do atestado informado pelo A1 (fictício enquanto o A1 é simulado; sem FK). |
| `id_arquivo` | `integer` | Sim | — | — |
| `id_conversa` | `integer` | Sim | — | — |
| `motivo_decisao_rh` | `text` | Sim | — | — |
| `aberto_em` | `timestamp with time zone` | Não | `now()` | — |
| `atualizado_em` | `timestamp with time zone` | Não | `now()` | — |
| `encerrado_em` | `timestamp with time zone` | Sim | — | — |

**Restrições**

- `caso_estado_check` — `CHECK (estado = ANY (ARRAY['NOVO'::text, 'RECEBIDO'::text, 'VALIDADO'::text, 'EM_VALIDACAO_RH'::text, 'SEM_PENDENCIAS'::text, 'DIVERGENCIA'::text, 'ESCALADO'::text, 'EM_ACOMPANHAMENTO'::text, 'ENCERRADO'::text]))`
- `caso_id_arquivo_fkey` — `FOREIGN KEY (id_arquivo) REFERENCES orquestracao.arquivo(id_arquivo)`
- `caso_id_colaborador_fkey` — `FOREIGN KEY (id_colaborador) REFERENCES cadastro.colaborador(id_colaborador)`
- `caso_id_conversa_fkey` — `FOREIGN KEY (id_conversa) REFERENCES orquestracao.conversa(id_conversa)`
- `caso_origem_check` — `CHECK (origem = ANY (ARRAY['CHAT'::text, 'FORMULARIO'::text]))`
- `caso_pkey` — `PRIMARY KEY (id_caso)`
- `caso_situacao_validacao_check` — `CHECK (situacao_validacao = ANY (ARRAY['VALIDADO_AUTOMATICO'::text, 'EM_VALIDACAO_RH'::text, 'VALIDADO_RH'::text, 'REJEITADO'::text, 'CORRECAO_PEDIDA'::text]))`
- `caso_tipo_check` — `CHECK (tipo = 'ATESTADO'::text)`

**Índices**

- `CREATE UNIQUE INDEX caso_pkey ON orquestracao.caso USING btree (id_caso)`
- `CREATE INDEX caso_estado_idx ON orquestracao.caso USING btree (estado)`
- `CREATE INDEX caso_id_colaborador_idx ON orquestracao.caso USING btree (id_colaborador)`

**Triggers de aplicação**

- `CREATE TRIGGER caso_atualizado_em BEFORE UPDATE ON orquestracao.caso FOR EACH ROW EXECUTE FUNCTION tocar_atualizado_em()`

### `orquestracao.caso_transicao`

Linha do tempo do caso. Só inserção. aceita=false registra transição proibida recusada.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0004_orquestracao.sql:61`.

**Acesso efetivo por objeto** A0 **SI** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/agendador/jobs.py` — `job_confirmacoes` (30–64).
- `servicos/a0/casos/estados.py` — `módulo` (4), `mover` (45–59), `abrir` (62–73).
- `servicos/a0/web/funcionario.py` — `tela_atestados` (206–220).
- `servicos/a0/web/rh_fila.py` — `_fila` (30–36), `_caso` (39–47).
- `servicos/dados_ficticios/historico_a0.py` — `trans` (232–239).
- `servicos/dados_ficticios/semear.py` — `módulo` (37).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_transicao` | `bigint` | Não | Identidade BY DEFAULT | — |
| `id_caso` | `integer` | Não | — | — |
| `de` | `text` | Sim | — | — |
| `para` | `text` | Não | — | — |
| `quem_moveu` | `text` | Não | — | — |
| `motivo` | `text` | Sim | — | — |
| `usou_llm` | `boolean` | Não | `false` | — |
| `aceita` | `boolean` | Não | `true` | — |
| `ocorrido_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `caso_transicao_id_caso_fkey` — `FOREIGN KEY (id_caso) REFERENCES orquestracao.caso(id_caso)`
- `caso_transicao_pkey` — `PRIMARY KEY (id_transicao)`
- `caso_transicao_quem_moveu_check` — `CHECK (quem_moveu = ANY (ARRAY['A0'::text, 'A1'::text, 'A2'::text, 'A3'::text, 'RH'::text, 'AGENDADOR'::text]))`

**Índices**

- `CREATE UNIQUE INDEX caso_transicao_pkey ON orquestracao.caso_transicao USING btree (id_transicao)`
- `CREATE INDEX caso_transicao_id_caso_ocorrido_em_idx ON orquestracao.caso_transicao USING btree (id_caso, ocorrido_em)`

**Triggers de aplicação**

- `CREATE TRIGGER caso_transicao_so_insercao BEFORE DELETE OR UPDATE ON orquestracao.caso_transicao FOR EACH ROW EXECUTE FUNCTION somente_insercao()`

### `orquestracao.conversa`

Conversas do chat com o SinergIA (funcionário ou chat de dados do RH).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0004_orquestracao.sql:18`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/chat_rh/servico.py` — `módulo` (5), `executar` (150–186).
- `servicos/a0/grafo/conversa.py` — `módulo` (9).
- `servicos/a0/grafo/mensagens.py` — `módulo` (1), `conversa_ativa` (16–19), `nova_conversa` (22–29), `por_thread` (32–33), `publicar` (36–44).
- `servicos/a0/web/funcionario.py` — `módulo` (4).
- `servicos/dados_ficticios/historico_a0.py` — `caso` (114–223).
- `servicos/dados_ficticios/semear.py` — `módulo` (37).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_conversa` | `integer` | Não | Identidade BY DEFAULT | — |
| `tipo` | `text` | Não | — | — |
| `id_usuario` | `integer` | Não | — | — |
| `thread_id` | `text` | Não | — | thread_id do checkpoint do LangGraph. |
| `titulo` | `text` | Sim | — | — |
| `ativa` | `boolean` | Não | `true` | — |
| `criada_em` | `timestamp with time zone` | Não | `now()` | — |
| `atualizada_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `conversa_id_usuario_fkey` — `FOREIGN KEY (id_usuario) REFERENCES cadastro.usuario(id_usuario)`
- `conversa_pkey` — `PRIMARY KEY (id_conversa)`
- `conversa_thread_id_key` — `UNIQUE (thread_id)`
- `conversa_tipo_check` — `CHECK (tipo = ANY (ARRAY['FUNCIONARIO'::text, 'RH'::text]))`

**Índices**

- `CREATE UNIQUE INDEX conversa_pkey ON orquestracao.conversa USING btree (id_conversa)`
- `CREATE UNIQUE INDEX conversa_thread_id_key ON orquestracao.conversa USING btree (thread_id)`

### `orquestracao.conversa_humana`

Caixa de mensagens do RH com funcionários, gestores, TST e auditor.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0004_orquestracao.sql:160`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/casos/processador.py` — `_abrir_conversa_rh` (64–72).
- `servicos/a0/chat_rh/servico.py` — `_propor_acao` (100–125), `executar` (150–186).
- `servicos/a0/grafo/conversa.py` — `responder_a0` (125–177).
- `servicos/a0/web/funcionario.py` — `pedir_ao_rh` (300–307).
- `servicos/a0/web/mensagens.py` — `_conversas` (29–33), `_conversa` (36–42), `tela_mensagens` (46–51), `ver_conversa` (71–74), `responder` (78–87), `nova` (91–102).
- `servicos/a0/web/rh.py` — `inicio_rh` (36–50).
- `servicos/a0/web/rh_fila.py` — `_caixa` (136–142), `_conversa_rh` (145–152), `ver_conversa_rh` (171–173), `responder_rh` (192–207), `fechar_rh` (211–213), `nova_rh` (217–229).
- `servicos/a0/web/visual.py` — `contadores` (116–125).
- `servicos/dados_ficticios/historico_a0.py` — `caixa_rh` (353–396).
- `servicos/dados_ficticios/semear.py` — `módulo` (38).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_conversa_humana` | `integer` | Não | Identidade BY DEFAULT | — |
| `id_solicitante` | `integer` | Não | — | A pessoa do outro lado (o RH é a equipe toda). |
| `assunto` | `text` | Não | — | — |
| `prioridade` | `text` | Não | `'NORMAL'::text` | — |
| `status` | `text` | Não | `'ABERTA'::text` | — |
| `origem` | `text` | Não | `'PESSOA'::text` | SENSIVEL = aberta automaticamente por mensagem sensível no chat. |
| `id_caso` | `integer` | Sim | — | — |
| `lida_rh` | `boolean` | Não | `false` | — |
| `lida_solicitante` | `boolean` | Não | `true` | — |
| `criada_em` | `timestamp with time zone` | Não | `now()` | — |
| `atualizada_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `conversa_humana_id_caso_fkey` — `FOREIGN KEY (id_caso) REFERENCES orquestracao.caso(id_caso)`
- `conversa_humana_id_solicitante_fkey` — `FOREIGN KEY (id_solicitante) REFERENCES cadastro.usuario(id_usuario)`
- `conversa_humana_origem_check` — `CHECK (origem = ANY (ARRAY['PESSOA'::text, 'SENSIVEL'::text, 'SISTEMA'::text, 'RH'::text]))`
- `conversa_humana_pkey` — `PRIMARY KEY (id_conversa_humana)`
- `conversa_humana_prioridade_check` — `CHECK (prioridade = ANY (ARRAY['NORMAL'::text, 'ALTA'::text]))`
- `conversa_humana_status_check` — `CHECK (status = ANY (ARRAY['ABERTA'::text, 'RESPONDIDA'::text, 'FECHADA'::text]))`

**Índices**

- `CREATE UNIQUE INDEX conversa_humana_pkey ON orquestracao.conversa_humana USING btree (id_conversa_humana)`
- `CREATE INDEX conversa_humana_status_prioridade_idx ON orquestracao.conversa_humana USING btree (status, prioridade)`

### `orquestracao.decisao`

Decisões tomadas nas exceções (classificação, divergência de ponto, sensível), com justificativa.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0004_orquestracao.sql:117`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/casos/processador.py` — `regras_de_entrada` (91–109).
- `servicos/a0/web/rh.py` — `_caso_completo` (71–78).
- `servicos/dados_ficticios/historico_a0.py` — `percorrer` (225–323).
- `servicos/dados_ficticios/semear.py` — `módulo` (38).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_decisao` | `bigint` | Não | Identidade BY DEFAULT | — |
| `id_caso` | `integer` | Sim | — | — |
| `tipo` | `text` | Não | — | — |
| `entrada` | `jsonb` | Sim | — | — |
| `resultado` | `text` | Não | — | — |
| `justificativa` | `text` | Sim | — | — |
| `modelo` | `text` | Sim | — | — |
| `usou_llm` | `boolean` | Não | — | — |
| `criado_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `decisao_id_caso_fkey` — `FOREIGN KEY (id_caso) REFERENCES orquestracao.caso(id_caso)`
- `decisao_pkey` — `PRIMARY KEY (id_decisao)`

**Índices**

- `CREATE UNIQUE INDEX decisao_pkey ON orquestracao.decisao USING btree (id_decisao)`

### `orquestracao.entrega`

Cada mensagem entregue a uma pessoa, por canal (painel ou e-mail).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0004_orquestracao.sql:130`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/agendador/jobs.py` — `módulo` (3).
- `servicos/a0/entrega/servico.py` — `módulo` (1), `enfileirar` (72–109), `entregar_simples` (118–132), `enviar_email` (144–172), `entregar_pendentes` (175–184), `marcar_lida` (187–191).
- `servicos/a0/web/admin_agentes.py` — `verificar_saude` (155–181).
- `servicos/a0/web/funcionario.py` — `tela_inicio` (46–55).
- `servicos/a0/web/mensagens.py` — `módulo` (4), `_avisos` (23–26), `ver_aviso` (60–67).
- `servicos/a0/web/rh.py` — `inicio_rh` (36–50).
- `servicos/a0/web/visual.py` — `contadores` (116–125).
- `servicos/dados_ficticios/historico_a0.py` — `entregar` (85–102), `entregas_avulsas` (398–422).
- `servicos/dados_ficticios/semear.py` — `módulo` (38).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_entrega` | `bigint` | Não | Identidade BY DEFAULT | — |
| `destinatario` | `integer` | Não | — | — |
| `canal` | `text` | Não | — | — |
| `tipo` | `text` | Não | `'mensagem'::text` | — |
| `titulo` | `text` | Não | — | — |
| `texto` | `text` | Não | — | — |
| `status` | `text` | Não | `'ENFILEIRADA'::text` | — |
| `motivo_espera` | `text` | Sim | — | Por que ainda não saiu: fora da jornada, afastado, férias... |
| `tentativas` | `smallint` | Não | `0` | — |
| `agendar_para` | `timestamp with time zone` | Não | `now()` | — |
| `enviada_em` | `timestamp with time zone` | Sim | — | — |
| `entregue_em` | `timestamp with time zone` | Sim | — | — |
| `lida_em` | `timestamp with time zone` | Sim | — | — |
| `id_saida_origem` | `text` | Sim | — | "<id_mensagem do RESULTADO>:<índice da saída>" — impede entrega duplicada. |
| `id_caso` | `integer` | Sim | — | — |
| `obrigatoria` | `boolean` | Não | `false` | Protocolo do atestado, prazos legais: sempre aparece no painel. |
| `sensivel` | `boolean` | Não | `false` | — |
| `autor` | `text` | Não | `'A0'::text` | — |
| `erro` | `text` | Sim | — | — |
| `criada_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `entrega_canal_check` — `CHECK (canal = ANY (ARRAY['PAINEL'::text, 'EMAIL'::text]))`
- `entrega_destinatario_fkey` — `FOREIGN KEY (destinatario) REFERENCES cadastro.usuario(id_usuario)`
- `entrega_id_caso_fkey` — `FOREIGN KEY (id_caso) REFERENCES orquestracao.caso(id_caso)`
- `entrega_id_saida_origem_canal_destinatario_key` — `UNIQUE (id_saida_origem, canal, destinatario)`
- `entrega_pkey` — `PRIMARY KEY (id_entrega)`
- `entrega_status_check` — `CHECK (status = ANY (ARRAY['ENFILEIRADA'::text, 'ENVIADA'::text, 'ENTREGUE'::text, 'LIDA'::text, 'ERRO'::text]))`
- `entrega_tipo_check` — `CHECK (tipo = ANY (ARRAY['mensagem'::text, 'lembrete'::text, 'aviso'::text, 'alerta'::text]))`

**Índices**

- `CREATE UNIQUE INDEX entrega_pkey ON orquestracao.entrega USING btree (id_entrega)`
- `CREATE UNIQUE INDEX entrega_id_saida_origem_canal_destinatario_key ON orquestracao.entrega USING btree (id_saida_origem, canal, destinatario)`
- `CREATE INDEX entrega_destinatario_canal_status_idx ON orquestracao.entrega USING btree (destinatario, canal, status)`
- `CREATE INDEX entrega_status_agendar_para_idx ON orquestracao.entrega USING btree (status, agendar_para)`

### `orquestracao.log_acesso`

Login ok/falha/bloqueio, abertura de documento de saúde, ações humanas. Só inserção.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0004_orquestracao.sql:213`.

**Acesso efetivo por objeto** A0 **SI** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/auditoria.py` — `módulo` (1), `acesso` (13–17).
- `servicos/a0/web/admin.py` — `tela_historico` (377–383).
- `servicos/dados_ficticios/historico_a0.py` — `acessos` (424–433).
- `servicos/dados_ficticios/semear.py` — `módulo` (39).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_log` | `bigint` | Não | Identidade BY DEFAULT | — |
| `id_usuario` | `integer` | Sim | — | — |
| `login` | `text` | Sim | — | — |
| `evento` | `text` | Não | — | — |
| `detalhe` | `jsonb` | Sim | — | — |
| `ip` | `text` | Sim | — | — |
| `ocorrido_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `log_acesso_id_usuario_fkey` — `FOREIGN KEY (id_usuario) REFERENCES cadastro.usuario(id_usuario)`
- `log_acesso_pkey` — `PRIMARY KEY (id_log)`

**Índices**

- `CREATE UNIQUE INDEX log_acesso_pkey ON orquestracao.log_acesso USING btree (id_log)`
- `CREATE INDEX log_acesso_ocorrido_em_idx ON orquestracao.log_acesso USING btree (ocorrido_em DESC)`

**Triggers de aplicação**

- `CREATE TRIGGER log_acesso_so_insercao BEFORE DELETE OR UPDATE ON orquestracao.log_acesso FOR EACH ROW EXECUTE FUNCTION somente_insercao()`

### `orquestracao.mensagem`

Mensagens do chat. conteudo já sem CPF e senha.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0004_orquestracao.sql:77`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/chat_rh/servico.py` — `executar` (150–186).
- `servicos/a0/grafo/conversa.py` — `enfileirar_entrega` (301–308).
- `servicos/a0/grafo/mensagens.py` — `módulo` (1), `publicar` (36–44), `concluir_espera` (47–51), `ultimas` (54–56).
- `servicos/dados_ficticios/historico_a0.py` — `msg` (329–333).
- `servicos/dados_ficticios/semear.py` — `módulo` (37).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_mensagem` | `bigint` | Não | Identidade BY DEFAULT | — |
| `id_conversa` | `integer` | Não | — | — |
| `autor` | `text` | Não | — | — |
| `tipo` | `text` | Não | `'TEXTO'::text` | — |
| `conteudo` | `text` | Não | — | — |
| `dados` | `jsonb` | Sim | — | Extras da mensagem: botões, campos lidos, tabela, anexo. |
| `rastro` | `jsonb` | Sim | — | Agentes chamados, ação, tempo, modo, status (mostrado no "rastro"). |
| `id_caso` | `integer` | Sim | — | — |
| `criada_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `mensagem_autor_check` — `CHECK (autor = ANY (ARRAY['PESSOA'::text, 'A0'::text, 'A1'::text, 'A2'::text, 'A3'::text]))`
- `mensagem_id_caso_fkey` — `FOREIGN KEY (id_caso) REFERENCES orquestracao.caso(id_caso)`
- `mensagem_id_conversa_fkey` — `FOREIGN KEY (id_conversa) REFERENCES orquestracao.conversa(id_conversa) ON DELETE CASCADE`
- `mensagem_pkey` — `PRIMARY KEY (id_mensagem)`
- `mensagem_tipo_check` — `CHECK (tipo = ANY (ARRAY['TEXTO'::text, 'ANEXO'::text, 'BOTOES'::text, 'CAMPOS'::text, 'TABELA'::text, 'AGUARDANDO'::text, 'SISTEMA'::text]))`

**Índices**

- `CREATE UNIQUE INDEX mensagem_pkey ON orquestracao.mensagem USING btree (id_mensagem)`
- `CREATE INDEX mensagem_id_conversa_id_mensagem_idx ON orquestracao.mensagem USING btree (id_conversa, id_mensagem)`

### `orquestracao.mensagem_humana`

Mensagens das conversas da caixa do RH.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0004_orquestracao.sql:178`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/casos/processador.py` — `_abrir_conversa_rh` (64–72).
- `servicos/a0/grafo/conversa.py` — `responder_a0` (125–177).
- `servicos/a0/web/funcionario.py` — `pedir_ao_rh` (300–307).
- `servicos/a0/web/mensagens.py` — `_conversas` (29–33), `_conversa` (36–42), `responder` (78–87), `nova` (91–102).
- `servicos/a0/web/rh_fila.py` — `_caixa` (136–142), `_conversa_rh` (145–152), `responder_rh` (192–207), `nova_rh` (217–229).
- `servicos/dados_ficticios/historico_a0.py` — `caixa_rh` (353–396).
- `servicos/dados_ficticios/semear.py` — `módulo` (39).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_mensagem_humana` | `bigint` | Não | Identidade BY DEFAULT | — |
| `id_conversa_humana` | `integer` | Não | — | — |
| `id_autor` | `integer` | Sim | — | Nulo quando a mensagem é do sistema (ex.: trecho do chat que abriu a conversa). |
| `do_rh` | `boolean` | Não | — | — |
| `texto` | `text` | Não | — | — |
| `criada_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `mensagem_humana_id_autor_fkey` — `FOREIGN KEY (id_autor) REFERENCES cadastro.usuario(id_usuario)`
- `mensagem_humana_id_conversa_humana_fkey` — `FOREIGN KEY (id_conversa_humana) REFERENCES orquestracao.conversa_humana(id_conversa_humana) ON DELETE CASCADE`
- `mensagem_humana_pkey` — `PRIMARY KEY (id_mensagem_humana)`

**Índices**

- `CREATE UNIQUE INDEX mensagem_humana_pkey ON orquestracao.mensagem_humana USING btree (id_mensagem_humana)`

### `orquestracao.sessao`

Sessões do frontend. id_sessao = sha256 do valor do cookie (o cookie nunca é gravado).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0004_orquestracao.sql:201`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/agendador/jobs.py` — `job_limpeza` (90–93).
- `servicos/a0/autenticacao/rotas.py` — `módulo` (3).
- `servicos/a0/autenticacao/sessao.py` — `módulo` (1), `criar` (17–24), `carregar` (27–43), `encerrar` (46–48), `encerrar_do_usuario` (51–52).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_sessao` | `text` | Não | — | — |
| `id_usuario` | `integer` | Não | — | — |
| `csrf` | `text` | Não | — | — |
| `criada_em` | `timestamp with time zone` | Não | `now()` | — |
| `expira_em` | `timestamp with time zone` | Não | — | — |
| `ultimo_acesso` | `timestamp with time zone` | Não | `now()` | — |
| `ip` | `text` | Sim | — | — |
| `agente_usuario` | `text` | Sim | — | — |

**Restrições**

- `sessao_id_usuario_fkey` — `FOREIGN KEY (id_usuario) REFERENCES cadastro.usuario(id_usuario) ON DELETE CASCADE`
- `sessao_pkey` — `PRIMARY KEY (id_sessao)`

**Índices**

- `CREATE UNIQUE INDEX sessao_pkey ON orquestracao.sessao USING btree (id_sessao)`

### `orquestracao.tarefa_agente`

Monitor de tráfego: cada TAREFA enviada e o RESULTADO que voltou.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0004_orquestracao.sql:93`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/agentes/cliente.py` — `módulo` (5), `_registrar` (45–49), `_atualizar` (52–56).
- `servicos/a0/agentes/resultados.py` — `receber` (26–57), `expirar_vencidas` (60–69).
- `servicos/a0/casos/processador.py` — `tarefa` (28–29), `aplicar` (113–164).
- `servicos/a0/web/admin_agentes.py` — `_consulta_trafego` (108–126), `tela_trafego` (130–137), `detalhe_trafego` (147–151), `verificar_saude` (155–181).
- `servicos/a0/web/funcionario.py` — `tela_atestados` (206–220).
- `servicos/a0/web/rh.py` — `inicio_rh` (36–50), `_caso_completo` (71–78).
- `servicos/a0/web/rh_fila.py` — `_fila` (30–36).
- `servicos/dados_ficticios/historico_a0.py` — `tarefa` (57–78).
- `servicos/dados_ficticios/semear.py` — `módulo` (38).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_tarefa_agente` | `bigint` | Não | Identidade BY DEFAULT | — |
| `id_mensagem` | `uuid` | Não | — | — |
| `acao` | `text` | Não | — | — |
| `destino` | `text` | Não | — | — |
| `id_caso` | `integer` | Sim | — | — |
| `thread_id` | `text` | Sim | — | — |
| `modo` | `text` | Sim | — | — |
| `status` | `text` | Não | — | — |
| `tarefa` | `jsonb` | Não | — | — |
| `resultado` | `jsonb` | Sim | — | — |
| `enviada_em` | `timestamp with time zone` | Não | `now()` | — |
| `respondida_em` | `timestamp with time zone` | Sim | — | — |
| `duracao_ms` | `integer` | Sim | — | — |
| `erro` | `text` | Sim | — | — |
| `aplicada_em` | `timestamp with time zone` | Sim | — | Quando o A0 aplicou o resultado (idempotência do resultado assíncrono). |
| `expira_em` | `timestamp with time zone` | Sim | — | — |

**Restrições**

- `tarefa_agente_destino_check` — `CHECK (destino = ANY (ARRAY['A1'::text, 'A2'::text, 'A3'::text]))`
- `tarefa_agente_id_caso_fkey` — `FOREIGN KEY (id_caso) REFERENCES orquestracao.caso(id_caso)`
- `tarefa_agente_id_mensagem_key` — `UNIQUE (id_mensagem)`
- `tarefa_agente_modo_check` — `CHECK (modo = ANY (ARRAY['SINCRONO'::text, 'ASSINCRONO'::text]))`
- `tarefa_agente_pkey` — `PRIMARY KEY (id_tarefa_agente)`
- `tarefa_agente_status_check` — `CHECK (status = ANY (ARRAY['ENVIADA'::text, 'AGUARDANDO'::text, 'RESPONDIDA'::text, 'ERRO'::text, 'EXPIRADA'::text]))`

**Índices**

- `CREATE UNIQUE INDEX tarefa_agente_pkey ON orquestracao.tarefa_agente USING btree (id_tarefa_agente)`
- `CREATE UNIQUE INDEX tarefa_agente_id_mensagem_key ON orquestracao.tarefa_agente USING btree (id_mensagem)`
- `CREATE INDEX tarefa_agente_enviada_em_idx ON orquestracao.tarefa_agente USING btree (enviada_em DESC)`
- `CREATE INDEX tarefa_agente_status_idx ON orquestracao.tarefa_agente USING btree (status)`
- `CREATE INDEX tarefa_agente_id_caso_idx ON orquestracao.tarefa_agente USING btree (id_caso)`

### `orquestracao.verificacao_contato`

Código de 6 dígitos para confirmar e-mail novo (expira em 30 min).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0004_orquestracao.sql:189`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/agendador/jobs.py` — `job_limpeza` (90–93).
- `servicos/a0/web/funcionario.py` — `_ctx_dados` (224–228), `pedir_troca_email` (251–266), `confirmar_email` (270–296).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_verificacao` | `integer` | Não | Identidade BY DEFAULT | — |
| `id_usuario` | `integer` | Não | — | — |
| `email_novo` | `text` | Não | — | — |
| `codigo_hash` | `text` | Não | — | — |
| `expira_em` | `timestamp with time zone` | Não | — | — |
| `tentativas` | `smallint` | Não | `0` | — |
| `confirmado_em` | `timestamp with time zone` | Sim | — | — |
| `criado_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `verificacao_contato_id_usuario_fkey` — `FOREIGN KEY (id_usuario) REFERENCES cadastro.usuario(id_usuario)`
- `verificacao_contato_pkey` — `PRIMARY KEY (id_verificacao)`

**Índices**

- `CREATE UNIQUE INDEX verificacao_contato_pkey ON orquestracao.verificacao_contato USING btree (id_verificacao)`


## Schema `configuracao`

### `configuracao.agente`

Cadastro dos agentes A1, A2, A3 (conexão, token cifrado, cartão, sinal de vida).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0005_configuracao.sql:26`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/agentes/cadastro.py` — `módulo` (3), `registrar` (37–64), `agente_do_token` (67–75), `sinal` (78–83), `aprovar` (86–92), `desativar` (95–98), `reativar` (101–104), `editar` (111–117), `token` (131–132).
- `servicos/a0/agentes/cliente.py` — `módulo` (5).
- `servicos/a0/api/agentes.py` — `receber_resultado` (43–56).
- `servicos/a0/web/admin_agentes.py` — `módulo` (3).
- `servicos/dados_ficticios/configuracao_inicial.py` — `aplicar` (133–183).
- `servicos/dados_ficticios/semear.py` — `contagens` (122–125).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `agente` | `text` | Não | — | — |
| `nome` | `text` | Não | — | — |
| `situacao` | `text` | Não | `'AGUARDANDO_APROVACAO'::text` | — |
| `modo` | `text` | Não | `'DOCKER_LOCAL'::text` | — |
| `esquema` | `text` | Não | `'http'::text` | — |
| `host` | `text` | Sim | — | — |
| `porta` | `integer` | Sim | — | — |
| `protocolo` | `text` | Não | `'REST'::text` | — |
| `token_cifrado` | `text` | Sim | — | Token Bearer do agente, cifrado com Fernet (CHAVE_MESTRA). |
| `verificar_certificado` | `boolean` | Não | `true` | — |
| `caminho_certificado` | `text` | Sim | — | — |
| `tempo_limite_s` | `integer` | Não | `60` | — |
| `tempo_limite_assincrono_min` | `integer` | Não | `120` | — |
| `tentativas` | `smallint` | Não | `2` | Repetições em erro de rede (mesmo id_mensagem). |
| `cartao` | `jsonb` | Sim | — | — |
| `versao_agente` | `text` | Sim | — | — |
| `ultimo_sinal` | `timestamp with time zone` | Sim | — | — |
| `cadastrado_em` | `timestamp with time zone` | Sim | — | — |
| `aprovado_por` | `text` | Sim | — | — |
| `aprovado_em` | `timestamp with time zone` | Sim | — | — |

**Restrições**

- `agente_agente_check` — `CHECK (agente = ANY (ARRAY['A1'::text, 'A2'::text, 'A3'::text]))`
- `agente_esquema_check` — `CHECK (esquema = ANY (ARRAY['http'::text, 'https'::text]))`
- `agente_modo_check` — `CHECK (modo = ANY (ARRAY['DOCKER_LOCAL'::text, 'REDE'::text]))`
- `agente_pkey` — `PRIMARY KEY (agente)`
- `agente_porta_check` — `CHECK (porta >= 1 AND porta <= 65535)`
- `agente_protocolo_check` — `CHECK (protocolo = 'REST'::text)`
- `agente_situacao_check` — `CHECK (situacao = ANY (ARRAY['AGUARDANDO_APROVACAO'::text, 'APROVADO'::text, 'DESATIVADO'::text]))`

**Índices**

- `CREATE UNIQUE INDEX agente_pkey ON configuracao.agente USING btree (agente)`

### `configuracao.assunto`

Assuntos do roteamento e do menu do funcionário (editáveis pelo admin; fixos não podem ser apagados).

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0005_configuracao.sql:3`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/roteamento/assuntos.py` — `módulo` (1), `recarregar` (28–33).
- `servicos/a0/web/admin.py` — `módulo` (6), `form_assunto` (163–167), `salvar_assunto` (177–204), `mover_assunto` (208–220), `excluir_assunto` (224–231).
- `servicos/dados_ficticios/configuracao_inicial.py` — `módulo` (4), `aplicar` (133–183).
- `servicos/dados_ficticios/semear.py` — `contagens` (122–125).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_assunto` | `integer` | Não | Identidade BY DEFAULT | — |
| `nome` | `text` | Não | — | — |
| `palavras_chave` | `text[]` | Não | `'{}'::text[]` | — |
| `descricao` | `text` | Não | — | — |
| `exemplos` | `text[]` | Não | `'{}'::text[]` | — |
| `agente_destino` | `text` | Sim | — | A1/A2/A3 = agente; RH = caixa do RH; A0 = o próprio A0 responde. |
| `acao_destino` | `text` | Sim | — | — |
| `intencao` | `text` | Sim | — | Intenção enviada ao agente (ex.: F2 para o A2) ou código interno (SENSIVEL, RH, FORA_ESCOPO, ATESTADO). |
| `ordem` | `smallint` | Não | `100` | — |
| `prioridade` | `text` | Não | `'NORMAL'::text` | — |
| `ativo` | `boolean` | Não | `true` | — |
| `fixo` | `boolean` | Não | `false` | — |
| `versao` | `integer` | Não | `1` | — |
| `atualizado_por` | `text` | Sim | — | — |
| `atualizado_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `assunto_agente_destino_check` — `CHECK (agente_destino = ANY (ARRAY['A1'::text, 'A2'::text, 'A3'::text, 'RH'::text, 'A0'::text]))`
- `assunto_nome_key` — `UNIQUE (nome)`
- `assunto_pkey` — `PRIMARY KEY (id_assunto)`
- `assunto_prioridade_check` — `CHECK (prioridade = ANY (ARRAY['NORMAL'::text, 'ALTA'::text]))`

**Índices**

- `CREATE UNIQUE INDEX assunto_pkey ON configuracao.assunto USING btree (id_assunto)`
- `CREATE UNIQUE INDEX assunto_nome_key ON configuracao.assunto USING btree (nome)`

**Triggers de aplicação**

- `CREATE TRIGGER assunto_atualizado_em BEFORE UPDATE ON configuracao.assunto FOR EACH ROW EXECUTE FUNCTION tocar_atualizado_em()`

### `configuracao.codigo_registro`

Códigos de registro dos agentes (guardado só o sha256). agente nulo = qualquer.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0005_configuracao.sql:59`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/agentes/cadastro.py` — `módulo` (3), `_codigo_valido` (31–34), `registrar` (37–64), `gerar_codigo` (120–128).
- `servicos/dados_ficticios/configuracao_inicial.py` — `aplicar` (133–183).
- `servicos/dados_ficticios/semear.py` — `contagens` (122–125).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_codigo` | `integer` | Não | Identidade BY DEFAULT | — |
| `codigo_hash` | `text` | Não | — | — |
| `agente` | `text` | Sim | — | — |
| `reutilizavel` | `boolean` | Não | `false` | O código de desenvolvimento vale para os três agentes e várias vezes. |
| `expira_em` | `timestamp with time zone` | Sim | — | — |
| `usado_em` | `timestamp with time zone` | Sim | — | — |
| `usado_por` | `text` | Sim | — | — |
| `criado_por` | `text` | Não | — | — |
| `criado_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `codigo_registro_agente_check` — `CHECK (agente = ANY (ARRAY['A1'::text, 'A2'::text, 'A3'::text]))`
- `codigo_registro_codigo_hash_key` — `UNIQUE (codigo_hash)`
- `codigo_registro_pkey` — `PRIMARY KEY (id_codigo)`

**Índices**

- `CREATE UNIQUE INDEX codigo_registro_pkey ON configuracao.codigo_registro USING btree (id_codigo)`
- `CREATE UNIQUE INDEX codigo_registro_codigo_hash_key ON configuracao.codigo_registro USING btree (codigo_hash)`

### `configuracao.historico`

Quem mudou o quê e quando (segredos mascarados). Só inserção.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0005_configuracao.sql:112`.

**Acesso efetivo por objeto** A0 **SI** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/auditoria.py` — `módulo` (1), `historico` (20–25).
- `servicos/a0/web/admin.py` — `módulo` (4), `tela_historico` (377–383).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_historico` | `bigint` | Não | Identidade BY DEFAULT | — |
| `quem` | `text` | Não | — | — |
| `objeto` | `text` | Não | — | — |
| `chave` | `text` | Sim | — | — |
| `acao` | `text` | Não | — | — |
| `antes` | `jsonb` | Sim | — | — |
| `depois` | `jsonb` | Sim | — | — |
| `ocorrido_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `historico_pkey` — `PRIMARY KEY (id_historico)`

**Índices**

- `CREATE UNIQUE INDEX historico_pkey ON configuracao.historico USING btree (id_historico)`
- `CREATE INDEX historico_ocorrido_em_idx ON configuracao.historico USING btree (ocorrido_em DESC)`

**Triggers de aplicação**

- `CREATE TRIGGER historico_so_insercao BEFORE DELETE OR UPDATE ON configuracao.historico FOR EACH ROW EXECUTE FUNCTION somente_insercao()`

### `configuracao.integracao`

Integrações externas: LLM (Groq) e SMTP (Mailpit). Chave cifrada.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0005_configuracao.sql:73`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/entrega/email.py` — `módulo` (1), `config_smtp` (14–18).
- `servicos/a0/llm.py` — `módulo` (10), `config` (56–65), `testar_conexao` (143–163).
- `servicos/a0/web/admin.py` — `tela_integracoes` (243–251), `salvar_groq` (255–269), `salvar_smtp` (279–286), `testar_smtp` (290–299).
- `servicos/dados_ficticios/configuracao_inicial.py` — `aplicar` (133–183).
- `servicos/dados_ficticios/semear.py` — `contagens` (122–125).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `id_integracao` | `integer` | Não | Identidade BY DEFAULT | — |
| `nome` | `text` | Não | — | — |
| `tipo` | `text` | Não | — | — |
| `url_base` | `text` | Sim | — | — |
| `chave_cifrada` | `text` | Sim | — | — |
| `parametros` | `jsonb` | Não | `'{}'::jsonb` | LLM: modelo_rapido, modelo_principal, tempo_limite_s. SMTP: host, porta, remetente. |
| `ativo` | `boolean` | Não | `true` | — |
| `testado_em` | `timestamp with time zone` | Sim | — | — |
| `resultado_teste` | `text` | Sim | — | — |

**Restrições**

- `integracao_nome_key` — `UNIQUE (nome)`
- `integracao_pkey` — `PRIMARY KEY (id_integracao)`
- `integracao_tipo_check` — `CHECK (tipo = ANY (ARRAY['LLM'::text, 'SMTP'::text]))`

**Índices**

- `CREATE UNIQUE INDEX integracao_pkey ON configuracao.integracao USING btree (id_integracao)`
- `CREATE UNIQUE INDEX integracao_nome_key ON configuracao.integracao USING btree (nome)`

### `configuracao.job`

Jobs do agendador. CRON = "min hora dia mes dia_semana"; INTERVALO = minutos.

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0005_configuracao.sql:100`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/agendador/agenda.py` — `módulo` (1), `executar` (30–47), `reprogramar` (50–61).
- `servicos/a0/agendador/jobs.py` — `módulo` (1).
- `servicos/a0/web/admin.py` — `_jobs` (332–338), `salvar_job` (347–362).
- `servicos/dados_ficticios/configuracao_inicial.py` — `aplicar` (133–183).
- `servicos/dados_ficticios/semear.py` — `contagens` (122–125).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `nome` | `text` | Não | — | — |
| `descricao` | `text` | Não | — | — |
| `tipo` | `text` | Não | — | — |
| `agendamento` | `text` | Não | — | — |
| `chama_agente` | `boolean` | Não | `false` | — |
| `ativo` | `boolean` | Não | `true` | — |
| `ultima_execucao` | `timestamp with time zone` | Sim | — | — |
| `ultimo_resultado` | `text` | Sim | — | — |

**Restrições**

- `job_pkey` — `PRIMARY KEY (nome)`
- `job_tipo_check` — `CHECK (tipo = ANY (ARRAY['CRON'::text, 'INTERVALO'::text]))`

**Índices**

- `CREATE UNIQUE INDEX job_pkey ON configuracao.job USING btree (nome)`

### `configuracao.modelo_mensagem`

Textos de avisos e e-mails editados pelo RH. Variáveis: {nome}, {data}, {numero}, {prazo}...

Tabela. Dono observado: `admin`.
 Origem: `db/migracoes/0005_configuracao.sql:87`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/modelos_mensagem.py` — `módulo` (1), `texto` (10–15).
- `servicos/a0/web/rh.py` — `módulo` (6), `tela_modelos` (230–232), `editar_modelo` (236–240), `salvar_modelo` (257–273).
- `servicos/dados_ficticios/configuracao_inicial.py` — `aplicar` (133–183).
- `servicos/dados_ficticios/semear.py` — `contagens` (122–125).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `codigo` | `text` | Não | — | — |
| `titulo` | `text` | Não | — | — |
| `texto` | `text` | Não | — | — |
| `descricao` | `text` | Sim | — | — |
| `ativo` | `boolean` | Não | `true` | — |
| `atualizado_por` | `text` | Sim | — | — |
| `atualizado_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `modelo_mensagem_pkey` — `PRIMARY KEY (codigo)`

**Índices**

- `CREATE UNIQUE INDEX modelo_mensagem_pkey ON configuracao.modelo_mensagem USING btree (codigo)`

**Triggers de aplicação**

- `CREATE TRIGGER modelo_mensagem_atualizado_em BEFORE UPDATE ON configuracao.modelo_mensagem FOR EACH ROW EXECUTE FUNCTION tocar_atualizado_em()`

### `configuracao.vw_agente`

Agentes com a coluna calculada online.

Visão. Dono observado: `admin`.
 Origem: `db/migracoes/0005_configuracao.sql:54`.

**Acesso efetivo por objeto** A0 **SIUD** · Carga **SIUD** · Manutenção **SIUDT**.

**Referências Python**

- `servicos/a0/agentes/cadastro.py` — `listar` (23–24), `obter` (27–28).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `agente` | `text` | Sim | — | — |
| `nome` | `text` | Sim | — | — |
| `situacao` | `text` | Sim | — | — |
| `modo` | `text` | Sim | — | — |
| `esquema` | `text` | Sim | — | — |
| `host` | `text` | Sim | — | — |
| `porta` | `integer` | Sim | — | — |
| `protocolo` | `text` | Sim | — | — |
| `token_cifrado` | `text` | Sim | — | — |
| `verificar_certificado` | `boolean` | Sim | — | — |
| `caminho_certificado` | `text` | Sim | — | — |
| `tempo_limite_s` | `integer` | Sim | — | — |
| `tempo_limite_assincrono_min` | `integer` | Sim | — | — |
| `tentativas` | `smallint` | Sim | — | — |
| `cartao` | `jsonb` | Sim | — | — |
| `versao_agente` | `text` | Sim | — | — |
| `ultimo_sinal` | `timestamp with time zone` | Sim | — | — |
| `cadastrado_em` | `timestamp with time zone` | Sim | — | — |
| `aprovado_por` | `text` | Sim | — | — |
| `aprovado_em` | `timestamp with time zone` | Sim | — | — |
| `online` | `boolean` | Sim | — | — |

**Definição da visão**

```sql
SELECT agente,
    nome,
    situacao,
    modo,
    esquema,
    host,
    porta,
    protocolo,
    token_cifrado,
    verificar_certificado,
    caminho_certificado,
    tempo_limite_s,
    tempo_limite_assincrono_min,
    tentativas,
    cartao,
    versao_agente,
    ultimo_sinal,
    cadastrado_em,
    aprovado_por,
    aprovado_em,
    ultimo_sinal IS NOT NULL AND ultimo_sinal > (now() - '00:02:30'::interval) AS online
   FROM configuracao.agente a;
```


## Schema `relatorio`

### `relatorio.vw_absenteismo_mensal`

Absenteísmo (% de dias úteis perdidos por atestado) nos últimos 18 meses, por empresa, área e setor.

Visão. Dono observado: `admin`.
 Origem: `db/migracoes/0006_relatorio.sql:63`.

**Acesso efetivo por objeto** A0 **S** · A3 **S** · Manutenção **S** · RH **S**.

**Referências Python**

- `servicos/a0/web/dashboard.py` — `dados_aba` (82–166).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `nivel` | `text` | Sim | — | — |
| `competencia` | `date` | Sim | — | — |
| `id_area` | `integer` | Sim | — | — |
| `area` | `text` | Sim | — | — |
| `id_setor` | `integer` | Sim | — | — |
| `setor` | `text` | Sim | — | — |
| `colaboradores` | `bigint` | Sim | — | — |
| `dias_uteis` | `integer` | Sim | — | — |
| `dias_perdidos` | `numeric` | Sim | — | — |
| `absenteismo_pct` | `numeric` | Sim | — | — |
| `atestados` | `bigint` | Sim | — | — |
| `atestados_exib` | `text` | Sim | — | — |

**Definição da visão**

```sql
WITH meses AS (
         SELECT generate_series(date_trunc('month'::text, hoje_sistema()::timestamp with time zone) - '1 year 5 mons'::interval, date_trunc('month'::text, hoje_sistema()::timestamp with time zone), '1 mon'::interval)::date AS competencia
        ), mes AS (
         SELECT meses.competencia,
            (meses.competencia + '1 mon -1 days'::interval)::date AS fim_mes,
            relatorio.dias_uteis(meses.competencia, (meses.competencia + '1 mon -1 days'::interval)::date) AS dias_uteis
           FROM meses
        ), quadro AS (
         SELECT m.competencia,
            c.id_colaborador,
            c.id_setor
           FROM mes m
             JOIN cadastro.colaborador c ON c.data_admissao <= m.fim_mes AND (c.data_desligamento IS NULL OR c.data_desligamento >= m.competencia)
        ), perdidos AS (
         SELECT date_trunc('month'::text, d.d)::date AS competencia,
            t.id_colaborador,
            count(*) AS dias,
            count(DISTINCT t.id_atestado) AS atestados
           FROM afastamento.atestado t
             CROSS JOIN LATERAL generate_series(t.inicio::timestamp with time zone, t.fim::timestamp with time zone, '1 day'::interval) d(d)
          WHERE t.situacao_validacao <> 'REJEITADO'::text AND EXTRACT(isodow FROM d.d) < 6::numeric AND NOT (EXISTS ( SELECT 1
                   FROM cadastro.feriado f
                  WHERE f.data = d.d::date))
          GROUP BY (date_trunc('month'::text, d.d)::date), t.id_colaborador
        ), bruto AS (
         SELECT
                CASE
                    WHEN GROUPING(s.id_setor) = 0 THEN 'SETOR'::text
                    WHEN GROUPING(a.id_area) = 0 THEN 'AREA'::text
                    ELSE 'EMPRESA'::text
                END AS nivel,
            q.competencia,
            a.id_area,
            a.nome AS area,
            s.id_setor,
            s.nome AS setor,
            count(DISTINCT q.id_colaborador) AS colaboradores,
            max(m.dias_uteis) AS dias_uteis,
            COALESCE(sum(p.dias), 0::numeric) AS dias_perdidos,
            COALESCE(sum(p.atestados), 0::numeric) AS atestados
           FROM quadro q
             JOIN mes m USING (competencia)
             JOIN cadastro.setor s ON s.id_setor = q.id_setor
             JOIN cadastro.area a ON a.id_area = s.id_area
             LEFT JOIN perdidos p ON p.competencia = q.competencia AND p.id_colaborador = q.id_colaborador
          GROUP BY GROUPING SETS ((q.competencia), (q.competencia, a.id_area, a.nome), (q.competencia, a.id_area, a.nome, s.id_setor, s.nome))
        )
 SELECT nivel,
    competencia,
    id_area,
    area,
    id_setor,
    setor,
    relatorio.protege(colaboradores::numeric) AS colaboradores,
    dias_uteis,
        CASE
            WHEN relatorio.protege(colaboradores::numeric) IS NULL THEN NULL::numeric
            ELSE dias_perdidos
        END AS dias_perdidos,
        CASE
            WHEN relatorio.protege(colaboradores::numeric) IS NULL OR (colaboradores * dias_uteis) = 0 THEN NULL::numeric
            ELSE round(100.0 * dias_perdidos / (colaboradores * dias_uteis)::numeric, 2)
        END AS absenteismo_pct,
    relatorio.protege(atestados) AS atestados,
    relatorio.exibe(atestados) AS atestados_exib
   FROM bruto;
```

### `relatorio.vw_alertas_abertos`

Alertas abertos ou em análise por regra (A3.x), prioridade e destino.

Visão. Dono observado: `admin`.
 Origem: `db/migracoes/0006_relatorio.sql:148`.

**Acesso efetivo por objeto** A0 **S** · A3 **S** · Manutenção **S** · RH **S**.

Visão disponível para consultas do dashboard ou dos papéis de relatório, conforme o privilégio acima.

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `nivel` | `text` | Sim | — | — |
| `codigo` | `text` | Sim | — | — |
| `prioridade` | `text` | Sim | — | — |
| `destino` | `text` | Sim | — | — |
| `id_area` | `integer` | Sim | — | — |
| `area` | `text` | Sim | — | — |
| `id_setor` | `integer` | Sim | — | — |
| `setor` | `text` | Sim | — | — |
| `total` | `bigint` | Sim | — | — |
| `total_exib` | `text` | Sim | — | — |
| `mais_antigo` | `timestamp with time zone` | Sim | — | — |

**Definição da visão**

```sql
WITH base AS (
         SELECT al.id_alerta,
            al.codigo,
            al.escopo,
            al.id_colaborador,
            al.id_setor,
            al.motivo,
            al.metrica_nome,
            al.metrica_valor,
            al.metrica_esperado,
            al.prioridade,
            al.destino,
            al.status,
            al.chave_dedup,
            al.criado_em,
            al.atualizado_em,
            COALESCE(al.id_setor, c.id_setor) AS setor_ref
           FROM apoio.alerta al
             LEFT JOIN cadastro.colaborador c USING (id_colaborador)
          WHERE al.status = ANY (ARRAY['ABERTO'::text, 'EM_ANALISE'::text])
        ), bruto AS (
         SELECT
                CASE
                    WHEN GROUPING(s.id_setor) = 0 THEN 'SETOR'::text
                    WHEN GROUPING(a.id_area) = 0 THEN 'AREA'::text
                    ELSE 'EMPRESA'::text
                END AS nivel,
            b.codigo,
            b.prioridade,
            b.destino,
            a.id_area,
            a.nome AS area,
            s.id_setor,
            s.nome AS setor,
            count(*) AS total,
            min(b.criado_em) AS mais_antigo
           FROM base b
             LEFT JOIN cadastro.setor s ON s.id_setor = b.setor_ref
             LEFT JOIN cadastro.area a ON a.id_area = s.id_area
          GROUP BY GROUPING SETS ((b.codigo, b.prioridade, b.destino), (b.codigo, b.prioridade, b.destino, a.id_area, a.nome), (b.codigo, b.prioridade, b.destino, a.id_area, a.nome, s.id_setor, s.nome))
        )
 SELECT nivel,
    codigo,
    prioridade,
    destino,
    id_area,
    area,
    id_setor,
    setor,
    relatorio.protege(total::numeric) AS total,
    relatorio.exibe(total::numeric) AS total_exib,
    mais_antigo
   FROM bruto;
```

### `relatorio.vw_alertas_resumo`

Total de alertas abertos ou em análise por empresa, área e setor.

Visão. Dono observado: `admin`.
 Origem: `db/migracoes/0007_relatorio_resumo_alertas.sql:4`.

**Acesso efetivo por objeto** A0 **S** · A3 **S** · Manutenção **S** · RH **S**.

**Referências Python**

- `servicos/a0/web/dashboard.py` — `dados_aba` (82–166).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `nivel` | `text` | Sim | — | — |
| `id_area` | `integer` | Sim | — | — |
| `area` | `text` | Sim | — | — |
| `id_setor` | `integer` | Sim | — | — |
| `setor` | `text` | Sim | — | — |
| `total` | `bigint` | Sim | — | — |
| `total_exib` | `text` | Sim | — | — |

**Definição da visão**

```sql
WITH base AS (
         SELECT al.id_alerta,
            COALESCE(al.id_setor, c.id_setor) AS setor_ref
           FROM apoio.alerta al
             LEFT JOIN cadastro.colaborador c USING (id_colaborador)
          WHERE al.status = ANY (ARRAY['ABERTO'::text, 'EM_ANALISE'::text])
        ), bruto AS (
         SELECT
                CASE
                    WHEN GROUPING(s.id_setor) = 0 THEN 'SETOR'::text
                    WHEN GROUPING(a.id_area) = 0 THEN 'AREA'::text
                    ELSE 'EMPRESA'::text
                END AS nivel,
            a.id_area,
            a.nome AS area,
            s.id_setor,
            s.nome AS setor,
            count(*) AS total
           FROM base b
             LEFT JOIN cadastro.setor s ON s.id_setor = b.setor_ref
             LEFT JOIN cadastro.area a ON a.id_area = s.id_area
          GROUP BY GROUPING SETS ((), (a.id_area, a.nome), (a.id_area, a.nome, s.id_setor, s.nome))
        )
 SELECT nivel,
    id_area,
    area,
    id_setor,
    setor,
    relatorio.protege(total::numeric) AS total,
    relatorio.exibe(total::numeric) AS total_exib
   FROM bruto;
```

### `relatorio.vw_atestados_status`

Atestados por mês de início, tipo, situação de validação e origem.

Visão. Dono observado: `admin`.
 Origem: `db/migracoes/0006_relatorio.sql:107`.

**Acesso efetivo por objeto** A0 **S** · A3 **S** · Manutenção **S** · RH **S**.

**Referências Python**

- `servicos/a0/web/dashboard.py` — `dados_aba` (82–166).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `nivel` | `text` | Sim | — | — |
| `competencia` | `date` | Sim | — | — |
| `tipo` | `text` | Sim | — | — |
| `situacao_validacao` | `text` | Sim | — | — |
| `origem_registro` | `text` | Sim | — | — |
| `id_area` | `integer` | Sim | — | — |
| `area` | `text` | Sim | — | — |
| `id_setor` | `integer` | Sim | — | — |
| `setor` | `text` | Sim | — | — |
| `total` | `bigint` | Sim | — | — |
| `total_exib` | `text` | Sim | — | — |
| `dias` | `bigint` | Sim | — | — |

**Definição da visão**

```sql
WITH bruto AS (
         SELECT
                CASE
                    WHEN GROUPING(s.id_setor) = 0 THEN 'SETOR'::text
                    WHEN GROUPING(a.id_area) = 0 THEN 'AREA'::text
                    ELSE 'EMPRESA'::text
                END AS nivel,
            date_trunc('month'::text, t.inicio::timestamp with time zone)::date AS competencia,
            t.tipo,
            t.situacao_validacao,
            t.origem_registro,
            a.id_area,
            a.nome AS area,
            s.id_setor,
            s.nome AS setor,
            count(*) AS total,
            sum(t.dias) AS dias
           FROM afastamento.atestado t
             JOIN cadastro.colaborador c USING (id_colaborador)
             JOIN cadastro.setor s ON s.id_setor = c.id_setor
             JOIN cadastro.area a ON a.id_area = s.id_area
          GROUP BY GROUPING SETS (((date_trunc('month'::text, t.inicio::timestamp with time zone)), t.tipo, t.situacao_validacao, t.origem_registro), ((date_trunc('month'::text, t.inicio::timestamp with time zone)), t.tipo, t.situacao_validacao, t.origem_registro, a.id_area, a.nome), ((date_trunc('month'::text, t.inicio::timestamp with time zone)), t.tipo, t.situacao_validacao, t.origem_registro, a.id_area, a.nome, s.id_setor, s.nome))
        )
 SELECT nivel,
    competencia,
    tipo,
    situacao_validacao,
    origem_registro,
    id_area,
    area,
    id_setor,
    setor,
    relatorio.protege(total::numeric) AS total,
    relatorio.exibe(total::numeric) AS total_exib,
        CASE
            WHEN relatorio.protege(total::numeric) IS NULL THEN NULL::bigint
            ELSE dias
        END AS dias
   FROM bruto;
```

### `relatorio.vw_casos_estado`

Casos de atestado por estado.

Visão. Dono observado: `admin`.
 Origem: `db/migracoes/0006_relatorio.sql:129`.

**Acesso efetivo por objeto** A0 **S** · A3 **S** · Manutenção **S** · RH **S**.

**Referências Python**

- `servicos/a0/web/dashboard.py` — `dados_aba` (82–166).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `nivel` | `text` | Sim | — | — |
| `estado` | `text` | Sim | — | — |
| `id_area` | `integer` | Sim | — | — |
| `area` | `text` | Sim | — | — |
| `id_setor` | `integer` | Sim | — | — |
| `setor` | `text` | Sim | — | — |
| `total` | `bigint` | Sim | — | — |
| `total_exib` | `text` | Sim | — | — |
| `abertos_hoje` | `bigint` | Sim | — | — |

**Definição da visão**

```sql
WITH bruto AS (
         SELECT
                CASE
                    WHEN GROUPING(s.id_setor) = 0 THEN 'SETOR'::text
                    WHEN GROUPING(a.id_area) = 0 THEN 'AREA'::text
                    ELSE 'EMPRESA'::text
                END AS nivel,
            k.estado,
            a.id_area,
            a.nome AS area,
            s.id_setor,
            s.nome AS setor,
            count(*) AS total,
            count(*) FILTER (WHERE k.aberto_em::date = hoje_sistema()) AS abertos_hoje
           FROM orquestracao.caso k
             JOIN cadastro.colaborador c USING (id_colaborador)
             JOIN cadastro.setor s ON s.id_setor = c.id_setor
             JOIN cadastro.area a ON a.id_area = s.id_area
          GROUP BY GROUPING SETS ((k.estado), (k.estado, a.id_area, a.nome), (k.estado, a.id_area, a.nome, s.id_setor, s.nome))
        )
 SELECT nivel,
    estado,
    id_area,
    area,
    id_setor,
    setor,
    relatorio.protege(total::numeric) AS total,
    relatorio.exibe(total::numeric) AS total_exib,
    relatorio.protege(abertos_hoje::numeric) AS abertos_hoje
   FROM bruto;
```

### `relatorio.vw_entregas_status`

Mensagens entregues pelo A0, por mês, canal, tipo e status.

Visão. Dono observado: `admin`.
 Origem: `db/migracoes/0006_relatorio.sql:273`.

**Acesso efetivo por objeto** A0 **S** · A3 **S** · Manutenção **S** · RH **S**.

**Referências Python**

- `servicos/a0/web/dashboard.py` — `dados_aba` (82–166).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `competencia` | `date` | Sim | — | — |
| `canal` | `text` | Sim | — | — |
| `tipo` | `text` | Sim | — | — |
| `status` | `text` | Sim | — | — |
| `total` | `bigint` | Sim | — | — |
| `total_exib` | `text` | Sim | — | — |

**Definição da visão**

```sql
WITH bruto AS (
         SELECT date_trunc('month'::text, entrega.criada_em)::date AS competencia,
            entrega.canal,
            entrega.tipo,
            entrega.status,
            count(*) AS total
           FROM orquestracao.entrega
          GROUP BY (date_trunc('month'::text, entrega.criada_em)::date), entrega.canal, entrega.tipo, entrega.status
        )
 SELECT competencia,
    canal,
    tipo,
    status,
    relatorio.protege(total::numeric) AS total,
    relatorio.exibe(total::numeric) AS total_exib
   FROM bruto;
```

### `relatorio.vw_ferias_proximas`

Colaboradores com férias no mês atual e nos dois seguintes.

Visão. Dono observado: `admin`.
 Origem: `db/migracoes/0006_relatorio.sql:169`.

**Acesso efetivo por objeto** A0 **S** · A3 **S** · Manutenção **S** · RH **S**.

**Referências Python**

- `servicos/a0/web/dashboard.py` — `dados_aba` (82–166).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `nivel` | `text` | Sim | — | — |
| `mes` | `date` | Sim | — | — |
| `id_area` | `integer` | Sim | — | — |
| `area` | `text` | Sim | — | — |
| `id_setor` | `integer` | Sim | — | — |
| `setor` | `text` | Sim | — | — |
| `ativos` | `bigint` | Sim | — | — |
| `em_ferias` | `bigint` | Sim | — | — |
| `em_ferias_exib` | `text` | Sim | — | — |
| `pct_em_ferias` | `numeric` | Sim | — | — |

**Definição da visão**

```sql
WITH meses AS (
         SELECT generate_series(date_trunc('month'::text, hoje_sistema()::timestamp with time zone), date_trunc('month'::text, hoje_sistema()::timestamp with time zone) + '2 mons'::interval, '1 mon'::interval)::date AS mes
        ), base AS (
         SELECT m.mes,
            c.id_colaborador,
            c.id_setor,
            (EXISTS ( SELECT 1
                   FROM cadastro.ferias f
                  WHERE f.id_colaborador = c.id_colaborador AND f.situacao <> 'CANCELADA'::text AND f.inicio <= (m.mes + '1 mon -1 days'::interval)::date AND f.fim >= m.mes)) AS em_ferias
           FROM meses m
             CROSS JOIN cadastro.colaborador c
          WHERE c.situacao = 'ATIVO'::text
        ), bruto AS (
         SELECT
                CASE
                    WHEN GROUPING(s.id_setor) = 0 THEN 'SETOR'::text
                    WHEN GROUPING(a.id_area) = 0 THEN 'AREA'::text
                    ELSE 'EMPRESA'::text
                END AS nivel,
            b.mes,
            a.id_area,
            a.nome AS area,
            s.id_setor,
            s.nome AS setor,
            count(*) AS ativos,
            count(*) FILTER (WHERE b.em_ferias) AS em_ferias
           FROM base b
             JOIN cadastro.setor s ON s.id_setor = b.id_setor
             JOIN cadastro.area a ON a.id_area = s.id_area
          GROUP BY GROUPING SETS ((b.mes), (b.mes, a.id_area, a.nome), (b.mes, a.id_area, a.nome, s.id_setor, s.nome))
        )
 SELECT nivel,
    mes,
    id_area,
    area,
    id_setor,
    setor,
    relatorio.protege(ativos::numeric) AS ativos,
    relatorio.protege(em_ferias::numeric) AS em_ferias,
    relatorio.exibe(em_ferias::numeric) AS em_ferias_exib,
        CASE
            WHEN relatorio.protege(em_ferias::numeric) IS NULL OR ativos = 0 THEN NULL::numeric
            ELSE round(100.0 * em_ferias::numeric / ativos::numeric, 1)
        END AS pct_em_ferias
   FROM bruto;
```

### `relatorio.vw_fila_validacao_rh`

Casos esperando validação do RH, por tipo de divergência.

Visão. Dono observado: `admin`.
 Origem: `db/migracoes/0006_relatorio.sql:249`.

**Acesso efetivo por objeto** A0 **S** · A3 **S** · Manutenção **S** · RH **S**.

**Referências Python**

- `servicos/a0/web/dashboard.py` — `dados_aba` (82–166).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `nivel` | `text` | Sim | — | — |
| `tipo_divergencia` | `text` | Sim | — | — |
| `id_area` | `integer` | Sim | — | — |
| `area` | `text` | Sim | — | — |
| `id_setor` | `integer` | Sim | — | — |
| `setor` | `text` | Sim | — | — |
| `casos` | `bigint` | Sim | — | — |
| `casos_exib` | `text` | Sim | — | — |
| `horas_mais_antigo` | `integer` | Sim | — | — |

**Definição da visão**

```sql
WITH base AS (
         SELECT k.id_caso,
            c.id_setor,
            k.atualizado_em,
            COALESCE(NULLIF(d.elem ->> 'tipo'::text, ''::text), 'SEM_TIPO'::text) AS tipo_divergencia
           FROM orquestracao.caso k
             JOIN cadastro.colaborador c USING (id_colaborador)
             LEFT JOIN LATERAL jsonb_array_elements(
                CASE
                    WHEN jsonb_typeof(k.divergencias) = 'array'::text AND jsonb_array_length(k.divergencias) > 0 THEN k.divergencias
                    ELSE '[{}]'::jsonb
                END) d(elem) ON true
          WHERE k.estado = 'EM_VALIDACAO_RH'::text
        ), bruto AS (
         SELECT
                CASE
                    WHEN GROUPING(s.id_setor) = 0 THEN 'SETOR'::text
                    WHEN GROUPING(a.id_area) = 0 THEN 'AREA'::text
                    ELSE 'EMPRESA'::text
                END AS nivel,
            b.tipo_divergencia,
            a.id_area,
            a.nome AS area,
            s.id_setor,
            s.nome AS setor,
            count(DISTINCT b.id_caso) AS casos,
            round(EXTRACT(epoch FROM now() - min(b.atualizado_em)) / 3600::numeric)::integer AS horas_mais_antigo
           FROM base b
             JOIN cadastro.setor s ON s.id_setor = b.id_setor
             JOIN cadastro.area a ON a.id_area = s.id_area
          GROUP BY GROUPING SETS ((b.tipo_divergencia), (b.tipo_divergencia, a.id_area, a.nome), (b.tipo_divergencia, a.id_area, a.nome, s.id_setor, s.nome))
        )
 SELECT nivel,
    tipo_divergencia,
    id_area,
    area,
    id_setor,
    setor,
    relatorio.protege(casos::numeric) AS casos,
    relatorio.exibe(casos::numeric) AS casos_exib,
    horas_mais_antigo
   FROM bruto;
```

### `relatorio.vw_situacao_colaborador`

Ativos, afastados hoje e de férias hoje, por empresa, área e setor.

Visão. Dono observado: `admin`.
 Origem: `db/migracoes/0006_relatorio.sql:34`.

**Acesso efetivo por objeto** A0 **S** · A3 **S** · Manutenção **S** · RH **S**.

**Referências Python**

- `servicos/a0/web/dashboard.py` — `dados_aba` (82–166).
- `servicos/a0/web/rh.py` — `inicio_rh` (36–50).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `nivel` | `text` | Sim | — | — |
| `id_area` | `integer` | Sim | — | — |
| `area` | `text` | Sim | — | — |
| `id_setor` | `integer` | Sim | — | — |
| `setor` | `text` | Sim | — | — |
| `ativos` | `bigint` | Sim | — | — |
| `ativos_exib` | `text` | Sim | — | — |
| `afastados_hoje` | `bigint` | Sim | — | — |
| `afastados_hoje_exib` | `text` | Sim | — | — |
| `ferias_hoje` | `bigint` | Sim | — | — |
| `ferias_hoje_exib` | `text` | Sim | — | — |

**Definição da visão**

```sql
WITH base AS (
         SELECT c.id_colaborador,
            s.id_setor,
            s.nome AS setor,
            a.id_area,
            a.nome AS area,
            (EXISTS ( SELECT 1
                   FROM afastamento.atestado t
                  WHERE t.id_colaborador = c.id_colaborador AND hoje_sistema() >= t.inicio AND hoje_sistema() <= t.fim AND t.situacao_validacao <> 'REJEITADO'::text)) AS afastado,
            (EXISTS ( SELECT 1
                   FROM cadastro.ferias f
                  WHERE f.id_colaborador = c.id_colaborador AND hoje_sistema() >= f.inicio AND hoje_sistema() <= f.fim AND f.situacao <> 'CANCELADA'::text)) AS em_ferias
           FROM cadastro.colaborador c
             JOIN cadastro.setor s USING (id_setor)
             JOIN cadastro.area a USING (id_area)
          WHERE c.situacao = 'ATIVO'::text
        ), bruto AS (
         SELECT
                CASE
                    WHEN GROUPING(base.id_setor) = 0 THEN 'SETOR'::text
                    WHEN GROUPING(base.id_area) = 0 THEN 'AREA'::text
                    ELSE 'EMPRESA'::text
                END AS nivel,
            base.id_area,
            base.area,
            base.id_setor,
            base.setor,
            count(*) AS ativos,
            count(*) FILTER (WHERE base.afastado) AS afastados_hoje,
            count(*) FILTER (WHERE base.em_ferias) AS ferias_hoje
           FROM base
          GROUP BY GROUPING SETS ((), (base.id_area, base.area), (base.id_area, base.area, base.id_setor, base.setor))
        )
 SELECT nivel,
    id_area,
    area,
    id_setor,
    setor,
    relatorio.protege(ativos::numeric) AS ativos,
    relatorio.exibe(ativos::numeric) AS ativos_exib,
    relatorio.protege(afastados_hoje::numeric) AS afastados_hoje,
    relatorio.exibe(afastados_hoje::numeric) AS afastados_hoje_exib,
    relatorio.protege(ferias_hoje::numeric) AS ferias_hoje,
    relatorio.exibe(ferias_hoje::numeric) AS ferias_hoje_exib
   FROM bruto;
```

### `relatorio.vw_sst_pendencias`

Pessoas com pendências de SST: exame vencido ou vencendo, treinamento, EPI.

Visão. Dono observado: `admin`.
 Origem: `db/migracoes/0006_relatorio.sql:194`.

**Acesso efetivo por objeto** A0 **S** · A3 **S** · Manutenção **S** · RH **S**.

**Referências Python**

- `servicos/a0/web/dashboard.py` — `dados_aba` (82–166).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `nivel` | `text` | Sim | — | — |
| `id_area` | `integer` | Sim | — | — |
| `area` | `text` | Sim | — | — |
| `id_setor` | `integer` | Sim | — | — |
| `setor` | `text` | Sim | — | — |
| `exames_vencidos` | `bigint` | Sim | — | — |
| `exames_vencidos_exib` | `text` | Sim | — | — |
| `exames_vencendo_30d` | `bigint` | Sim | — | — |
| `exames_vencendo_30d_exib` | `text` | Sim | — | — |
| `treinamentos_pendentes` | `bigint` | Sim | — | — |
| `treinamentos_pendentes_exib` | `text` | Sim | — | — |
| `epi_nunca_entregue` | `bigint` | Sim | — | — |
| `epi_nunca_entregue_exib` | `text` | Sim | — | — |
| `epi_troca_vencida` | `bigint` | Sim | — | — |
| `epi_troca_vencida_exib` | `text` | Sim | — | — |

**Definição da visão**

```sql
WITH ult_exame AS (
         SELECT DISTINCT ON (exame_colaborador.id_colaborador) exame_colaborador.id_colaborador,
            exame_colaborador.data_vencimento
           FROM cadastro.exame_colaborador
          WHERE exame_colaborador.tipo = ANY (ARRAY['ADMISSIONAL'::text, 'PERIODICO'::text, 'RETORNO_TRABALHO'::text, 'MUDANCA_RISCO'::text])
          ORDER BY exame_colaborador.id_colaborador, exame_colaborador.data_realizacao DESC
        ), trein AS (
         SELECT c.id_colaborador,
            count(*) AS vencidos
           FROM cadastro.colaborador c
             JOIN cadastro.cargo_treinamento ct ON ct.id_cargo = c.id_cargo
          WHERE NOT (EXISTS ( SELECT 1
                   FROM cadastro.colaborador_treinamento x
                  WHERE x.id_colaborador = c.id_colaborador AND x.id_treinamento = ct.id_treinamento AND (x.data_vencimento IS NULL OR x.data_vencimento >= hoje_sistema())))
          GROUP BY c.id_colaborador
        ), epi AS (
         SELECT c.id_colaborador,
            count(*) FILTER (WHERE u.ultima_troca IS NULL) AS nunca,
            count(*) FILTER (WHERE u.ultima_troca < hoje_sistema()) AS vencida
           FROM cadastro.colaborador c
             JOIN cadastro.cargo_epi ce ON ce.id_cargo = c.id_cargo
             LEFT JOIN LATERAL ( SELECT max(e.data_troca_prevista) AS ultima_troca
                   FROM apoio.entrega_epi e
                  WHERE e.id_colaborador = c.id_colaborador AND e.id_epi = ce.id_epi) u ON true
          GROUP BY c.id_colaborador
        ), base AS (
         SELECT c.id_colaborador,
            c.id_setor,
            ue.data_vencimento < hoje_sistema() AS exame_vencido,
            ue.data_vencimento >= hoje_sistema() AND ue.data_vencimento <= (hoje_sistema() + 30) AS exame_vencendo,
            COALESCE(t.vencidos, 0::bigint) > 0 AS treinamento_pendente,
            COALESCE(e.nunca, 0::bigint) > 0 AS epi_nunca_entregue,
            COALESCE(e.vencida, 0::bigint) > 0 AS epi_troca_vencida
           FROM cadastro.colaborador c
             LEFT JOIN ult_exame ue USING (id_colaborador)
             LEFT JOIN trein t USING (id_colaborador)
             LEFT JOIN epi e USING (id_colaborador)
          WHERE c.situacao = 'ATIVO'::text
        ), bruto AS (
         SELECT
                CASE
                    WHEN GROUPING(s.id_setor) = 0 THEN 'SETOR'::text
                    WHEN GROUPING(a.id_area) = 0 THEN 'AREA'::text
                    ELSE 'EMPRESA'::text
                END AS nivel,
            a.id_area,
            a.nome AS area,
            s.id_setor,
            s.nome AS setor,
            count(*) FILTER (WHERE b.exame_vencido) AS exames_vencidos,
            count(*) FILTER (WHERE b.exame_vencendo) AS exames_vencendo_30d,
            count(*) FILTER (WHERE b.treinamento_pendente) AS treinamentos_pendentes,
            count(*) FILTER (WHERE b.epi_nunca_entregue) AS epi_nunca_entregue,
            count(*) FILTER (WHERE b.epi_troca_vencida) AS epi_troca_vencida
           FROM base b
             JOIN cadastro.setor s ON s.id_setor = b.id_setor
             JOIN cadastro.area a ON a.id_area = s.id_area
          GROUP BY GROUPING SETS ((), (a.id_area, a.nome), (a.id_area, a.nome, s.id_setor, s.nome))
        )
 SELECT nivel,
    id_area,
    area,
    id_setor,
    setor,
    relatorio.protege(exames_vencidos::numeric) AS exames_vencidos,
    relatorio.exibe(exames_vencidos::numeric) AS exames_vencidos_exib,
    relatorio.protege(exames_vencendo_30d::numeric) AS exames_vencendo_30d,
    relatorio.exibe(exames_vencendo_30d::numeric) AS exames_vencendo_30d_exib,
    relatorio.protege(treinamentos_pendentes::numeric) AS treinamentos_pendentes,
    relatorio.exibe(treinamentos_pendentes::numeric) AS treinamentos_pendentes_exib,
    relatorio.protege(epi_nunca_entregue::numeric) AS epi_nunca_entregue,
    relatorio.exibe(epi_nunca_entregue::numeric) AS epi_nunca_entregue_exib,
    relatorio.protege(epi_troca_vencida::numeric) AS epi_troca_vencida,
    relatorio.exibe(epi_troca_vencida::numeric) AS epi_troca_vencida_exib
   FROM bruto;
```


## Schema `langgraph`

O vínculo com `orquestracao.conversa.thread_id` é lógico. No PostgreSQL, os objetos do checkpointer têm chaves próprias. Use o diagrama a seguir para orientar a leitura, sem inferir restrições de integridade entre schemas.

```mermaid
flowchart LR
  C["orquestracao.conversa.thread_id"] -. "chave usada na configuração do grafo" .-> P["langgraph.checkpoints"]
  P -. "thread, namespace e versões de canais" .-> B["langgraph.checkpoint_blobs"]
  P -. "thread, namespace e identificador de checkpoint" .-> W["langgraph.checkpoint_writes"]
  M["langgraph.checkpoint_migrations"] -. "versões de esquema" .-> P
```

### `langgraph.checkpoint_blobs`

Valores de canais armazenados por versão.

Tabela. Dono observado: `a0_orquestrador`.
 Origem: `servicos/a0/grafo/conversa.py` (`iniciar`, linhas 360–372), por `PostgresSaver.setup()`.

**Acesso efetivo por objeto** A0 **SIUDT** · Manutenção **SIUDT**.

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `thread_id` | `text` | Não | — | — |
| `checkpoint_ns` | `text` | Não | `''::text` | — |
| `channel` | `text` | Não | — | — |
| `version` | `text` | Não | — | — |
| `type` | `text` | Não | — | — |
| `blob` | `bytea` | Sim | — | — |

**Restrições**

- `checkpoint_blobs_pkey` — `PRIMARY KEY (thread_id, checkpoint_ns, channel, version)`

**Índices**

- `CREATE UNIQUE INDEX checkpoint_blobs_pkey ON langgraph.checkpoint_blobs USING btree (thread_id, checkpoint_ns, channel, version)`
- `CREATE INDEX checkpoint_blobs_thread_id_idx ON langgraph.checkpoint_blobs USING btree (thread_id)`

### `langgraph.checkpoint_migrations`

Versões do esquema interno do checkpointer.

Tabela. Dono observado: `a0_orquestrador`.
 Origem: `servicos/a0/grafo/conversa.py` (`iniciar`, linhas 360–372), por `PostgresSaver.setup()`.

**Acesso efetivo por objeto** A0 **SIUDT** · Manutenção **SIUDT**.

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `v` | `integer` | Não | — | — |

**Restrições**

- `checkpoint_migrations_pkey` — `PRIMARY KEY (v)`

**Índices**

- `CREATE UNIQUE INDEX checkpoint_migrations_pkey ON langgraph.checkpoint_migrations USING btree (v)`

### `langgraph.checkpoint_writes`

Escritas pendentes ou intermediárias de uma tarefa do grafo.

Tabela. Dono observado: `a0_orquestrador`.
 Origem: `servicos/a0/grafo/conversa.py` (`iniciar`, linhas 360–372), por `PostgresSaver.setup()`.

**Acesso efetivo por objeto** A0 **SIUDT** · Manutenção **SIUDT**.

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `thread_id` | `text` | Não | — | — |
| `checkpoint_ns` | `text` | Não | `''::text` | — |
| `checkpoint_id` | `text` | Não | — | — |
| `task_id` | `text` | Não | — | — |
| `idx` | `integer` | Não | — | — |
| `channel` | `text` | Não | — | — |
| `type` | `text` | Sim | — | — |
| `blob` | `bytea` | Não | — | — |
| `task_path` | `text` | Não | `''::text` | — |

**Restrições**

- `checkpoint_writes_pkey` — `PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id, task_id, idx)`

**Índices**

- `CREATE UNIQUE INDEX checkpoint_writes_pkey ON langgraph.checkpoint_writes USING btree (thread_id, checkpoint_ns, checkpoint_id, task_id, idx)`
- `CREATE INDEX checkpoint_writes_thread_id_idx ON langgraph.checkpoint_writes USING btree (thread_id)`

### `langgraph.checkpoints`

Snapshots do grafo para uma thread e namespace.

Tabela. Dono observado: `a0_orquestrador`.
 Origem: `servicos/a0/grafo/conversa.py` (`iniciar`, linhas 360–372), por `PostgresSaver.setup()`.

**Acesso efetivo por objeto** A0 **SIUDT** · Manutenção **SIUDT**.

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `thread_id` | `text` | Não | — | — |
| `checkpoint_ns` | `text` | Não | `''::text` | — |
| `checkpoint_id` | `text` | Não | — | — |
| `parent_checkpoint_id` | `text` | Sim | — | — |
| `type` | `text` | Sim | — | — |
| `checkpoint` | `jsonb` | Não | — | — |
| `metadata` | `jsonb` | Não | `'{}'::jsonb` | — |

**Restrições**

- `checkpoints_pkey` — `PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)`

**Índices**

- `CREATE UNIQUE INDEX checkpoints_pkey ON langgraph.checkpoints USING btree (thread_id, checkpoint_ns, checkpoint_id)`
- `CREATE INDEX checkpoints_thread_id_idx ON langgraph.checkpoints USING btree (thread_id)`


## Schema `public`

### `public.migracao_aplicada`

Histórico dos arquivos SQL aplicados com hash de integridade.

Tabela. Dono observado: `admin`.
 Origem: `servicos/db_init/migrar.py` (`aplicar`, a partir da linha 40).

**Acesso efetivo por objeto** A0 **S** · Manutenção **S**.

**Referências Python**

- `servicos/a0/web/admin_agentes.py` — `verificar_saude` (155–181).
- `servicos/db_init/migrar.py` — `módulo` (3), `aplicar` (40–60).

| Coluna | Tipo | Aceita NULL | Padrão ou identidade | Comentário |
|---|---|---|---|---|
| `arquivo` | `text` | Não | — | — |
| `sha256` | `character(64)` | Não | — | — |
| `aplicada_em` | `timestamp with time zone` | Não | `now()` | — |

**Restrições**

- `migracao_aplicada_pkey` — `PRIMARY KEY (arquivo)`

**Índices**

- `CREATE UNIQUE INDEX migracao_aplicada_pkey ON public.migracao_aplicada USING btree (arquivo)`

## Funções SQL

### `public.hoje_sistema`

Origem: `db/migracoes/0001_schemas.sql:40`.

```sql
CREATE FUNCTION public.hoje_sistema() RETURNS date
    LANGUAGE sql STABLE
    AS $$
  SELECT COALESCE(NULLIF(current_setting('sinergia.hoje', true), '')::date,
                  (now() AT TIME ZONE 'America/Sao_Paulo')::date)
$$;
```

### `public.somente_insercao`

Origem: `db/migracoes/0001_schemas.sql:23`.

```sql
CREATE FUNCTION public.somente_insercao() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
  RAISE EXCEPTION 'A tabela %.% aceita só inserção (% recusado)', TG_TABLE_SCHEMA, TG_TABLE_NAME, TG_OP
    USING ERRCODE = 'insufficient_privilege';
END $$;
```

### `public.tocar_atualizado_em`

Origem: `db/migracoes/0001_schemas.sql:32`.

```sql
CREATE FUNCTION public.tocar_atualizado_em() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
  NEW.atualizado_em := now();
  RETURN NEW;
END $$;
```

### `relatorio.dias_uteis`

Origem: `db/migracoes/0006_relatorio.sql:26`.

```sql
CREATE FUNCTION relatorio.dias_uteis(inicio date, fim date) RETURNS integer
    LANGUAGE sql STABLE SECURITY DEFINER
    SET search_path TO 'pg_catalog', 'cadastro'
    AS $$
  SELECT count(*)::integer FROM generate_series(inicio, fim, interval '1 day') d
  WHERE extract(isodow FROM d) < 6 AND NOT EXISTS (SELECT 1 FROM cadastro.feriado f WHERE f.data = d::date)
$$;
```

### `relatorio.exibe`

Origem: `db/migracoes/0006_relatorio.sql:21`.

```sql
CREATE FUNCTION relatorio.exibe(n numeric) RETURNS text
    LANGUAGE sql STABLE
    AS $$
  SELECT CASE WHEN n > 0 AND n < relatorio.grupo_minimo() THEN 'menos de ' || relatorio.grupo_minimo() ELSE n::bigint::text END
$$;
```

### `relatorio.grupo_minimo`

Origem: `db/migracoes/0006_relatorio.sql:10`.

```sql
CREATE FUNCTION relatorio.grupo_minimo() RETURNS integer
    LANGUAGE sql STABLE SECURITY DEFINER
    SET search_path TO 'pg_catalog', 'cadastro'
    AS $$
  SELECT COALESCE((SELECT valor::integer FROM cadastro.parametro_sistema WHERE chave = 'grupo_minimo_agregado'), 5)
$$;
```

### `relatorio.protege`

Origem: `db/migracoes/0006_relatorio.sql:16`.

```sql
CREATE FUNCTION relatorio.protege(n numeric) RETURNS bigint
    LANGUAGE sql STABLE
    AS $$
  SELECT CASE WHEN n > 0 AND n < relatorio.grupo_minimo() THEN NULL ELSE n::bigint END
$$;
```

## Sequências

Sequências de identidade são identificadas a seguir pelo objeto dono. Os valores correntes das sequências foram excluídos do levantamento.

| Tabela e coluna | Sequência | Tipo | Início | Incremento | Cache |
|---|---|---|---:|---:|---:|
| `afastamento.atestado_arquivo.id_atestado_arquivo` | `afastamento.atestado_arquivo_id_atestado_arquivo_seq` | `integer` | 1 | 1 | 1 |
| `afastamento.atestado_campo.id_atestado_campo` | `afastamento.atestado_campo_id_atestado_campo_seq` | `integer` | 1 | 1 | 1 |
| `afastamento.atestado_divergencia.id_divergencia` | `afastamento.atestado_divergencia_id_divergencia_seq` | `integer` | 1 | 1 | 1 |
| `afastamento.atestado.id_atestado` | `afastamento.atestado_id_atestado_seq` | `integer` | 1 | 1 | 1 |
| `apoio.alerta_historico.id_alerta_historico` | `apoio.alerta_historico_id_alerta_historico_seq` | `bigint` | 1 | 1 | 1 |
| `apoio.alerta.id_alerta` | `apoio.alerta_id_alerta_seq` | `integer` | 1 | 1 | 1 |
| `apoio.aviso.id_aviso` | `apoio.aviso_id_aviso_seq` | `bigint` | 1 | 1 | 1 |
| `apoio.entrega_epi.id_entrega_epi` | `apoio.entrega_epi_id_entrega_epi_seq` | `bigint` | 1 | 1 | 1 |
| `apoio.solicitacao_epi.id_solicitacao` | `apoio.solicitacao_epi_id_solicitacao_seq` | `integer` | 1 | 1 | 1 |
| `bem_estar.lembrete.id_lembrete` | `bem_estar.lembrete_id_lembrete_seq` | `bigint` | 1 | 1 | 1 |
| `bem_estar.recomendacao_beneficio.id_recomendacao` | `bem_estar.recomendacao_beneficio_id_recomendacao_seq` | `bigint` | 1 | 1 | 1 |
| `bem_estar.tipo_pausa.id_tipo_pausa` | `bem_estar.tipo_pausa_id_tipo_pausa_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.area.id_area` | `cadastro.area_id_area_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.beneficio.id_beneficio` | `cadastro.beneficio_id_beneficio_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.cargo.id_cargo` | `cadastro.cargo_id_cargo_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.clinica.id_clinica` | `cadastro.clinica_id_clinica_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.colaborador.id_colaborador` | `cadastro.colaborador_id_colaborador_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.colaborador_treinamento.id_colaborador_treinamento` | `cadastro.colaborador_treinamento_id_colaborador_treinamento_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.empresa.id_empresa` | `cadastro.empresa_id_empresa_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.epi.id_epi` | `cadastro.epi_id_epi_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.exame_colaborador.id_exame` | `cadastro.exame_colaborador_id_exame_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.ferias.id_ferias` | `cadastro.ferias_id_ferias_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.municipio.id_municipio` | `cadastro.municipio_id_municipio_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.periodo_aquisitivo.id_periodo` | `cadastro.periodo_aquisitivo_id_periodo_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.profissional_saude.id_profissional` | `cadastro.profissional_saude_id_profissional_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.registro_ponto.id_registro` | `cadastro.registro_ponto_id_registro_seq` | `bigint` | 1 | 1 | 1 |
| `cadastro.setor.id_setor` | `cadastro.setor_id_setor_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.treinamento.id_treinamento` | `cadastro.treinamento_id_treinamento_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.usuario.id_usuario` | `cadastro.usuario_id_usuario_seq` | `integer` | 1 | 1 | 1 |
| `cadastro.vacinacao_colaborador.id_vacinacao` | `cadastro.vacinacao_colaborador_id_vacinacao_seq` | `integer` | 1 | 1 | 1 |
| `configuracao.assunto.id_assunto` | `configuracao.assunto_id_assunto_seq` | `integer` | 1 | 1 | 1 |
| `configuracao.codigo_registro.id_codigo` | `configuracao.codigo_registro_id_codigo_seq` | `integer` | 1 | 1 | 1 |
| `configuracao.historico.id_historico` | `configuracao.historico_id_historico_seq` | `bigint` | 1 | 1 | 1 |
| `configuracao.integracao.id_integracao` | `configuracao.integracao_id_integracao_seq` | `integer` | 1 | 1 | 1 |
| `orquestracao.arquivo.id_arquivo` | `orquestracao.arquivo_id_arquivo_seq` | `integer` | 1 | 1 | 1 |
| `orquestracao.avaliacao_judge.id_avaliacao` | `orquestracao.avaliacao_judge_id_avaliacao_seq` | `bigint` | 1 | 1 | 1 |
| `orquestracao.caso.id_caso` | `orquestracao.caso_id_caso_seq` | `integer` | 1 | 1 | 1 |
| `orquestracao.caso_transicao.id_transicao` | `orquestracao.caso_transicao_id_transicao_seq` | `bigint` | 1 | 1 | 1 |
| `orquestracao.conversa_humana.id_conversa_humana` | `orquestracao.conversa_humana_id_conversa_humana_seq` | `integer` | 1 | 1 | 1 |
| `orquestracao.conversa.id_conversa` | `orquestracao.conversa_id_conversa_seq` | `integer` | 1 | 1 | 1 |
| `orquestracao.decisao.id_decisao` | `orquestracao.decisao_id_decisao_seq` | `bigint` | 1 | 1 | 1 |
| `orquestracao.entrega.id_entrega` | `orquestracao.entrega_id_entrega_seq` | `bigint` | 1 | 1 | 1 |
| `orquestracao.log_acesso.id_log` | `orquestracao.log_acesso_id_log_seq` | `bigint` | 1 | 1 | 1 |
| `orquestracao.mensagem_humana.id_mensagem_humana` | `orquestracao.mensagem_humana_id_mensagem_humana_seq` | `bigint` | 1 | 1 | 1 |
| `orquestracao.mensagem.id_mensagem` | `orquestracao.mensagem_id_mensagem_seq` | `bigint` | 1 | 1 | 1 |
| `orquestracao.tarefa_agente.id_tarefa_agente` | `orquestracao.tarefa_agente_id_tarefa_agente_seq` | `bigint` | 1 | 1 | 1 |
| `orquestracao.verificacao_contato.id_verificacao` | `orquestracao.verificacao_contato_id_verificacao_seq` | `integer` | 1 | 1 | 1 |
