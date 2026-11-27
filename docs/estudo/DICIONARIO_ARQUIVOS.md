# Dicionário de arquivos

Referência de código `1e7a9b6`. Os caminhos são relativos à raiz. As linhas refletem o código dessa revisão. Veja o [índice](README.md) e a [arquitetura](ARQUITETURA_GERAL.md).

## Árvore comentada

```text
.
├── docker/                    # imagens do núcleo e dos simuladores
├── docker-compose.yml         # núcleo e rede compartilhada
├── db/
│   ├── migracoes/             # evolução ordenada do esquema
│   └── permissoes.sql         # matriz aplicada pelo inicializador
├── pacotes/
│   ├── sinergia_comum/         # configuração, banco, cifra e utilitários
│   └── sinergia_contratos/     # envelopes, catálogo e exportação
├── servicos/
│   ├── a0/                    # FastAPI, grafo, regras, web e entregas
│   │   ├── web/               # rotas HTML e contexto Jinja2
│   │   ├── templates/         # páginas, parciais e componentes
│   │   └── static/            # estilos, scripts, imagens e fontes
│   ├── db_init/               # papéis, migração e restauração
│   └── dados_ficticios/        # geração e carga de demonstração
├── agentes_sim/
│   ├── docker-compose.yml     # três instâncias na rede externa
│   └── agente_sim/            # servidor, armazém, modelos e console
├── testes/                    # seis suites e exemplos de envelopes
├── docs/                      # documentação e exportações do protocolo
│   └── estudo/                # este percurso de estudo
└── pyproject.toml, uv.lock     # projeto Python e dependências fixadas
```

## Como ler as fichas

Assinaturas incluem parâmetros, anotações de retorno quando declaradas e intervalos de linha. Em rotas, o método e caminho são os declarados no decorador. As referências SQL são nomes explícitos no fonte, inclusive em docstrings e testes. SQL parametrizado, acesso por helpers e tabelas escolhidas dinamicamente exigem seguir os imports e chamadores. A lista de consumidores Python deriva de imports do repositório. Uvicorn, pytest, Compose e Jinja2 também podem carregar arquivos por convenção ou configuração.

Para testar uma regra isolada, use o arquivo de teste indicado ou filtre pelo símbolo com pytest. Para templates e rotas, reproduza o fluxo correspondente em [Roteiro de teste](../ROTEIRO_DE_TESTE.md). Use um ambiente isolado para suites de agentes, banco, dados, integração e E2E e para exercícios que mudam o banco, configuração de agente ou arquivos persistidos.


## Infraestrutura Docker


### `agentes_sim/docker-compose.yml`

Fonte: [agentes_sim/docker-compose.yml](../../agentes_sim/docker-compose.yml).

- Instancia A1, A2 e A3 pela mesma definição base.
- Compose usa o ambiente do simulador e a rede externa criada pelo núcleo.
- Use `docker compose -f agentes_sim/docker-compose.yml config --services`. Host anunciado e portas precisam continuar alcançáveis pelo A0.

### `docker-compose.yml`

Fonte: [docker-compose.yml](../../docker-compose.yml).

- Define o núcleo e a ordem de inicialização.
- Docker Compose recebe variáveis da configuração local e cria serviços, rede e montagens.
- Use `docker compose config --services` e `docker compose ps -a`. Mudanças em portas e volumes afetam clientes e persistência.

### `docker/agente_sim.Dockerfile`

Fonte: [docker/agente_sim.Dockerfile](../../docker/agente_sim.Dockerfile).

- Compila os ativos do console e prepara a imagem do simulador.
- Usa contratos, modelos, porto informado em `PORTA` e ativos do A0.
- Confira o build isolado. O download do Tailwind aponta para Linux x64 em ambos os Dockerfiles.

### `docker/app.Dockerfile`

Fonte: [docker/app.Dockerfile](../../docker/app.Dockerfile).

- Compila o CSS e empacota A0 e inicializador.
- Recebe o contexto da raiz e o lock. Produz a imagem usada pelo A0 e db-init.
- Confira o build em ambiente isolado. Mudanças no CMD, caminhos ou dependências afetam os dois serviços.

## Banco de dados


### `db/migracoes/0001_schemas.sql`

Fonte: [db/migracoes/0001_schemas.sql](../../db/migracoes/0001_schemas.sql).

Executado pelo inicializador do banco. Evolui o esquema na sequência numérica.
- Linha 4: `CREATE SCHEMA IF NOT EXISTS cadastro;`.
- Linha 5: `CREATE SCHEMA IF NOT EXISTS afastamento;`.
- Linha 6: `CREATE SCHEMA IF NOT EXISTS bem_estar;`.
- Linha 7: `CREATE SCHEMA IF NOT EXISTS apoio;`.
- Linha 8: `CREATE SCHEMA IF NOT EXISTS orquestracao;`.
- Linha 9: `CREATE SCHEMA IF NOT EXISTS configuracao;`.
- Linha 10: `CREATE SCHEMA IF NOT EXISTS relatorio;`.
- Linha 11: `CREATE SCHEMA IF NOT EXISTS langgraph;`.
- Linha 23: `CREATE OR REPLACE FUNCTION public.somente_insercao() RETURNS trigger`.
- Linha 32: `CREATE OR REPLACE FUNCTION public.tocar_atualizado_em() RETURNS trigger`.
- Linha 40: `CREATE OR REPLACE FUNCTION public.hoje_sistema() RETURNS date`.
- **Validação e edição** Confira os objetos criados e privilégios no catálogo de um banco descartável. Mudança em esquema usa migração numerada nova, pois o migrador verifica o hash aplicado.

### `db/migracoes/0002_cadastro.sql`

Fonte: [db/migracoes/0002_cadastro.sql](../../db/migracoes/0002_cadastro.sql).

Executado pelo inicializador do banco. Evolui o esquema na sequência numérica.
- Linha 3: `CREATE TABLE cadastro.municipio (`.
- Linha 12: `CREATE TABLE cadastro.empresa (`.
- Linha 22: `CREATE TABLE cadastro.area (`.
- Linha 29: `CREATE TABLE cadastro.setor (`.
- Linha 38: `CREATE TABLE cadastro.cargo (`.
- Linha 46: `CREATE TABLE cadastro.colaborador (`.
- Linha 75: `CREATE INDEX ON cadastro.colaborador (id_setor);`.
- Linha 76: `CREATE INDEX ON cadastro.colaborador (situacao);`.
- Linha 78: `ALTER TABLE cadastro.setor ADD CONSTRAINT setor_id_gestor_fkey`.
- Linha 81: `CREATE TABLE cadastro.usuario (`.
- Linha 101: `CREATE TRIGGER usuario_atualizado_em BEFORE UPDATE ON cadastro.usuario`.
- Linha 104: `CREATE TABLE cadastro.usuario_setor (`.
- Linha 111: `CREATE TABLE cadastro.registro_ponto (`.
- Linha 122: `CREATE INDEX ON cadastro.registro_ponto (data);`.
- Linha 124: `CREATE TABLE cadastro.periodo_aquisitivo (`.
- Linha 138: `CREATE TABLE cadastro.ferias (`.
- Linha 149: `CREATE INDEX ON cadastro.ferias (inicio, fim);`.
- Linha 151: `CREATE TABLE cadastro.epi (`.
- Linha 163: `CREATE TABLE cadastro.cargo_epi (`.
- Linha 171: `CREATE TABLE cadastro.exame_colaborador (`.
- Linha 180: `CREATE INDEX ON cadastro.exame_colaborador (id_colaborador, data_vencimento);`.
- Linha 182: `CREATE TABLE cadastro.vacinacao_colaborador (`.
- Linha 192: `CREATE TABLE cadastro.treinamento (`.
- Linha 201: `CREATE TABLE cadastro.cargo_treinamento (`.
- Linha 208: `CREATE TABLE cadastro.colaborador_treinamento (`.
- Linha 216: `CREATE INDEX ON cadastro.colaborador_treinamento (id_colaborador);`.
- Linha 218: `CREATE TABLE cadastro.beneficio (`.
- Linha 229: `CREATE TABLE cadastro.colaborador_beneficio (`.
- Linha 238: `CREATE TABLE cadastro.feriado (`.
- Linha 245: `CREATE TABLE cadastro.parametro_sistema (`.
- Linha 255: `CREATE TRIGGER parametro_atualizado_em BEFORE UPDATE ON cadastro.parametro_sistema`.
- Linha 258: `CREATE TABLE cadastro.profissional_saude (`.
- Linha 271: `CREATE TABLE cadastro.clinica (`.
- **Validação e edição** Confira os objetos criados e privilégios no catálogo de um banco descartável. Mudança em esquema usa migração numerada nova, pois o migrador verifica o hash aplicado.

### `db/migracoes/0003_agentes.sql`

Fonte: [db/migracoes/0003_agentes.sql](../../db/migracoes/0003_agentes.sql).

Executado pelo inicializador do banco. Evolui o esquema na sequência numérica.
- Linha 5: `CREATE TABLE afastamento.atestado (`.
- Linha 28: `CREATE INDEX ON afastamento.atestado (id_colaborador, inicio);`.
- Linha 29: `CREATE INDEX ON afastamento.atestado (inicio, fim);`.
- Linha 31: `CREATE TABLE afastamento.atestado_arquivo (`.
- Linha 40: `CREATE TABLE afastamento.atestado_campo (`.
- Linha 52: `CREATE TABLE afastamento.atestado_divergencia (`.
- Linha 65: `CREATE TABLE afastamento.baixa_fisica (`.
- Linha 73: `CREATE TABLE bem_estar.tipo_pausa (`.
- Linha 82: `CREATE TABLE bem_estar.preferencia_pausa (`.
- Linha 91: `CREATE TABLE bem_estar.lembrete (`.
- Linha 102: `CREATE TABLE bem_estar.recomendacao_beneficio (`.
- Linha 117: `CREATE TABLE apoio.alerta (`.
- Linha 138: `CREATE INDEX ON apoio.alerta (status, codigo);`.
- Linha 139: `CREATE TRIGGER alerta_atualizado_em BEFORE UPDATE ON apoio.alerta`.
- Linha 142: `CREATE TABLE apoio.alerta_historico (`.
- Linha 152: `CREATE TRIGGER alerta_historico_so_insercao BEFORE UPDATE OR DELETE ON apoio.alerta_historico`.
- Linha 155: `CREATE TABLE apoio.aviso (`.
- Linha 167: `CREATE TABLE apoio.entrega_epi (`.
- Linha 177: `CREATE INDEX ON apoio.entrega_epi (id_colaborador, id_epi);`.
- Linha 179: `CREATE TABLE apoio.solicitacao_epi (`.
- Linha 191: `CREATE TABLE apoio.indicador_setor (`.
- **Validação e edição** Confira os objetos criados e privilégios no catálogo de um banco descartável. Mudança em esquema usa migração numerada nova, pois o migrador verifica o hash aplicado.

### `db/migracoes/0004_orquestracao.sql`

Fonte: [db/migracoes/0004_orquestracao.sql](../../db/migracoes/0004_orquestracao.sql).

Executado pelo inicializador do banco. Evolui o esquema na sequência numérica.
- Linha 4: `CREATE TABLE orquestracao.arquivo (`.
- Linha 16: `CREATE INDEX ON orquestracao.arquivo (sha256);`.
- Linha 18: `CREATE TABLE orquestracao.conversa (`.
- Linha 31: `CREATE TABLE orquestracao.caso (`.
- Linha 56: `CREATE INDEX ON orquestracao.caso (estado);`.
- Linha 57: `CREATE INDEX ON orquestracao.caso (id_colaborador);`.
- Linha 58: `CREATE TRIGGER caso_atualizado_em BEFORE UPDATE ON orquestracao.caso`.
- Linha 61: `CREATE TABLE orquestracao.caso_transicao (`.
- Linha 73: `CREATE INDEX ON orquestracao.caso_transicao (id_caso, ocorrido_em);`.
- Linha 74: `CREATE TRIGGER caso_transicao_so_insercao BEFORE UPDATE OR DELETE ON orquestracao.caso_transicao`.
- Linha 77: `CREATE TABLE orquestracao.mensagem (`.
- Linha 91: `CREATE INDEX ON orquestracao.mensagem (id_conversa, id_mensagem);`.
- Linha 93: `CREATE TABLE orquestracao.tarefa_agente (`.
- Linha 113: `CREATE INDEX ON orquestracao.tarefa_agente (enviada_em DESC);`.
- Linha 114: `CREATE INDEX ON orquestracao.tarefa_agente (status);`.
- Linha 115: `CREATE INDEX ON orquestracao.tarefa_agente (id_caso);`.
- Linha 117: `CREATE TABLE orquestracao.decisao (`.
- Linha 130: `CREATE TABLE orquestracao.entrega (`.
- Linha 157: `CREATE INDEX ON orquestracao.entrega (destinatario, canal, status);`.
- Linha 158: `CREATE INDEX ON orquestracao.entrega (status, agendar_para);`.
- Linha 160: `CREATE TABLE orquestracao.conversa_humana (`.
- Linha 176: `CREATE INDEX ON orquestracao.conversa_humana (status, prioridade);`.
- Linha 178: `CREATE TABLE orquestracao.mensagem_humana (`.
- Linha 189: `CREATE TABLE orquestracao.verificacao_contato (`.
- Linha 201: `CREATE TABLE orquestracao.sessao (`.
- Linha 213: `CREATE TABLE orquestracao.log_acesso (`.
- Linha 223: `CREATE INDEX ON orquestracao.log_acesso (ocorrido_em DESC);`.
- Linha 224: `CREATE TRIGGER log_acesso_so_insercao BEFORE UPDATE OR DELETE ON orquestracao.log_acesso`.
- Linha 227: `CREATE TABLE orquestracao.avaliacao_judge (`.
- **Validação e edição** Confira os objetos criados e privilégios no catálogo de um banco descartável. Mudança em esquema usa migração numerada nova, pois o migrador verifica o hash aplicado.

### `db/migracoes/0005_configuracao.sql`

Fonte: [db/migracoes/0005_configuracao.sql](../../db/migracoes/0005_configuracao.sql).

Executado pelo inicializador do banco. Evolui o esquema na sequência numérica.
- Linha 3: `CREATE TABLE configuracao.assunto (`.
- Linha 23: `CREATE TRIGGER assunto_atualizado_em BEFORE UPDATE ON configuracao.assunto`.
- Linha 26: `CREATE TABLE configuracao.agente (`.
- Linha 54: `CREATE VIEW configuracao.vw_agente AS`.
- Linha 59: `CREATE TABLE configuracao.codigo_registro (`.
- Linha 73: `CREATE TABLE configuracao.integracao (`.
- Linha 87: `CREATE TABLE configuracao.modelo_mensagem (`.
- Linha 97: `CREATE TRIGGER modelo_mensagem_atualizado_em BEFORE UPDATE ON configuracao.modelo_mensagem`.
- Linha 100: `CREATE TABLE configuracao.job (`.
- Linha 112: `CREATE TABLE configuracao.historico (`.
- Linha 123: `CREATE INDEX ON configuracao.historico (ocorrido_em DESC);`.
- Linha 124: `CREATE TRIGGER historico_so_insercao BEFORE UPDATE OR DELETE ON configuracao.historico`.
- **Validação e edição** Confira os objetos criados e privilégios no catálogo de um banco descartável. Mudança em esquema usa migração numerada nova, pois o migrador verifica o hash aplicado.

### `db/migracoes/0006_relatorio.sql`

Fonte: [db/migracoes/0006_relatorio.sql](../../db/migracoes/0006_relatorio.sql).

Executado pelo inicializador do banco. Evolui o esquema na sequência numérica.
- Linha 10: `CREATE OR REPLACE FUNCTION relatorio.grupo_minimo() RETURNS integer`.
- Linha 16: `CREATE OR REPLACE FUNCTION relatorio.protege(n numeric) RETURNS bigint`.
- Linha 21: `CREATE OR REPLACE FUNCTION relatorio.exibe(n numeric) RETURNS text`.
- Linha 26: `CREATE OR REPLACE FUNCTION relatorio.dias_uteis(inicio date, fim date) RETURNS integer`.
- Linha 34: `CREATE VIEW relatorio.vw_situacao_colaborador AS`.
- Linha 63: `CREATE VIEW relatorio.vw_absenteismo_mensal AS`.
- Linha 107: `CREATE VIEW relatorio.vw_atestados_status AS`.
- Linha 129: `CREATE VIEW relatorio.vw_casos_estado AS`.
- Linha 148: `CREATE VIEW relatorio.vw_alertas_abertos AS`.
- Linha 169: `CREATE VIEW relatorio.vw_ferias_proximas AS`.
- Linha 194: `CREATE VIEW relatorio.vw_sst_pendencias AS`.
- Linha 249: `CREATE VIEW relatorio.vw_fila_validacao_rh AS`.
- Linha 273: `CREATE VIEW relatorio.vw_entregas_status AS`.
- **Validação e edição** Confira os objetos criados e privilégios no catálogo de um banco descartável. Mudança em esquema usa migração numerada nova, pois o migrador verifica o hash aplicado.

### `db/migracoes/0007_relatorio_resumo_alertas.sql`

Fonte: [db/migracoes/0007_relatorio_resumo_alertas.sql](../../db/migracoes/0007_relatorio_resumo_alertas.sql).

Executado pelo inicializador do banco. Evolui o esquema na sequência numérica.
- Linha 4: `CREATE VIEW relatorio.vw_alertas_resumo AS`.
- **Validação e edição** Confira os objetos criados e privilégios no catálogo de um banco descartável. Mudança em esquema usa migração numerada nova, pois o migrador verifica o hash aplicado.

### `db/permissoes.sql`

Fonte: [db/permissoes.sql](../../db/permissoes.sql).

Executado pelo inicializador do banco. Reaplica os privilégios dos papéis.
- Linha 21: `REVOKE CREATE ON SCHEMA public FROM PUBLIC;`.
- Linha 24: `GRANT USAGE ON SCHEMA cadastro, afastamento, bem_estar, apoio, orquestracao, configuracao, relatorio TO a0_orquestrador;`.
- Linha 25: `GRANT SELECT ON ALL TABLES IN SCHEMA cadastro, afastamento, bem_estar, apoio, orquestracao, configuracao, relatorio TO a0_orquestrador;`.
- Linha 26: `GRANT INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA orquestracao, configuracao TO a0_orquestrador;`.
- Linha 27: `GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA orquestracao, configuracao, cadastro TO a0_orquestrador;`.
- Linha 29: `REVOKE UPDATE, DELETE ON orquestracao.caso_transicao, orquestracao.log_acesso, configuracao.historico FROM a0_orquestrador;`.
- Linha 30: `GRANT INSERT, UPDATE, DELETE ON cadastro.usuario, cadastro.usuario_setor, cadastro.profissional_saude,`.
- Linha 33: `GRANT UPDATE (email, email_confirmado_em, telefone, preferencia_aviso) ON cadastro.colaborador TO a0_orquestrador;`.
- Linha 35: `GRANT USAGE, CREATE ON SCHEMA langgraph TO a0_orquestrador;`.
- Linha 36: `GRANT ALL ON ALL TABLES IN SCHEMA langgraph TO a0_orquestrador;`.
- Linha 37: `GRANT ALL ON ALL SEQUENCES IN SCHEMA langgraph TO a0_orquestrador;`.
- Linha 38: `GRANT SELECT ON public.migracao_aplicada TO a0_orquestrador;`.
- Linha 40: `ALTER DEFAULT PRIVILEGES FOR ROLE a0_orquestrador IN SCHEMA langgraph GRANT ALL ON TABLES TO manutencao;`.
- Linha 41: `ALTER DEFAULT PRIVILEGES FOR ROLE a0_orquestrador IN SCHEMA langgraph GRANT ALL ON SEQUENCES TO manutencao;`.
- Linha 44: `GRANT USAGE ON SCHEMA cadastro, afastamento TO a1_recepcao;`.
- Linha 45: `GRANT SELECT ON ALL TABLES IN SCHEMA cadastro TO a1_recepcao;`.
- Linha 46: `GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA afastamento TO a1_recepcao;`.
- Linha 47: `GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA afastamento TO a1_recepcao;`.
- Linha 50: `GRANT USAGE ON SCHEMA cadastro, bem_estar, apoio TO a2_bem_estar;`.
- Linha 51: `GRANT SELECT ON ALL TABLES IN SCHEMA cadastro TO a2_bem_estar;`.
- Linha 52: `GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA bem_estar TO a2_bem_estar;`.
- Linha 53: `GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA bem_estar TO a2_bem_estar;`.
- Linha 54: `GRANT SELECT, INSERT ON apoio.solicitacao_epi TO a2_bem_estar;`.
- Linha 55: `GRANT USAGE, SELECT ON SEQUENCE apoio.solicitacao_epi_id_solicitacao_seq TO a2_bem_estar;`.
- Linha 58: `GRANT USAGE ON SCHEMA cadastro, afastamento, bem_estar, apoio, relatorio TO a3_apoio;`.
- Linha 59: `GRANT SELECT ON ALL TABLES IN SCHEMA cadastro, afastamento, bem_estar, relatorio TO a3_apoio;`.
- Linha 60: `GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA apoio TO a3_apoio;`.
- Linha 61: `GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA apoio TO a3_apoio;`.
- Linha 62: `REVOKE UPDATE, DELETE ON apoio.alerta_historico FROM a3_apoio;`.
- Linha 65: `GRANT USAGE ON SCHEMA relatorio TO rh_consulta;`.
- Linha 66: `GRANT SELECT ON ALL TABLES IN SCHEMA relatorio TO rh_consulta;`.
- Linha 69: `GRANT USAGE ON SCHEMA cadastro, afastamento, bem_estar, apoio, orquestracao, configuracao TO carga_dados;`.
- Linha 70: `GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA cadastro, afastamento, bem_estar, apoio, orquestracao, configuracao TO carga_dados;`.
- Linha 71: `GRANT USAGE, SELECT, UPDATE ON ALL SEQUENCES IN SCHEMA cadastro, afastamento, bem_estar, apoio, orquestracao, configuracao TO carga_dados;`.
- Linha 74: `GRANT USAGE ON SCHEMA public, cadastro, afastamento, bem_estar, apoio, orquestracao, configuracao, relatorio, langgraph TO manutencao;`.
- Linha 75: `GRANT SELECT ON ALL TABLES IN SCHEMA public, cadastro, afastamento, bem_estar, apoio, orquestracao, configuracao, relatorio, langgraph TO manutencao;`.
- Linha 76: `GRANT SELECT, USAGE, UPDATE ON ALL SEQUENCES IN SCHEMA public, cadastro, afastamento, bem_estar, apoio, orquestracao, configuracao, langgraph TO manutencao;`.
- Linha 77: `GRANT INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN SCHEMA cadastro, afastamento, bem_estar, apoio, orquestracao, configuracao, langgraph TO manutencao;`.
- **Validação e edição** Confira os objetos criados e privilégios no catálogo de um banco descartável. Mudança em esquema usa migração numerada nova, pois o migrador verifica o hash aplicado.

### `servicos/db_init/__init__.py`

Fonte: [servicos/db_init/__init__.py](../../servicos/db_init/__init__.py).

db_init — prepara o banco: papéis, migrações, permissões e dados fictícios. Executado uma vez pelo serviço `db-init` do compose (`python -m db_init`) e pelos testes. Usa o superusuário só para criar papéis, schemas e permissões; a carga roda com `carga_dados`.


### `servicos/db_init/__main__.py`

Fonte: [servicos/db_init/__main__.py](../../servicos/db_init/__main__.py).

db-init: papéis → migrações → permissões → data de referência → dados fictícios. Idempotente: pode rodar várias vezes. Termina com código 0 e a mensagem "carga concluída".

- **Importa no projeto** [pacotes/sinergia_comum/bd.py](../../pacotes/sinergia_comum/bd.py), [pacotes/sinergia_comum/config.py](../../pacotes/sinergia_comum/config.py), [pacotes/sinergia_comum/logs.py](../../pacotes/sinergia_comum/logs.py), [servicos/dados_ficticios/semear.py](../../servicos/dados_ficticios/semear.py), [servicos/db_init/migrar.py](../../servicos/db_init/migrar.py), [servicos/db_init/papeis.py](../../servicos/db_init/papeis.py).
- **Outros imports** `__future__`, `sqlalchemy`, `sqlalchemy.exc`, `sys`, `time`.
- **Validação** Use banco descartável e confira esquema, papéis e carga com `make teste-banco` e `make teste-dados`.
- `esperar_banco(engine, tentativas: int=30) → None` (22–31).
- `definir_data_referencia(con) → None` (34–42). Grava SINERGIA_DATA_REFERENCIA no banco (sinergia.hoje) para as visões usarem o mesmo 'hoje'.
- `main() → int` (45–57).

### `servicos/db_init/migrar.py`

Fonte: [servicos/db_init/migrar.py](../../servicos/db_init/migrar.py).

Aplica as migrações SQL de db/migracoes em ordem e as permissões. Cada arquivo aplicado fica em public.migracao_aplicada com o sha256. Se um arquivo já aplicado for alterado depois, é erro (crie uma migração nova). Execução: `python -m db_init.migrar`.

- **Importado por** [servicos/db_init/__main__.py](../../servicos/db_init/__main__.py), [testes/banco/test_estrutura.py](../../testes/banco/test_estrutura.py).
- **Importa no projeto** [pacotes/sinergia_comum/bd.py](../../pacotes/sinergia_comum/bd.py), [pacotes/sinergia_comum/logs.py](../../pacotes/sinergia_comum/logs.py), [servicos/db_init/papeis.py](../../servicos/db_init/papeis.py).
- **Outros imports** `__future__`, `hashlib`, `logging`, `pathlib`, `sqlalchemy`.
- **Referências de banco** `public.migracao_aplicada`.
- **Leituras SQL explícitas** `public.migracao_aplicada`.
- **Escritas SQL explícitas** `public.migracao_aplicada`.
- **Validação** Exercite os casos em [testes/banco/test_estrutura.py](../../testes/banco/test_estrutura.py).
- Classe `MigracaoAlterada` (21–22). 
- `_hash(caminho: Path) → str` (25–26).
- `_executar_arquivo(con: Connection, caminho: Path) → None` (29–30).
- `executar_sql(con: Connection, sql: str) → None` (33–37). Executa um script com vários comandos pelo cursor do psycopg, sem parâmetros (assim '%' no SQL não é tratado como marcador).
- `aplicar(con: Connection) → list[str]` (40–60).

### `servicos/db_init/papeis.py`

Fonte: [servicos/db_init/papeis.py](../../servicos/db_init/papeis.py).

Cria (ou atualiza a senha de) cada papel de banco da seção 6.3. Quem chama: db_init.__main__ (superusuário). Não grava tabelas, só papéis.

- **Importado por** [servicos/db_init/__main__.py](../../servicos/db_init/__main__.py), [servicos/db_init/migrar.py](../../servicos/db_init/migrar.py).
- **Importa no projeto** [pacotes/sinergia_comum/config.py](../../pacotes/sinergia_comum/config.py).
- **Outros imports** `__future__`, `sqlalchemy`.
- **Validação** Use banco descartável e confira esquema, papéis e carga com `make teste-banco` e `make teste-dados`.
- `criar_papeis(con: Connection) → None` (22–36).

### `servicos/db_init/restaurar.py`

Fonte: [servicos/db_init/restaurar.py](../../servicos/db_init/restaurar.py).

Restaura os dados de demonstração (seção 10.12). Só com AMBIENTE=desenvolvimento. 1. pg_dump do banco com o papel `manutencao` para PASTA_BACKUPS (volume `backups`). 2. Limpa os dados fictícios (mantém a configuração do painel) e grava de novo com o mesmo papel. Quem chama: `make restaurar-demo` e a página "Restaurar dados de demonstração" do admin.

- **Importado por** [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Importa no projeto** [pacotes/sinergia_comum/bd.py](../../pacotes/sinergia_comum/bd.py), [pacotes/sinergia_comum/config.py](../../pacotes/sinergia_comum/config.py), [pacotes/sinergia_comum/logs.py](../../pacotes/sinergia_comum/logs.py), [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [servicos/dados_ficticios/semear.py](../../servicos/dados_ficticios/semear.py).
- **Outros imports** `__future__`, `logging`, `os`, `pathlib`, `subprocess`, `sys`.
- **Validação** Use banco descartável e confira esquema, papéis e carga com `make teste-banco` e `make teste-dados`.
- `fazer_backup() → Path` (23–31).
- `restaurar() → dict` (34–47).

## Pacotes compartilhados


### `pacotes/sinergia_comum/__init__.py`

Fonte: [pacotes/sinergia_comum/__init__.py](../../pacotes/sinergia_comum/__init__.py).

sinergia_comum — utilidades compartilhadas por todos os serviços do SinergIA 2. Módulos: - config: leitura das variáveis de ambiente (.env) - tempo: "agora" e "hoje" do sistema, respeitando SINERGIA_DATA_REFERENCIA - bd: conexão ao PostgreSQL com o papel de cada serviço - cifra: Fernet para segredos guardados no banco (chaves de API, tokens) - protecao: remoção de CPF e senha de textos livres - logs: configuração padrão de logs


### `pacotes/sinergia_comum/bd.py`

Fonte: [pacotes/sinergia_comum/bd.py](../../pacotes/sinergia_comum/bd.py).

Conexão com o PostgreSQL usando o papel de cada serviço. Cada serviço conecta só com o seu papel (seção 6.3): o A0 usa `a0_orquestrador`, a carga usa `carga_dados`, a restauração usa `manutencao`. O superusuário só é usado pelo db-init para criar papéis e schemas.

- **Importado por** [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py), [servicos/dados_ficticios/semear.py](../../servicos/dados_ficticios/semear.py), [servicos/db_init/__main__.py](../../servicos/db_init/__main__.py), [servicos/db_init/migrar.py](../../servicos/db_init/migrar.py), [servicos/db_init/restaurar.py](../../servicos/db_init/restaurar.py), [testes/banco/conftest.py](../../testes/banco/conftest.py).
- **Importa no projeto** [pacotes/sinergia_comum/config.py](../../pacotes/sinergia_comum/config.py).
- **Outros imports** `__future__`, `sqlalchemy`, `urllib.parse`.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `url(papel: str | None=None, senha: str | None=None, driver: str='postgresql+psycopg') → str` (17–23).
- `url_psycopg(papel: str | None=None, senha: str | None=None) → str` (26–28). URL no formato aceito pelo psycopg puro (usado pelo checkpoint do LangGraph).
- `criar_engine(papel: str | None=None, **kw) → Engine` (31–34).

### `pacotes/sinergia_comum/cifra.py`

Fonte: [pacotes/sinergia_comum/cifra.py](../../pacotes/sinergia_comum/cifra.py).

Cifra simétrica (Fernet) para segredos guardados no banco. Usado pelo A0 para `configuracao.integracao.chave_cifrada` e `configuracao.agente.token_cifrado`. A chave vem de CHAVE_MESTRA. A interface só mostra a versão mascarada; nunca logar o valor.

- **Importado por** [servicos/a0/agentes/cadastro.py](../../servicos/a0/agentes/cadastro.py), [servicos/a0/llm.py](../../servicos/a0/llm.py), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py), [servicos/dados_ficticios/configuracao_inicial.py](../../servicos/dados_ficticios/configuracao_inicial.py), [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- **Importa no projeto** [pacotes/sinergia_comum/config.py](../../pacotes/sinergia_comum/config.py).
- **Outros imports** `__future__`, `cryptography.fernet`.
- **Referências de banco** `configuracao.agente`, `configuracao.integracao`.
- **Validação** Exercite os casos em [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- `_fernet() → Fernet` (14–18).
- `cifrar(texto: str) → str` (21–22).
- `decifrar(cifrado: str | None) → str` (25–31).
- `mascarar(segredo: str | None) → str` (34–40). Mostra só os 4 últimos caracteres: 'gsk_…a1b2'.

### `pacotes/sinergia_comum/config.py`

Fonte: [pacotes/sinergia_comum/config.py](../../pacotes/sinergia_comum/config.py).

Configuração lida das variáveis de ambiente. Quem chama: todos os serviços. Não lê nem grava tabelas. Os valores padrão servem só para desenvolvimento (senhas fáceis, ver README).

- **Importado por** [pacotes/sinergia_comum/bd.py](../../pacotes/sinergia_comum/bd.py), [pacotes/sinergia_comum/cifra.py](../../pacotes/sinergia_comum/cifra.py), [servicos/a0/api/agentes.py](../../servicos/a0/api/agentes.py), [servicos/a0/arquivos.py](../../servicos/a0/arquivos.py), [servicos/a0/entrega/email.py](../../servicos/a0/entrega/email.py), [servicos/a0/entrega/servico.py](../../servicos/a0/entrega/servico.py), [servicos/a0/principal.py](../../servicos/a0/principal.py), [servicos/a0/seguranca.py](../../servicos/a0/seguranca.py), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py), [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py), [servicos/dados_ficticios/configuracao_inicial.py](../../servicos/dados_ficticios/configuracao_inicial.py), [servicos/dados_ficticios/semear.py](../../servicos/dados_ficticios/semear.py), [servicos/db_init/__main__.py](../../servicos/db_init/__main__.py), [servicos/db_init/papeis.py](../../servicos/db_init/papeis.py), [servicos/db_init/restaurar.py](../../servicos/db_init/restaurar.py).
- **Outros imports** `__future__`, `dataclasses`, `os`.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `_env(nome: str, padrao: str='') → str` (13–14).
- Classe `Config` (18–54).  Métodos: `desenvolvimento` (53–54).
- `carregar() → Config` (57–59). Lê o ambiente a cada chamada (útil nos testes que mudam variáveis).

### `pacotes/sinergia_comum/json_html.py`

Fonte: [pacotes/sinergia_comum/json_html.py](../../pacotes/sinergia_comum/json_html.py).

JSON bonito e colorido em HTML (usado no console dos agentes e no monitor de tráfego do A0).

- **Importado por** [agentes_sim/agente_sim/servidor.py](../../agentes_sim/agente_sim/servidor.py), [servicos/a0/web/visual.py](../../servicos/a0/web/visual.py), [testes/unitarios/test_contratos.py](../../testes/unitarios/test_contratos.py).
- **Outros imports** `__future__`, `html`, `json`, `re`.
- **Validação** Exercite os casos em [testes/unitarios/test_contratos.py](../../testes/unitarios/test_contratos.py).
- `json_colorido(dados) → str` (12–31).

### `pacotes/sinergia_comum/logs.py`

Fonte: [pacotes/sinergia_comum/logs.py](../../pacotes/sinergia_comum/logs.py).

Logs padronizados (texto simples, uma linha por evento).

- **Importado por** [servicos/a0/principal.py](../../servicos/a0/principal.py), [servicos/db_init/__main__.py](../../servicos/db_init/__main__.py), [servicos/db_init/migrar.py](../../servicos/db_init/migrar.py), [servicos/db_init/restaurar.py](../../servicos/db_init/restaurar.py).
- **Outros imports** `__future__`, `logging`, `os`.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `configurar(nome: str) → logging.Logger` (9–19).

### `pacotes/sinergia_comum/protecao.py`

Fonte: [pacotes/sinergia_comum/protecao.py](../../pacotes/sinergia_comum/protecao.py).

Proteção de dados em texto livre (LGPD). Antes de qualquer chamada ao LLM ou gravação de mensagem, o A0 troca CPF por "[CPF removido]" e senha por "senha: [removida]" (seção 10.3).

- **Importado por** [servicos/a0/chat_rh/servico.py](../../servicos/a0/chat_rh/servico.py), [servicos/a0/entrega/servico.py](../../servicos/a0/entrega/servico.py), [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py), [servicos/a0/grafo/mensagens.py](../../servicos/a0/grafo/mensagens.py), [servicos/a0/llm.py](../../servicos/a0/llm.py), [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- **Outros imports** `__future__`, `re`.
- **Validação** Exercite os casos em [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- `remover_dados_sensiveis(texto: str) → str` (15–19).

### `pacotes/sinergia_comum/tempo.py`

Fonte: [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py).

Relógio do sistema. Se SINERGIA_DATA_REFERENCIA (AAAA-MM-DD) estiver definida, todo "hoje" do sistema usa essa data com a hora real (decisão D12). Assim os dados fictícios e as regras de prazo ficam reproduzíveis. Fuso fixo America/Sao_Paulo.

- **Importado por** [servicos/a0/agendador/agenda.py](../../servicos/a0/agendador/agenda.py), [servicos/a0/agendador/jobs.py](../../servicos/a0/agendador/jobs.py), [servicos/a0/agentes/cadastro.py](../../servicos/a0/agentes/cadastro.py), [servicos/a0/agentes/cliente.py](../../servicos/a0/agentes/cliente.py), [servicos/a0/arquivos.py](../../servicos/a0/arquivos.py), [servicos/a0/autenticacao/rotas.py](../../servicos/a0/autenticacao/rotas.py), [servicos/a0/autenticacao/sessao.py](../../servicos/a0/autenticacao/sessao.py), [servicos/a0/chat_rh/servico.py](../../servicos/a0/chat_rh/servico.py), [servicos/a0/entrega/servico.py](../../servicos/a0/entrega/servico.py), [servicos/a0/web/dashboard.py](../../servicos/a0/web/dashboard.py), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py), [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py), [servicos/a0/web/visual.py](../../servicos/a0/web/visual.py), [servicos/dados_ficticios/gerador.py](../../servicos/dados_ficticios/gerador.py), [servicos/dados_ficticios/semear.py](../../servicos/dados_ficticios/semear.py), [servicos/db_init/restaurar.py](../../servicos/db_init/restaurar.py), [testes/unitarios/test_entrega.py](../../testes/unitarios/test_entrega.py).
- **Outros imports** `__future__`, `datetime`, `os`, `zoneinfo`.
- **Validação** Exercite os casos em [testes/unitarios/test_entrega.py](../../testes/unitarios/test_entrega.py).
- `data_referencia() → date | None` (17–19).
- `agora() → datetime` (22–27).
- `hoje() → date` (30–31).
- `iso(dt: datetime) → str` (34–38). ISO 8601 com fuso (-03:00), como pede o protocolo.

### `pacotes/sinergia_contratos/__init__.py`

Fonte: [pacotes/sinergia_contratos/__init__.py](../../pacotes/sinergia_contratos/__init__.py).

sinergia_contratos — envelope `sinergia/1` (seção 8), catálogo de ações e eventos. Usado pelo A0 e pelos agentes simulados (e, depois, pelos reais) para validar o que vai e volta.

- **Importado por** [agentes_sim/agente_sim/modelos.py](../../agentes_sim/agente_sim/modelos.py), [agentes_sim/agente_sim/servidor.py](../../agentes_sim/agente_sim/servidor.py), [servicos/a0/agentes/cliente.py](../../servicos/a0/agentes/cliente.py), [servicos/a0/agentes/resultados.py](../../servicos/a0/agentes/resultados.py), [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py), [testes/agentes/test_agente_sim.py](../../testes/agentes/test_agente_sim.py), [testes/unitarios/test_contratos.py](../../testes/unitarios/test_contratos.py), [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- **Importa no projeto** [pacotes/sinergia_contratos/catalogo.py](../../pacotes/sinergia_contratos/catalogo.py), [pacotes/sinergia_contratos/envelope.py](../../pacotes/sinergia_contratos/envelope.py).

### `pacotes/sinergia_contratos/catalogo.py`

Fonte: [pacotes/sinergia_contratos/catalogo.py](../../pacotes/sinergia_contratos/catalogo.py).

Catálogo de ações (seção 8.3), eventos (8.4) e estados do caso (10.5).

- **Importado por** [pacotes/sinergia_contratos/__init__.py](../../pacotes/sinergia_contratos/__init__.py), [pacotes/sinergia_contratos/envelope.py](../../pacotes/sinergia_contratos/envelope.py), [pacotes/sinergia_contratos/exportar.py](../../pacotes/sinergia_contratos/exportar.py).
- **Outros imports** `__future__`.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `acoes_do_agente(agente: str) → list[dict]` (48–50). Ações para o cartão do agente (GET /cartao).

### `pacotes/sinergia_contratos/envelope.py`

Fonte: [pacotes/sinergia_contratos/envelope.py](../../pacotes/sinergia_contratos/envelope.py).

Envelope `sinergia/1` (seção 8.1) em Pydantic v2. TAREFA vai do A0 ao agente; RESULTADO volta do agente ao A0. Campos extras são recusados (extra="forbid") para que erros de digitação apareçam logo, com mensagem clara.

- **Importado por** [pacotes/sinergia_contratos/__init__.py](../../pacotes/sinergia_contratos/__init__.py), [pacotes/sinergia_contratos/exportar.py](../../pacotes/sinergia_contratos/exportar.py).
- **Importa no projeto** [pacotes/sinergia_contratos/catalogo.py](../../pacotes/sinergia_contratos/catalogo.py).
- **Outros imports** `__future__`, `datetime`, `pydantic`, `typing`, `uuid`.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- Classe `_Base` (22–23). 
- Classe `Correlacao` (26–29). 
- Classe `Contexto` (32–36). 
- Classe `Para` (39–41). 
- Classe `Saida` (44–53). 
- Classe `Evento` (56–64).  Métodos: `_tipo_conhecido` (61–64).
- Classe `Decisao` (67–71). 
- Classe `Erro` (74–77). 
- Classe `_Envelope` (80–93).  Métodos: `_acao_conhecida` (90–93).
- Classe `Tarefa` (96–108).  Métodos: `_destino_certo` (102–108).
- Classe `Resultado` (111–129).  Métodos: `_coerente` (122–129).
- `nova_tarefa(acao: str, *, contexto: Contexto, payload: dict | None=None, id_caso: int | None=None, thread_id: str | None=None, registro_inicial: dict | None=None) → Tarefa` (132–137).
- `resultado_para(tarefa: Tarefa, *, status: str='OK', **campos) → Resultado` (140–142).

### `pacotes/sinergia_contratos/exportar.py`

Fonte: [pacotes/sinergia_contratos/exportar.py](../../pacotes/sinergia_contratos/exportar.py).

Exporta o JSON Schema do envelope para docs/contratos/ (`make contratos`).

- **Importa no projeto** [pacotes/sinergia_contratos/catalogo.py](../../pacotes/sinergia_contratos/catalogo.py), [pacotes/sinergia_contratos/envelope.py](../../pacotes/sinergia_contratos/envelope.py).
- **Outros imports** `json`, `pathlib`.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `main() → None` (12–19).

## Orquestrador A0


### `servicos/a0/__init__.py`

Fonte: [servicos/a0/__init__.py](../../servicos/a0/__init__.py).

Marcador do pacote, carregado na importação.


### `servicos/a0/admin/__init__.py`

Fonte: [servicos/a0/admin/__init__.py](../../servicos/a0/admin/__init__.py).

admin


### `servicos/a0/agendador/__init__.py`

Fonte: [servicos/a0/agendador/__init__.py](../../servicos/a0/agendador/__init__.py).

Agendador (APScheduler) dentro do A0 (seção 10.9).


### `servicos/a0/agendador/agenda.py`

Fonte: [servicos/a0/agendador/agenda.py](../../servicos/a0/agendador/agenda.py).

Agenda os jobs de configuracao.job no APScheduler (BackgroundScheduler, fuso America/Sao_Paulo). `reprogramar()` relê a tabela (chamado ao salvar no painel); `executar_agora(nome)` roda na hora.

- **Importado por** [servicos/a0/principal.py](../../servicos/a0/principal.py), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Importa no projeto** [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [servicos/a0/agendador/jobs.py](../../servicos/a0/agendador/jobs.py), [servicos/a0/bd.py](../../servicos/a0/bd.py).
- **Outros imports** `__future__`, `apscheduler.schedulers.background`, `apscheduler.triggers.cron`, `apscheduler.triggers.interval`, `logging`, `threading`.
- **Referências de banco** `configuracao.job`.
- **Leituras SQL explícitas** `configuracao.job`.
- **Escritas SQL explícitas** `configuracao.job`.
- **Cuidados na edição** Confira fuso, duplicação, janelas de entrega e falhas em chamadas recorrentes.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `gatilho(tipo: str, agendamento: str)` (24–27).
- `executar(nome: str) → str` (30–47). Roda o job (um de cada vez por nome) e grava o resultado.
- `reprogramar() → None` (50–61).
- `proxima_execucao(nome: str)` (64–68).
- `iniciar() → None` (71–76).
- `parar() → None` (79–81).

### `servicos/a0/agendador/jobs.py`

Fonte: [servicos/a0/agendador/jobs.py](../../servicos/a0/agendador/jobs.py).

Jobs do agendador. Cada função devolve um texto curto com o que fez (vai para configuracao.job). Tabelas: orquestracao.entrega, tarefa_agente, caso, caso_transicao, sessao, verificacao_contato.

- **Importado por** [servicos/a0/agendador/agenda.py](../../servicos/a0/agendador/agenda.py).
- **Importa no projeto** [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [servicos/a0/agentes/cliente.py](../../servicos/a0/agentes/cliente.py), [servicos/a0/agentes/resultados.py](../../servicos/a0/agentes/resultados.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/casos/estados.py](../../servicos/a0/casos/estados.py), [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py), [servicos/a0/entrega/servico.py](../../servicos/a0/entrega/servico.py), [servicos/a0/modelos_mensagem.py](../../servicos/a0/modelos_mensagem.py), [servicos/a0/parametros.py](../../servicos/a0/parametros.py).
- **Outros imports** `__future__`, `datetime`.
- **Referências de banco** `cadastro.colaborador`, `cadastro.usuario`, `configuracao.job`, `orquestracao.caso`, `orquestracao.caso_transicao`, `orquestracao.entrega`, `orquestracao.sessao`, `orquestracao.verificacao_contato`.
- **Leituras SQL explícitas** `cadastro.colaborador`, `cadastro.usuario`, `orquestracao.caso`, `orquestracao.caso_transicao`, `orquestracao.sessao`, `orquestracao.verificacao_contato`.
- **Escritas SQL explícitas** `orquestracao.sessao`, `orquestracao.verificacao_contato`.
- **Cuidados na edição** Confira fuso, duplicação, janelas de entrega e falhas em chamadas recorrentes.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `job_entregas() → str` (20–22).
- `job_assincronas() → str` (25–27).
- `job_confirmacoes() → str` (30–64). Casos RECEBIDO sem conferência: lembrete em 24 h, escala ao RH em 72 h. Também encerra no retorno.
- `_rodar_agente(acao: str, payload: dict) → str` (67–74).
- `job_rotina_a3() → str` (77–78).
- `job_lembretes_pausa() → str` (81–83).
- `job_recomendacao() → str` (86–87).
- `job_limpeza() → str` (90–93).

### `servicos/a0/agentes/__init__.py`

Fonte: [servicos/a0/agentes/__init__.py](../../servicos/a0/agentes/__init__.py).

agentes


### `servicos/a0/agentes/cadastro.py`

Fonte: [servicos/a0/agentes/cadastro.py](../../servicos/a0/agentes/cadastro.py).

Cadastro dos agentes (decisão D6): registro com código, aprovação pelo admin, sinal de vida, token. Tabelas: configuracao.agente (conexão, token cifrado, cartão), configuracao.codigo_registro, configuracao.historico. O token só é devolvido ao agente uma vez; aqui fica cifrado (Fernet).

- **Importado por** [servicos/a0/agentes/cliente.py](../../servicos/a0/agentes/cliente.py), [servicos/a0/api/agentes.py](../../servicos/a0/api/agentes.py), [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py).
- **Importa no projeto** [pacotes/sinergia_comum/cifra.py](../../pacotes/sinergia_comum/cifra.py), [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [servicos/a0/auditoria.py](../../servicos/a0/auditoria.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/seguranca.py](../../servicos/a0/seguranca.py).
- **Outros imports** `__future__`, `datetime`, `hmac`, `json`.
- **Referências de banco** `configuracao.agente`, `configuracao.codigo_registro`, `configuracao.historico`, `configuracao.vw_agente`.
- **Leituras SQL explícitas** `configuracao.agente`, `configuracao.codigo_registro`, `configuracao.vw_agente`.
- **Escritas SQL explícitas** `configuracao.agente`, `configuracao.codigo_registro`.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- Classe `CadastroRecusado` (19–20). 
- `listar() → list[dict]` (23–24).
- `obter(agente: str) → dict | None` (27–28).
- `_codigo_valido(codigo: str, agente: str, con) → dict | None` (31–34).
- `registrar(codigo: str, cartao: dict, endereco: dict) → dict` (37–64).
- `agente_do_token(token: str | None, agente: str | None=None) → str | None` (67–75). Descobre qual agente é dono do token (comparação em tempo constante).
- `sinal(agente: str, dados: dict) → str` (78–83).
- `aprovar(agente: str, quem: str) → None` (86–92).
- `desativar(agente: str, quem: str) → None` (95–98).
- `reativar(agente: str, quem: str) → None` (101–104).
- `editar(agente: str, campos: dict, quem: str) → None` (111–117).
- `gerar_codigo(quem: str, agente: str | None, validade_h: int=24) → str` (120–128).
- `token(agente: str) → str` (131–132).
- `url_base(ag: dict) → str` (135–136).

### `servicos/a0/agentes/cliente.py`

Fonte: [servicos/a0/agentes/cliente.py](../../servicos/a0/agentes/cliente.py).

Cliente REST dos agentes: envia a TAREFA (POST /tarefas) e registra tudo no monitor de tráfego. Resposta 200 = síncrona (RESULTADO na hora); 202 = assíncrona (o RESULTADO chega depois em POST /agentes/resultados). Repete só em erro de rede, até `tentativas` vezes, com o mesmo id_mensagem. Tabelas: orquestracao.tarefa_agente (grava), configuracao.agente (lê).

- **Importado por** [servicos/a0/agendador/jobs.py](../../servicos/a0/agendador/jobs.py), [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py), [servicos/a0/chat_rh/servico.py](../../servicos/a0/chat_rh/servico.py), [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py), [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py), [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py), [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py).
- **Importa no projeto** [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [pacotes/sinergia_contratos/__init__.py](../../pacotes/sinergia_contratos/__init__.py), [servicos/a0/agentes/cadastro.py](../../servicos/a0/agentes/cadastro.py), [servicos/a0/bd.py](../../servicos/a0/bd.py).
- **Outros imports** `__future__`, `dataclasses`, `datetime`, `httpx`, `json`, `logging`, `pydantic`, `time`.
- **Referências de banco** `configuracao.agente`, `orquestracao.tarefa_agente`.
- **Escritas SQL explícitas** `orquestracao.tarefa_agente`.
- **Cuidados na edição** Preserve identificadores, correlação e tratamento de reenvios. Confira efeitos sobre casos, entregas e reações assíncronas.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- Classe `Despacho` (29–42).  Métodos: `ok` (41–42).
- `_registrar(tarefa: dict, id_caso, thread_id, **campos) → None` (45–49).
- `_atualizar(id_mensagem: str, **campos) → None` (52–56).
- `despachar(acao: str, *, contexto: dict, payload: dict | None=None, id_caso: int | None=None, thread_id: str | None=None, registro_inicial: dict | None=None, teste: bool=False) → Despacho` (59–122).
- `_json_seguro(resposta: httpx.Response)` (125–129).
- `testar_conexao(agente: str) → dict` (132–149). Botão "Testar conexão": GET /saude e /cartao do agente.

### `servicos/a0/agentes/resultados.py`

Fonte: [servicos/a0/agentes/resultados.py](../../servicos/a0/agentes/resultados.py).

Recebe RESULTADOs assíncronos (POST /agentes/resultados), idempotente por id_mensagem. Depois de gravar, entrega ao processador de casos (retoma o grafo da conversa ou aplica direto). Tabelas: orquestracao.tarefa_agente.

- **Importado por** [servicos/a0/agendador/jobs.py](../../servicos/a0/agendador/jobs.py), [servicos/a0/api/agentes.py](../../servicos/a0/api/agentes.py), [testes/integracao/test_nucleo.py](../../testes/integracao/test_nucleo.py).
- **Importa no projeto** [pacotes/sinergia_contratos/__init__.py](../../pacotes/sinergia_contratos/__init__.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py).
- **Outros imports** `__future__`, `json`, `logging`, `pydantic`.
- **Referências de banco** `orquestracao.tarefa_agente`.
- **Leituras SQL explícitas** `orquestracao.tarefa_agente`.
- **Escritas SQL explícitas** `orquestracao.tarefa_agente`.
- **Cuidados na edição** Preserve identificadores, correlação e tratamento de reenvios. Confira efeitos sobre casos, entregas e reações assíncronas.
- **Validação** Exercite os casos em [testes/integracao/test_nucleo.py](../../testes/integracao/test_nucleo.py).
- Classe `ResultadoRecusado` (20–23).  Métodos: `__init__` (21–23).
- `receber(dados: dict, agente: str) → dict` (26–57).
- `expirar_vencidas() → list[dict]` (60–69). Job `assincronas`: marca EXPIRADA quem passou do prazo e devolve as tarefas para avisar quem esperava.

### `servicos/a0/api/__init__.py`

Fonte: [servicos/a0/api/__init__.py](../../servicos/a0/api/__init__.py).

api


### `servicos/a0/api/agentes.py`

Fonte: [servicos/a0/api/agentes.py](../../servicos/a0/api/agentes.py).

API REST para os agentes: cadastro, sinal de vida, resultados assíncronos e download de anexos. Autenticação por `Authorization: Bearer <token do agente>` (sem sessão nem CSRF).

- **Importado por** [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py), [servicos/a0/principal.py](../../servicos/a0/principal.py), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py).
- **Importa no projeto** [pacotes/sinergia_comum/config.py](../../pacotes/sinergia_comum/config.py), [servicos/a0/agentes/cadastro.py](../../servicos/a0/agentes/cadastro.py), [servicos/a0/agentes/resultados.py](../../servicos/a0/agentes/resultados.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/seguranca.py](../../servicos/a0/seguranca.py).
- **Outros imports** `__future__`, `fastapi`, `fastapi.responses`, `pathlib`.
- **Referências de banco** `configuracao.agente`, `orquestracao.arquivo`.
- **Leituras SQL explícitas** `configuracao.agente`, `orquestracao.arquivo`.
- **Validação** Exercite a rota pelo perfil autorizado e confira sucesso, erro de entrada e autorização.
- `_bearer(request: Request) → str | None` (20–22).
- `registrar(request: Request)` (26–31). Rota `rotas.post('/agentes/registrar')`.
- `sinal(agente: str, request: Request)` (35–39). Rota `rotas.post('/agentes/{agente}/sinal')`.
- `receber_resultado(request: Request)` (43–56). Rota `rotas.post('/agentes/resultados')`.
- `link_arquivo(id_arquivo: int) → str` (59–61). Link temporário (15 min) para o agente baixar o anexo.
- `baixar_arquivo(id_arquivo: int, token: str='')` (65–74). Rota `rotas.get('/arquivos/{id_arquivo}')`.

### `servicos/a0/arquivos.py`

Fonte: [servicos/a0/arquivos.py](../../servicos/a0/arquivos.py).

Anexos enviados pelas pessoas (orquestracao.arquivo + volume `arquivos`). Aceita JPG, PNG, WEBP e PDF até `tamanho_max_arquivo_mb`. SVG enviado por pessoas é recusado (pode conter script); os SVG do histórico de demonstração foram gerados pelo próprio seed.

- **Importado por** [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py), [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py).
- **Importa no projeto** [pacotes/sinergia_comum/config.py](../../pacotes/sinergia_comum/config.py), [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/parametros.py](../../servicos/a0/parametros.py).
- **Outros imports** `__future__`, `fastapi`, `fastapi.responses`, `hashlib`, `pathlib`, `uuid`.
- **Referências de banco** `orquestracao.arquivo`.
- **Leituras SQL explícitas** `orquestracao.arquivo`.
- **Escritas SQL explícitas** `orquestracao.arquivo`.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `salvar(arquivo: UploadFile, id_usuario: int) → dict` (23–40).
- `servir(id_arquivo: int) → FileResponse` (43–53).

### `servicos/a0/auditoria.py`

Fonte: [servicos/a0/auditoria.py](../../servicos/a0/auditoria.py).

Registro de acesso (orquestracao.log_acesso) e histórico de alterações (configuracao.historico). Segredos nunca entram aqui: quem chama passa os valores já mascarados.

- **Importado por** [servicos/a0/agentes/cadastro.py](../../servicos/a0/agentes/cadastro.py), [servicos/a0/autenticacao/rotas.py](../../servicos/a0/autenticacao/rotas.py), [servicos/a0/chat_rh/servico.py](../../servicos/a0/chat_rh/servico.py), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py), [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py), [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py).
- **Importa no projeto** [servicos/a0/bd.py](../../servicos/a0/bd.py).
- **Outros imports** `__future__`, `json`.
- **Referências de banco** `configuracao.historico`, `orquestracao.log_acesso`.
- **Escritas SQL explícitas** `configuracao.historico`, `orquestracao.log_acesso`.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `acesso(evento: str, *, id_usuario: int | None=None, login: str | None=None, detalhe: dict | None=None, ip: str | None=None, con=None) → None` (13–17).
- `historico(quem: str, objeto: str, acao: str, *, chave: str | None=None, antes=None, depois=None, con=None) → None` (20–25).

### `servicos/a0/autenticacao/__init__.py`

Fonte: [servicos/a0/autenticacao/__init__.py](../../servicos/a0/autenticacao/__init__.py).

Autenticação e permissões do frontend (seção 10.2).


### `servicos/a0/autenticacao/permissoes.py`

Fonte: [servicos/a0/autenticacao/permissoes.py](../../servicos/a0/autenticacao/permissoes.py).

Autorização no servidor (por perfil e recurso) e proteção CSRF. - `usuario_atual(request)`: o usuário da sessão (carregado pelo middleware) ou None. - `exigir(*perfis)`: dependência que devolve o usuário ou responde 401/403. - `csrf`: dependência de roteador; confere o token em todo POST/PUT/PATCH/DELETE. Regras de dados (gestor só vê os seus setores, grupo mínimo, nunca CID) ficam nas consultas.

- **Importado por** [servicos/a0/autenticacao/rotas.py](../../servicos/a0/autenticacao/rotas.py), [servicos/a0/principal.py](../../servicos/a0/principal.py), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py), [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py), [servicos/a0/web/dashboard.py](../../servicos/a0/web/dashboard.py), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py), [servicos/a0/web/inicio.py](../../servicos/a0/web/inicio.py), [servicos/a0/web/mensagens.py](../../servicos/a0/web/mensagens.py), [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py), [servicos/a0/web/rh_chat.py](../../servicos/a0/web/rh_chat.py), [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py).
- **Outros imports** `__future__`, `fastapi`, `hmac`.
- **Cuidados na edição** Preserve a validação de identidade e escopo, e teste o caminho autorizado e as recusas.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- Classe `PrecisaEntrar` (19–20). Sem sessão: páginas vão para /entrar; HTMX recebe HX-Redirect.
- Classe `PrecisaCompletar` (23–27). Sessão válida, mas falta trocar a senha ou aceitar o aviso de privacidade. Métodos: `__init__` (26–27).
- `usuario_atual(request: Request) → dict | None` (30–31).
- `exigir(*perfis: str, permitir_pendente: bool=False)` (34–48).
- `csrf(request: Request) → None` (51–62).

### `servicos/a0/autenticacao/rotas.py`

Fonte: [servicos/a0/autenticacao/rotas.py](../../servicos/a0/autenticacao/rotas.py).

Rotas de entrada: login, sair, aviso de privacidade e troca de senha. Tabelas: cadastro.usuario (falhas, bloqueio, aceite, senha), orquestracao.sessao, orquestracao.log_acesso. Mesma mensagem para senha errada, usuário inexistente e conta bloqueada (não revela quem existe).

- **Importado por** [servicos/a0/principal.py](../../servicos/a0/principal.py).
- **Importa no projeto** [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [servicos/a0/auditoria.py](../../servicos/a0/auditoria.py), [servicos/a0/autenticacao/permissoes.py](../../servicos/a0/autenticacao/permissoes.py), [servicos/a0/autenticacao/senhas.py](../../servicos/a0/autenticacao/senhas.py), [servicos/a0/autenticacao/sessao.py](../../servicos/a0/autenticacao/sessao.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/parametros.py](../../servicos/a0/parametros.py), [servicos/a0/seguranca.py](../../servicos/a0/seguranca.py), [servicos/a0/web/visual.py](../../servicos/a0/web/visual.py).
- **Outros imports** `__future__`, `datetime`, `fastapi`, `fastapi.responses`.
- **Referências de banco** `cadastro.usuario`, `orquestracao.log_acesso`, `orquestracao.sessao`.
- **Leituras SQL explícitas** `cadastro.usuario`.
- **Escritas SQL explícitas** `cadastro.usuario`.
- **Cuidados na edição** Preserve a validação de identidade e escopo, e teste o caminho autorizado e as recusas.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `_ip(request: Request) → str | None` (24–25).
- `_cookie_seguro(request: Request) → bool` (28–29).
- `tela_entrar(request: Request, proximo: str='/')` (33–39). Rota `rotas.get('/entrar')`.
- `entrar(request: Request, login: str=Form(...), senha: str=Form(...), proximo: str=Form('/'))` (43–77). Rota `rotas.post('/entrar')`.
- `sair(request: Request)` (81–88). Rota `rotas.post('/sair')`.
- `tela_privacidade(request: Request, u: dict=Depends(exigir(permitir_pendente=True)))` (92–93). Rota `rotas.get('/privacidade')`.
- `aceitar_privacidade(request: Request, u: dict=Depends(exigir(permitir_pendente=True)))` (97–102). Rota `rotas.post('/privacidade')`.
- `tela_trocar_senha(request: Request, u: dict=Depends(exigir(permitir_pendente=True)))` (106–107). Rota `rotas.get('/trocar-senha')`.
- `trocar_senha(request: Request, atual: str=Form(...), nova: str=Form(...), confirmacao: str=Form(...), u: dict=Depends(exigir(permitir_pendente=True)))` (111–130). Rota `rotas.post('/trocar-senha')`.

### `servicos/a0/autenticacao/senhas.py`

Fonte: [servicos/a0/autenticacao/senhas.py](../../servicos/a0/autenticacao/senhas.py).

Senhas com Argon2id (argon2-cffi).

- **Importado por** [servicos/a0/autenticacao/rotas.py](../../servicos/a0/autenticacao/rotas.py), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Outros imports** `argon2`, `argon2.exceptions`.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `gerar_hash(senha: str) → str` (11–12).
- `conferir(hash_salvo: str | None, senha: str) → bool` (15–19).
- `senha_aceitavel(senha: str) → str | None` (22–28). Devolve o motivo da recusa, ou None se a senha serve.

### `servicos/a0/autenticacao/sessao.py`

Fonte: [servicos/a0/autenticacao/sessao.py](../../servicos/a0/autenticacao/sessao.py).

Sessões no servidor (orquestracao.sessao). O cookie guarda um valor aleatório; o banco, só o sha256. Quem chama: login (criar), middleware (carregar), sair (encerrar), limpeza (job).

- **Importado por** [servicos/a0/autenticacao/rotas.py](../../servicos/a0/autenticacao/rotas.py), [servicos/a0/principal.py](../../servicos/a0/principal.py), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Importa no projeto** [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/parametros.py](../../servicos/a0/parametros.py), [servicos/a0/seguranca.py](../../servicos/a0/seguranca.py).
- **Outros imports** `__future__`, `datetime`.
- **Referências de banco** `cadastro.usuario`, `cadastro.usuario_setor`, `orquestracao.sessao`.
- **Leituras SQL explícitas** `cadastro.usuario`, `cadastro.usuario_setor`, `orquestracao.sessao`.
- **Escritas SQL explícitas** `orquestracao.sessao`.
- **Cuidados na edição** Preserve a validação de identidade e escopo, e teste o caminho autorizado e as recusas.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `criar(id_usuario: int, ip: str | None, agente_usuario: str | None) → tuple[str, str]` (17–24).
- `carregar(valor: str | None) → dict | None` (27–43).
- `encerrar(valor: str | None) → None` (46–48).
- `encerrar_do_usuario(id_usuario: int) → None` (51–52).

### `servicos/a0/bd.py`

Fonte: [servicos/a0/bd.py](../../servicos/a0/bd.py).

Acesso ao banco pelo A0 (papel a0_orquestrador), com SQLAlchemy core. Funções curtas para as rotas e serviços: `linhas`, `linha`, `valor`, `executar` e o contexto `transacao()` quando várias escritas precisam ir juntas.

- **Importado por** [servicos/a0/agendador/agenda.py](../../servicos/a0/agendador/agenda.py), [servicos/a0/agendador/jobs.py](../../servicos/a0/agendador/jobs.py), [servicos/a0/agentes/cadastro.py](../../servicos/a0/agentes/cadastro.py), [servicos/a0/agentes/cliente.py](../../servicos/a0/agentes/cliente.py), [servicos/a0/agentes/resultados.py](../../servicos/a0/agentes/resultados.py), [servicos/a0/api/agentes.py](../../servicos/a0/api/agentes.py), [servicos/a0/arquivos.py](../../servicos/a0/arquivos.py), [servicos/a0/auditoria.py](../../servicos/a0/auditoria.py), [servicos/a0/autenticacao/rotas.py](../../servicos/a0/autenticacao/rotas.py), [servicos/a0/autenticacao/sessao.py](../../servicos/a0/autenticacao/sessao.py), [servicos/a0/casos/estados.py](../../servicos/a0/casos/estados.py), [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py), [servicos/a0/chat_rh/servico.py](../../servicos/a0/chat_rh/servico.py), [servicos/a0/entrega/email.py](../../servicos/a0/entrega/email.py), [servicos/a0/entrega/servico.py](../../servicos/a0/entrega/servico.py), [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py), [servicos/a0/grafo/mensagens.py](../../servicos/a0/grafo/mensagens.py), [servicos/a0/llm.py](../../servicos/a0/llm.py), [servicos/a0/modelos_mensagem.py](../../servicos/a0/modelos_mensagem.py), [servicos/a0/parametros.py](../../servicos/a0/parametros.py), [servicos/a0/principal.py](../../servicos/a0/principal.py), [servicos/a0/roteamento/assuntos.py](../../servicos/a0/roteamento/assuntos.py), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py), [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py), [servicos/a0/web/dashboard.py](../../servicos/a0/web/dashboard.py), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py), [servicos/a0/web/mensagens.py](../../servicos/a0/web/mensagens.py), [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py), [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py), [servicos/a0/web/visual.py](../../servicos/a0/web/visual.py), [testes/e2e/conftest.py](../../testes/e2e/conftest.py), [testes/integracao/test_agendador_chat_rh.py](../../testes/integracao/test_agendador_chat_rh.py), [testes/integracao/test_nucleo.py](../../testes/integracao/test_nucleo.py), [testes/integracao/test_paineis.py](../../testes/integracao/test_paineis.py).
- **Importa no projeto** [pacotes/sinergia_comum/bd.py](../../pacotes/sinergia_comum/bd.py).
- **Outros imports** `__future__`, `contextlib`, `functools`, `sqlalchemy`.
- **Validação** Exercite os casos em [testes/integracao/test_agendador_chat_rh.py](../../testes/integracao/test_agendador_chat_rh.py), [testes/integracao/test_nucleo.py](../../testes/integracao/test_nucleo.py), [testes/integracao/test_paineis.py](../../testes/integracao/test_paineis.py).
- `engine() → Engine` (17–18).
- `transacao()` (22–24).
- `linhas(sql: str, con: Connection | None=None, **p) → list[dict]` (27–32).
- `linha(sql: str, con: Connection | None=None, **p) → dict | None` (35–37).
- `valor(sql: str, con: Connection | None=None, **p)` (40–42).
- `executar(sql: str, con: Connection | None=None, **p) → int` (45–49).

### `servicos/a0/casos/__init__.py`

Fonte: [servicos/a0/casos/__init__.py](../../servicos/a0/casos/__init__.py).

Casos de atestado: máquina de estados, tabela evento → ações e aplicação dos RESULTADOs.


### `servicos/a0/casos/estados.py`

Fonte: [servicos/a0/casos/estados.py](../../servicos/a0/casos/estados.py).

Máquina de estados do caso (seção 10.5) como DADOS. TRANSICOES[(de, para)] = quem pode mover. Transição fora da tabela é recusada e registrada em orquestracao.caso_transicao com aceita=false (para auditoria).

- **Importado por** [servicos/a0/agendador/jobs.py](../../servicos/a0/agendador/jobs.py), [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py), [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py), [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py), [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- **Importa no projeto** [servicos/a0/bd.py](../../servicos/a0/bd.py).
- **Outros imports** `__future__`, `json`, `logging`.
- **Referências de banco** `orquestracao.caso`, `orquestracao.caso_transicao`.
- **Leituras SQL explícitas** `orquestracao.caso`.
- **Escritas SQL explícitas** `orquestracao.caso`, `orquestracao.caso_transicao`.
- **Validação** Exercite os casos em [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- Classe `TransicaoProibida` (37–38). 
- `permitida(de: str | None, para: str, quem: str) → bool` (41–42).
- `mover(con, id_caso: int, para: str, quem: str, motivo: str | None=None, usou_llm: bool=False) → bool` (45–59). Move o caso. Mesmo estado = nada a fazer (True). Proibida = registra recusa e devolve False.
- `abrir(con, id_colaborador: int, origem: str, registro_inicial: dict, id_conversa: int | None=None, id_arquivo: int | None=None) → int` (62–73).

### `servicos/a0/casos/eventos.py`

Fonte: [servicos/a0/casos/eventos.py](../../servicos/a0/casos/eventos.py).

Tabela evento → ações (seção 8.4) como DADOS. Cada evento de um RESULTADO vira uma lista de Reações: chamar um agente (com o payload montado a partir do caso) ou executar uma ação interna do A0. `condicao` decide se a reação vale para o caso. Os testes conferem cada linha desta tabela.

- **Importado por** [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py), [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py), [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- **Outros imports** `__future__`, `collections.abc`, `dataclasses`.
- **Validação** Exercite os casos em [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- `_periodo(ctx: Ctx) → dict` (16–18).
- `_id_atestado(ctx: Ctx)` (21–23).
- `_p_abrir(ctx: Ctx) → dict` (26–29).
- `_p_verificar(ctx: Ctx) → dict` (32–34).
- `_p_avisar(tipo: str | Callable[[Ctx], str]) → Callable[[Ctx], dict]` (40–48).
- `_tipo_decisao(ctx: Ctx) → str` (51–52).
- `_caso_validado(ctx: Ctx) → bool` (55–56).
- `_decisao_validar(ctx: Ctx) → bool` (59–60).
- Classe `Reacao` (64–69). 
- `reacoes(evento: dict, ctx_base: Ctx) → list[tuple[Reacao, dict]]` (94–101). Reações que valem para este evento, já com o payload montado.

### `servicos/a0/casos/processador.py`

Fonte: [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py).

Aplica os RESULTADOs dos agentes: estado do caso, dados do atestado, saídas (entregas) e eventos. Fluxo de `aplicar()`: 1. marca a tarefa como aplicada (idempotência: um RESULTADO nunca é aplicado duas vezes); 2. atualiza o caso (dados_atestado, divergências, situação, nº do atestado) e propõe o estado (o A0 valida na máquina de estados — transição proibida é recusada e registrada); 3. roda as regras de entrada de estado do próprio A0 (SEM_PENDENCIAS → EM_ACOMPANHAMENTO, DIVERGENCIA → decisão → ESCALADO, ESCALADO → caixa do RH); 4. grava as entregas das saídas (as do chat voltam para o grafo mostrar na conversa); 5. depois do commit, executa as reações da tabela de eventos em segundo plano. Tabelas: orquestracao.caso, caso_transicao, tarefa_agente, entrega, conversa_humana, decisao.

- **Importado por** [servicos/a0/agendador/jobs.py](../../servicos/a0/agendador/jobs.py), [servicos/a0/agentes/resultados.py](../../servicos/a0/agentes/resultados.py), [servicos/a0/chat_rh/servico.py](../../servicos/a0/chat_rh/servico.py), [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py), [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py), [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py), [testes/unitarios/test_llm.py](../../testes/unitarios/test_llm.py), [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- **Importa no projeto** [servicos/a0/agentes/cliente.py](../../servicos/a0/agentes/cliente.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/casos/estados.py](../../servicos/a0/casos/estados.py), [servicos/a0/casos/eventos.py](../../servicos/a0/casos/eventos.py), [servicos/a0/entrega/servico.py](../../servicos/a0/entrega/servico.py), [servicos/a0/fundo.py](../../servicos/a0/fundo.py), [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py), [servicos/a0/llm.py](../../servicos/a0/llm.py).
- **Outros imports** `__future__`, `json`, `logging`.
- **Referências de banco** `cadastro.usuario`, `orquestracao.caso`, `orquestracao.conversa_humana`, `orquestracao.decisao`, `orquestracao.mensagem_humana`, `orquestracao.tarefa_agente`.
- **Leituras SQL explícitas** `cadastro.usuario`, `orquestracao.caso`, `orquestracao.tarefa_agente`.
- **Escritas SQL explícitas** `orquestracao.caso`, `orquestracao.conversa_humana`, `orquestracao.decisao`, `orquestracao.mensagem_humana`, `orquestracao.tarefa_agente`.
- **Cuidados na edição** Preserve identificadores, correlação e tratamento de reenvios. Confira efeitos sobre casos, entregas e reações assíncronas.
- **Validação** Exercite os casos em [testes/unitarios/test_llm.py](../../testes/unitarios/test_llm.py), [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- `tarefa(id_mensagem: str) → dict | None` (28–29).
- `caso(id_caso: int, con=None) → dict | None` (32–33).
- `_atualizar_caso(con, id_caso: int, payload: dict) → None` (36–60). Guarda no caso o que o agente devolveu (D10: os agentes simulados não gravam nas tabelas deles).
- `_abrir_conversa_rh(con, id_caso: int, assunto: str, texto: str, prioridade: str='ALTA') → int` (64–72).
- `decidir_divergencia(c: dict, resultado: dict) → tuple[str, bool, str | None]` (75–88). Exceção (D11): o LLM principal escreve a justificativa; sem LLM, a regra de reserva escala sempre.
- `regras_de_entrada(con, id_caso: int, resultado: dict) → None` (91–109). Regras do próprio A0 ao entrar em certos estados (podem encadear).
- `aplicar(t: dict, resultado: dict, *, chat: dict | None=None, seguir_em_fundo: bool=True) → dict` (113–164). Aplica o RESULTADO da tarefa `t` (linha de tarefa_agente). `chat` = {id_conversa, id_usuario} se veio da conversa.
- `executar_reacoes(lista: list, id_caso: int | None, tarefa_origem: dict) → None` (167–181). Chama os agentes das reações (uma de cada vez, na ordem da tabela) e aplica os resultados síncronos.
- `_notificar_fila_rh(con, ctx)` (185–188).
- `_manter_novo(con, ctx)` (191–192).
- `_registrar_baixa(con, ctx)` (195–201).
- `_avisar_tst(con, ctx)` (204–208).
- `_escalar_rh(con, ctx)` (211–215).
- `_reescalar(con, ctx)` (218–221).
- `resultado_assincrono(t: dict, resultado: dict) → bool` (229–241). RESULTADO que chegou depois (202). Se a conversa está esperando, retoma o grafo; senão aplica direto.
- `tarefa_expirada(t: dict) → None` (244–261). Avisa quem esperava que o agente não respondeu (job `assincronas`).

### `servicos/a0/chat_rh/__init__.py`

Fonte: [servicos/a0/chat_rh/__init__.py](../../servicos/a0/chat_rh/__init__.py).

Chat de dados do RH (seção 10.10).


### `servicos/a0/chat_rh/servico.py`

Fonte: [servicos/a0/chat_rh/servico.py](../../servicos/a0/chat_rh/servico.py).

Chat de dados do RH: intenções CONSULTA_DADOS (→ a3.consultar_dados), CONSULTA_ALERTAS (→ a3.consultar_alertas), CONSULTA_NORMA (→ a2.responder com perfil RH), ACAO (o A0 propõe e só executa depois de "Sim, executar") e AJUDA. Regras primeiro (palavras-chave); LLM rápido só se a frase for ambígua. Cada resposta leva um rastro (agentes, ação, tempo, modo, status, link para o tráfego). Tabelas: orquestracao.conversa/mensagem, tarefa_agente, caso, conversa_humana.

- **Importado por** [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py), [servicos/a0/web/rh_chat.py](../../servicos/a0/web/rh_chat.py).
- **Importa no projeto** [pacotes/sinergia_comum/protecao.py](../../pacotes/sinergia_comum/protecao.py), [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [servicos/a0/agentes/cliente.py](../../servicos/a0/agentes/cliente.py), [servicos/a0/auditoria.py](../../servicos/a0/auditoria.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py), [servicos/a0/grafo/mensagens.py](../../servicos/a0/grafo/mensagens.py), [servicos/a0/llm.py](../../servicos/a0/llm.py), [servicos/a0/roteamento/assuntos.py](../../servicos/a0/roteamento/assuntos.py).
- **Outros imports** `__future__`, `re`.
- **Referências de banco** `cadastro.colaborador`, `orquestracao.caso`, `orquestracao.conversa`, `orquestracao.conversa_humana`, `orquestracao.mensagem`.
- **Leituras SQL explícitas** `cadastro.colaborador`, `orquestracao.caso`, `orquestracao.conversa`, `orquestracao.conversa_humana`, `orquestracao.mensagem`.
- **Escritas SQL explícitas** `orquestracao.conversa_humana`, `orquestracao.mensagem`.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `intencao(texto: str) → dict` (37–52).
- `_rastro(rota: dict, d=None) → dict` (55–62).
- `publicar_resultado(id_conversa: int, acao: str, resultado: dict, rastro: dict) → None` (65–83). Mostra o RESULTADO do agente no chat do RH (tabela, alertas ou texto com fontes).
- `_despachar(u: dict, conv: dict, acao: str, payload: dict, rota: dict) → None` (86–97).
- `_propor_acao(conv: dict, texto: str, rota: dict) → None` (100–125).
- `responder(u: dict, texto: str) → dict` (128–147).
- `executar(u: dict, id_mensagem: int, confirmar: bool) → str` (150–186). 'Sim, executar' (ou 'Cancelar') de uma ação proposta. Só roda uma vez, e só na conversa do próprio RH.

### `servicos/a0/entrega/__init__.py`

Fonte: [servicos/a0/entrega/__init__.py](../../servicos/a0/entrega/__init__.py).

Entrega das mensagens (seção 10.7): painel e e-mail, com regras de jornada e preferência.


### `servicos/a0/entrega/email.py`

Fonte: [servicos/a0/entrega/email.py](../../servicos/a0/entrega/email.py).

Envio de e-mail por SMTP (Mailpit nesta fase). Configuração em configuracao.integracao (nome='smtp').

- **Importado por** [servicos/a0/entrega/servico.py](../../servicos/a0/entrega/servico.py), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py), [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py).
- **Importa no projeto** [pacotes/sinergia_comum/config.py](../../pacotes/sinergia_comum/config.py), [servicos/a0/bd.py](../../servicos/a0/bd.py).
- **Outros imports** `__future__`, `email.message`, `email.utils`, `smtplib`.
- **Referências de banco** `configuracao.integracao`.
- **Leituras SQL explícitas** `configuracao.integracao`.
- **Cuidados na edição** Confira fuso, duplicação, janelas de entrega e falhas em chamadas recorrentes.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `config_smtp() → dict` (14–18).
- `enviar(para: str, assunto: str, texto: str, html: str | None=None) → str` (21–31).
- `testar() → tuple[bool, str]` (34–41).

### `servicos/a0/entrega/servico.py`

Fonte: [servicos/a0/entrega/servico.py](../../servicos/a0/entrega/servico.py).

Fila de entrega (orquestracao.entrega): quem recebe, por qual canal e quando. Regras (seção 10.7): - conversa e mensagens do caso saem na hora; - lembretes, avisos e alertas esperam se a pessoa estiver fora da jornada, afastada ou de férias (exceto os do próprio caso e os obrigatórios), com motivo_espera; - e-mail só se preferencia_aviso = PAINEL_EMAIL e o e-mail estiver confirmado; - o que é obrigatório (protocolo do atestado, prazos legais) sempre aparece no painel na hora. Status: ENFILEIRADA → ENVIADA → ENTREGUE → LIDA; falha → ERRO e nova tentativa até envio_max_tentativas.

- **Importado por** [servicos/a0/agendador/jobs.py](../../servicos/a0/agendador/jobs.py), [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py), [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py), [servicos/a0/web/mensagens.py](../../servicos/a0/web/mensagens.py), [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py), [testes/unitarios/test_entrega.py](../../testes/unitarios/test_entrega.py).
- **Importa no projeto** [pacotes/sinergia_comum/config.py](../../pacotes/sinergia_comum/config.py), [pacotes/sinergia_comum/protecao.py](../../pacotes/sinergia_comum/protecao.py), [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/entrega/email.py](../../servicos/a0/entrega/email.py), [servicos/a0/fundo.py](../../servicos/a0/fundo.py), [servicos/a0/parametros.py](../../servicos/a0/parametros.py), [servicos/a0/seguranca.py](../../servicos/a0/seguranca.py).
- **Outros imports** `__future__`, `datetime`, `html`, `logging`.
- **Referências de banco** `afastamento.atestado`, `cadastro.colaborador`, `cadastro.ferias`, `cadastro.usuario`, `orquestracao.entrega`.
- **Leituras SQL explícitas** `afastamento.atestado`, `cadastro.colaborador`, `cadastro.ferias`, `cadastro.usuario`, `orquestracao.entrega`.
- **Escritas SQL explícitas** `orquestracao.entrega`.
- **Cuidados na edição** Confira fuso, duplicação, janelas de entrega e falhas em chamadas recorrentes.
- **Validação** Exercite os casos em [testes/unitarios/test_entrega.py](../../testes/unitarios/test_entrega.py).
- `destinatarios(para: dict, con=None) → list[dict]` (28–38). Resolve `para {perfil, id_colaborador}` em usuários ativos.
- `_proximo_turno(c: dict, a_partir: datetime) → datetime` (41–48).
- `motivo_espera(c: dict, agora: datetime, con=None) → tuple[str | None, datetime]` (51–69). Para avisos e lembretes: devolve (motivo, quando entregar). Sem motivo = agora.
- `enfileirar(saida: dict, *, origem: str, autor: str, id_caso: int | None=None, obrigatoria: bool=False, con=None) → list[int]` (72–109). Grava as entregas de uma Saída. Idempotente por (origem, canal, destinatário). Devolve ids de e-mail a enviar já.
- `mandar_emails(ids: list[int]) → None` (112–115). Dispara os e-mails em segundo plano (depois do commit).
- `entregar_simples(id_usuario: int, titulo: str, texto: str, *, tipo: str='mensagem', origem: str, autor: str='A0', id_caso: int | None=None, email: bool=False, con=None) → list[int]` (118–132). Atalho para mensagens próprias do A0 (avisos ao RH, ao TST...).
- `avisar_perfil(perfil: str, titulo: str, texto: str, *, origem: str, id_caso: int | None=None, con=None) → None` (135–137).
- `link_lida(id_entrega: int) → str` (140–141).
- `enviar_email(id_entrega: int) → bool` (144–172).
- `entregar_pendentes() → dict` (175–184). Job `entregas`: libera o painel que venceu e envia/reenvia os e-mails.
- `marcar_lida(id_entrega: int, id_usuario: int | None=None) → bool` (187–191).

### `servicos/a0/fundo.py`

Fonte: [servicos/a0/fundo.py](../../servicos/a0/fundo.py).

Execução em segundo plano (ThreadPoolExecutor) para o que não precisa segurar a resposta da pessoa: ações seguintes da tabela de eventos, envio de e-mail. Com A0_FUNDO_SINCRONO=1 (testes), roda na hora.

- **Importado por** [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py), [servicos/a0/entrega/servico.py](../../servicos/a0/entrega/servico.py), [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py).
- **Outros imports** `__future__`, `concurrent.futures`, `logging`, `os`.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `_seguro(fn, *args, **kw)` (15–19).
- `enviar(fn, *args, **kw) → None` (22–26).

### `servicos/a0/grafo/__init__.py`

Fonte: [servicos/a0/grafo/__init__.py](../../servicos/a0/grafo/__init__.py).

Grafo da conversa do A0 (LangGraph).


### `servicos/a0/grafo/conversa.py`

Fonte: [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py).

Grafo da conversa do funcionário (LangGraph, seção 10.4), com checkpoint no PostgreSQL (schema langgraph). Nós: receber → proteger → classificar → (responder_a0 | abrir_ou_carregar_caso → despachar | despachar) → aguardar_resultado (interrupt, quando o agente responde 202) → aplicar_resultado → tratar_eventos → enfileirar_entrega. Cada mensagem da pessoa é uma execução; o thread_id é o da conversa. Quando um RESULTADO assíncrono chega (POST /agentes/resultados), `retomar_se_esperando()` retoma o grafo com Command(resume=resultado). A resposta do agente vai à pessoa sem ser reescrita, mas passa pelo A0 (proteção de CPF/senha e registro). Tabelas: orquestracao.conversa, mensagem, caso; langgraph.*.

- **Importado por** [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py), [servicos/a0/principal.py](../../servicos/a0/principal.py), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py).
- **Importa no projeto** [pacotes/sinergia_comum/bd.py](../../pacotes/sinergia_comum/bd.py), [pacotes/sinergia_comum/protecao.py](../../pacotes/sinergia_comum/protecao.py), [servicos/a0/agentes/cliente.py](../../servicos/a0/agentes/cliente.py), [servicos/a0/api/agentes.py](../../servicos/a0/api/agentes.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/casos/estados.py](../../servicos/a0/casos/estados.py), [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py), [servicos/a0/chat_rh/servico.py](../../servicos/a0/chat_rh/servico.py), [servicos/a0/entrega/servico.py](../../servicos/a0/entrega/servico.py), [servicos/a0/grafo/mensagens.py](../../servicos/a0/grafo/mensagens.py), [servicos/a0/modelos_mensagem.py](../../servicos/a0/modelos_mensagem.py), [servicos/a0/roteamento/assuntos.py](../../servicos/a0/roteamento/assuntos.py), [servicos/a0/roteamento/classificar.py](../../servicos/a0/roteamento/classificar.py).
- **Outros imports** `__future__`, `json`, `langgraph.checkpoint.postgres`, `langgraph.graph`, `langgraph.types`, `logging`, `psycopg.rows`, `psycopg_pool`, `threading`, `typing`.
- **Referências de banco** `cadastro.colaborador`, `orquestracao.arquivo`, `orquestracao.caso`, `orquestracao.conversa`, `orquestracao.conversa_humana`, `orquestracao.mensagem`, `orquestracao.mensagem_humana`.
- **Leituras SQL explícitas** `cadastro.colaborador`, `orquestracao.arquivo`, `orquestracao.caso`, `orquestracao.mensagem`.
- **Escritas SQL explícitas** `orquestracao.caso`, `orquestracao.conversa_humana`, `orquestracao.mensagem`, `orquestracao.mensagem_humana`.
- **Persistência indireta** `iniciar` usa PostgresSaver no schema `langgraph`. Traduza mudanças no estado com atenção aos checkpoints já gravados.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- Classe `Estado` (39–59). 
- `receber(s: Estado) → dict` (63–68). Zera os campos de uma execução (pendente_rh e assunto_escolhido continuam de uma mensagem para a outra).
- `proteger(s: Estado) → dict` (71–82). Troca CPF e senha antes de qualquer LLM ou gravação; grava a mensagem da pessoa.
- `_tipo(rota: classificar.Rota) → str` (88–94).
- `no_classificar(s: Estado) → dict` (97–118).
- `_menu(s: Estado, texto: str='Posso ajudar em mais alguma coisa?') → None` (121–122).
- `responder_a0(s: Estado) → dict` (125–177). Respostas do próprio A0 (sem agente): sensível, RH, fora do escopo, menu.
- `abrir_ou_carregar_caso(s: Estado) → dict` (180–214). Atestado pelo chat: usa o caso aberto desta conversa (NOVO/RECEBIDO) ou abre um novo.
- `preparar_a2(s: Estado) → dict` (217–222).
- `despachar(s: Estado) → dict` (225–243).
- `aguardar_resultado(s: Estado) → dict` (246–257). Para o grafo até o RESULTADO assíncrono chegar (ou a tarefa expirar).
- `publicar_resultado(id_conversa: int, acao: str, resultado: dict, resumo: dict, id_caso: int | None, rastro: dict) → None` (260–277). Mostra na conversa o que o agente devolveu para a pessoa (sem reescrever).
- `aplicar_resultado(s: Estado) → dict` (280–286).
- `tratar_eventos(s: Estado) → dict` (289–298). Os eventos já viraram ações no processador; aqui decide o próximo passo da conversa.
- `enfileirar_entrega(s: Estado) → dict` (301–308). As entregas (painel/e-mail) foram gravadas junto com o resultado; aqui fecha o rastro da última resposta.
- `depois_de_classificar(s: Estado) → str` (312–317).
- `depois_de_abrir(s: Estado) → str` (320–321).
- `depois_de_despachar(s: Estado) → str` (324–330).
- `depois_de_aguardar(s: Estado) → str` (333–334).
- `construir(checkpointer=None)` (337–356).
- `iniciar() → None` (360–372).
- `encerrar() → None` (375–377).
- `diagrama() → str` (380–381).
- `_trava(thread_id: str) → threading.Lock` (384–386).
- `_config(thread_id: str) → dict` (389–390).
- `conversar(u: dict, entrada: dict, conversa: dict | None=None) → dict` (393–401). Uma mensagem da pessoa (texto, anexo ou botão) passa pelo grafo inteiro.
- `esperando(thread_id: str) → str | None` (404–411). id da tarefa que o grafo desta conversa está esperando (ou None).
- `retomar_se_esperando(thread_id: str, id_mensagem: str, resultado: dict) → bool` (414–419).
- `aplicar_fora_do_grafo(t: dict, resultado: dict) → None` (422–441). O grafo já seguiu (a pessoa mandou outra mensagem): aplica e mostra o resultado na conversa mesmo assim.
- `avisar_expirada(t: dict) → None` (444–450).

### `servicos/a0/grafo/mensagens.py`

Fonte: [servicos/a0/grafo/mensagens.py](../../servicos/a0/grafo/mensagens.py).

Mensagens do chat (orquestracao.mensagem e orquestracao.conversa). O conteúdo sempre passa por `remover_dados_sensiveis` antes de gravar (CPF e senha).

- **Importado por** [servicos/a0/chat_rh/servico.py](../../servicos/a0/chat_rh/servico.py), [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py), [servicos/a0/web/rh_chat.py](../../servicos/a0/web/rh_chat.py).
- **Importa no projeto** [pacotes/sinergia_comum/protecao.py](../../pacotes/sinergia_comum/protecao.py), [servicos/a0/bd.py](../../servicos/a0/bd.py).
- **Outros imports** `__future__`, `json`, `uuid`.
- **Referências de banco** `orquestracao.conversa`, `orquestracao.mensagem`.
- **Leituras SQL explícitas** `orquestracao.conversa`, `orquestracao.mensagem`.
- **Escritas SQL explícitas** `orquestracao.conversa`, `orquestracao.mensagem`.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `conversa_ativa(id_usuario: int, tipo: str='FUNCIONARIO') → dict` (16–19).
- `nova_conversa(id_usuario: int, tipo: str='FUNCIONARIO') → dict` (22–29).
- `por_thread(thread_id: str) → dict | None` (32–33).
- `publicar(id_conversa: int, autor: str, conteudo: str, tipo: str='TEXTO', dados: dict | None=None, id_caso: int | None=None, rastro: dict | None=None, con=None) → int` (36–44).
- `concluir_espera(id_conversa: int, id_tarefa: str, texto: str) → None` (47–51). Troca a mensagem 'aguardando o agente…' por uma nota de que a resposta chegou (ou não).
- `ultimas(id_conversa: int, depois: int=0, limite: int=200) → list[dict]` (54–56).

### `servicos/a0/llm.py`

Fonte: [servicos/a0/llm.py](../../servicos/a0/llm.py).

Cliente único do LLM (Groq via langchain-groq), com modo falso (seção 10.11, decisão D11). Usado só quando as regras não decidem: - classificar_assunto: mensagem do funcionário entre os assuntos ativos (modelo rápido); - classificar_intencao_rh: pergunta do chat do RH (modelo rápido); - decidir_excecao: justificativa nas exceções, como divergência de ponto (modelo principal). Modo falso: sem chave na integração ou com SINERGIA_LLM_FALSO=1 → as funções devolvem None e o sistema segue pelas regras (menu, regra de reserva). Erros de cota/401/tempo viram LLMIndisponivel. Cada chamada fica registrada (modelo, tokens, latência, se foi falsa) em memória para o painel. Tabelas: configuracao.integracao (lê; grava testado_em/resultado_teste).

- **Importado por** [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py), [servicos/a0/chat_rh/servico.py](../../servicos/a0/chat_rh/servico.py), [servicos/a0/roteamento/classificar.py](../../servicos/a0/roteamento/classificar.py), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py), [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py), [testes/e2e/test_roteiros.py](../../testes/e2e/test_roteiros.py), [testes/integracao/test_agendador_chat_rh.py](../../testes/integracao/test_agendador_chat_rh.py), [testes/unitarios/test_llm.py](../../testes/unitarios/test_llm.py), [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- **Importa no projeto** [pacotes/sinergia_comum/cifra.py](../../pacotes/sinergia_comum/cifra.py), [pacotes/sinergia_comum/protecao.py](../../pacotes/sinergia_comum/protecao.py), [servicos/a0/bd.py](../../servicos/a0/bd.py).
- **Outros imports** `__future__`, `collections`, `httpx`, `langchain_groq`, `logging`, `os`, `pydantic`, `time`, `typing`.
- **Referências de banco** `configuracao.integracao`.
- **Leituras SQL explícitas** `configuracao.integracao`.
- **Escritas SQL explícitas** `configuracao.integracao`.
- **Cuidados na edição** Confira precedência das regras, tratamento de texto sensível e comportamento sem provedor.
- **Validação** Exercite os casos em [testes/e2e/test_roteiros.py](../../testes/e2e/test_roteiros.py), [testes/integracao/test_agendador_chat_rh.py](../../testes/integracao/test_agendador_chat_rh.py), [testes/unitarios/test_llm.py](../../testes/unitarios/test_llm.py), [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- Classe `LLMIndisponivel` (33–34). O LLM não respondeu (sem cota, chave inválida, fora do ar ou demorou demais).
- Classe `ClassificacaoAssunto` (37–40). 
- Classe `ClassificacaoRH` (43–46). 
- Classe `DecisaoExcecao` (49–53). 
- `config() → dict` (56–65).
- `estado() → dict` (68–76).
- `_registrar(funcao: str, modelo: str | None, falso: bool, inicio: float, tokens: int | None=None, erro: str | None=None)` (79–83).
- `_chamar(funcao: str, esquema: type[BaseModel], sistema: str, usuario: str, principal: bool=False)` (86–112). Chamada com saída estruturada validada por Pydantic. Devolve (objeto, modelo) ou None no modo falso.
- `classificar_assunto(texto: str, assuntos: list[dict]) → tuple[ClassificacaoAssunto, str] | None` (115–122).
- `classificar_intencao_rh(texto: str) → tuple[ClassificacaoRH, str] | None` (125–129).
- `decidir_excecao(tipo: str, contexto: dict) → DecisaoExcecao | None` (132–140).
- `testar_conexao() → dict` (143–163). Lista os modelos em {url_base}/models e confere os configurados. Grava o resultado na integração.

### `servicos/a0/modelos_mensagem.py`

Fonte: [servicos/a0/modelos_mensagem.py](../../servicos/a0/modelos_mensagem.py).

Textos editados pelo RH (configuracao.modelo_mensagem) com variáveis {nome}, {numero}, {prazo}...

- **Importado por** [servicos/a0/agendador/jobs.py](../../servicos/a0/agendador/jobs.py), [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py).
- **Importa no projeto** [servicos/a0/bd.py](../../servicos/a0/bd.py).
- **Outros imports** `__future__`, `collections`.
- **Referências de banco** `configuracao.modelo_mensagem`.
- **Leituras SQL explícitas** `configuracao.modelo_mensagem`.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `texto(codigo_modelo: str, /, **variaveis) → tuple[str, str]` (10–15).

### `servicos/a0/parametros.py`

Fonte: [servicos/a0/parametros.py](../../servicos/a0/parametros.py).

Parâmetros do sistema (cadastro.parametro_sistema), com cache curto. Quem chama: autenticação (bloqueio de login), entrega (tentativas), formulário (tamanho do arquivo)... O admin edita no painel; `limpar_cache()` é chamado ao salvar.

- **Importado por** [servicos/a0/agendador/jobs.py](../../servicos/a0/agendador/jobs.py), [servicos/a0/arquivos.py](../../servicos/a0/arquivos.py), [servicos/a0/autenticacao/rotas.py](../../servicos/a0/autenticacao/rotas.py), [servicos/a0/autenticacao/sessao.py](../../servicos/a0/autenticacao/sessao.py), [servicos/a0/entrega/servico.py](../../servicos/a0/entrega/servico.py), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Importa no projeto** [servicos/a0/bd.py](../../servicos/a0/bd.py).
- **Outros imports** `__future__`, `time`.
- **Referências de banco** `cadastro.parametro_sistema`.
- **Leituras SQL explícitas** `cadastro.parametro_sistema`.
- **Validação** Exercite a função pelo consumidor indicado ou pelo fluxo em [A0](../A0.md).
- `_todos() → dict` (17–21).
- `obter(chave: str, padrao=None)` (24–35).
- `todos() → list[dict]` (38–39).
- `limpar_cache() → None` (42–43).

### `servicos/a0/principal.py`

Fonte: [servicos/a0/principal.py](../../servicos/a0/principal.py).

Aplicação FastAPI do A0 — orquestrador do SinergIA 2. Monta: arquivos estáticos, middleware (sessão + cabeçalhos de segurança), tratamento de erros, rotas da API dos agentes e das páginas por perfil, o grafo da conversa (LangGraph) e o agendador.

- **Importado por** [testes/integracao/test_nucleo.py](../../testes/integracao/test_nucleo.py).
- **Importa no projeto** [pacotes/sinergia_comum/config.py](../../pacotes/sinergia_comum/config.py), [pacotes/sinergia_comum/logs.py](../../pacotes/sinergia_comum/logs.py), [servicos/a0/agendador/agenda.py](../../servicos/a0/agendador/agenda.py), [servicos/a0/api/agentes.py](../../servicos/a0/api/agentes.py), [servicos/a0/autenticacao/permissoes.py](../../servicos/a0/autenticacao/permissoes.py), [servicos/a0/autenticacao/rotas.py](../../servicos/a0/autenticacao/rotas.py), [servicos/a0/autenticacao/sessao.py](../../servicos/a0/autenticacao/sessao.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py), [servicos/a0/web/__init__.py](../../servicos/a0/web/__init__.py), [servicos/a0/web/visual.py](../../servicos/a0/web/visual.py).
- **Outros imports** `__future__`, `contextlib`, `fastapi`, `fastapi.responses`, `fastapi.staticfiles`, `logging`, `starlette.exceptions`, `starlette.middleware.base`, `urllib.parse`.
- **Validação** Exercite os casos em [testes/integracao/test_nucleo.py](../../testes/integracao/test_nucleo.py).
- `ciclo(app: FastAPI)` (36–51).
- Classe `Sessao` (59–72).  Métodos: `dispatch` (60–72).
- `_eh_api(request: Request) → bool` (78–79).
- `_precisa_entrar(request: Request, exc: PrecisaEntrar)` (83–89).
- `_precisa_completar(request: Request, exc: PrecisaCompletar)` (93–96).
- `_http(request: Request, exc: HTTPException)` (100–109).
- `saude()` (113–119). Rota `app.get('/saude', tags=['saúde'])`. Saúde do A0 (usada pelo healthcheck do contêiner).

### `servicos/a0/roteamento/__init__.py`

Fonte: [servicos/a0/roteamento/__init__.py](../../servicos/a0/roteamento/__init__.py).

Roteamento das mensagens do funcionário por assuntos (seção 10.3, decisão D7).


### `servicos/a0/roteamento/assuntos.py`

Fonte: [servicos/a0/roteamento/assuntos.py](../../servicos/a0/roteamento/assuntos.py).

Assuntos (configuracao.assunto) em cache, normalização de texto e busca por palavra-chave. O cache recarrega quando o admin salva (`recarregar()`) ou a cada 60 s.

- **Importado por** [servicos/a0/chat_rh/servico.py](../../servicos/a0/chat_rh/servico.py), [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py), [servicos/a0/roteamento/classificar.py](../../servicos/a0/roteamento/classificar.py), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py), [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- **Importa no projeto** [servicos/a0/bd.py](../../servicos/a0/bd.py).
- **Outros imports** `__future__`, `re`, `threading`, `time`, `unicodedata`.
- **Referências de banco** `configuracao.assunto`.
- **Leituras SQL explícitas** `configuracao.assunto`.
- **Cuidados na edição** Confira precedência das regras, tratamento de texto sensível e comportamento sem provedor.
- **Validação** Exercite os casos em [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- `normalizar(texto: str) → str` (20–25). minúsculas, sem acento, sem pontuação (mantém hífen e º), espaços simples.
- `recarregar() → None` (28–33).
- `_padrao(palavra: str) → re.Pattern` (36–39).
- `todos() → list[dict]` (42–45).
- `ativos() → list[dict]` (48–49).
- `por_id(id_assunto: int) → dict | None` (52–53).
- `por_intencao(intencao: str) → dict | None` (56–57).
- `menu() → list[dict]` (60–62). Assuntos que aparecem como botões para o funcionário (sem 'sensível' e 'fora do escopo').
- `por_palavra(texto: str) → tuple[dict, str] | None` (65–72). Primeiro assunto ativo (pela ordem) que tem uma palavra-chave no texto.
- `palavras_repetidas() → dict[str, list[str]]` (75–81). Avisos para o admin: palavra-chave que aparece em mais de um assunto ativo.

### `servicos/a0/roteamento/classificar.py`

Fonte: [servicos/a0/roteamento/classificar.py](../../servicos/a0/roteamento/classificar.py).

Decide o assunto de uma mensagem: (1) anexo ou botão; (2) palavra-chave; (3) LLM rápido com a lista de assuntos; (4) menu. Regras primeiro, LLM só quando é preciso critério. Devolve uma Rota com o porquê (vai para o rastro e para "Testar roteamento" do admin).

- **Importado por** [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py), [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- **Importa no projeto** [servicos/a0/llm.py](../../servicos/a0/llm.py), [servicos/a0/roteamento/assuntos.py](../../servicos/a0/roteamento/assuntos.py).
- **Outros imports** `__future__`, `dataclasses`.
- **Cuidados na edição** Confira precedência das regras, tratamento de texto sensível e comportamento sem provedor.
- **Validação** Exercite os casos em [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- Classe `Rota` (18–34).  Métodos: `intencao` (28–29), `resumo` (31–34).
- `classificar(texto: str, *, anexo: bool=False, id_assunto_botao: int | None=None) → Rota` (37–62).

### `servicos/a0/seguranca.py`

Fonte: [servicos/a0/seguranca.py](../../servicos/a0/seguranca.py).

Tokens assinados (HMAC-SHA256 com SEGREDO_SESSAO) para links temporários. Usado em: download de anexo pelos agentes (15 min) e "marcar como lida" nos e-mails.

- **Importado por** [servicos/a0/agentes/cadastro.py](../../servicos/a0/agentes/cadastro.py), [servicos/a0/api/agentes.py](../../servicos/a0/api/agentes.py), [servicos/a0/autenticacao/rotas.py](../../servicos/a0/autenticacao/rotas.py), [servicos/a0/autenticacao/sessao.py](../../servicos/a0/autenticacao/sessao.py), [servicos/a0/entrega/servico.py](../../servicos/a0/entrega/servico.py), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py), [servicos/a0/web/mensagens.py](../../servicos/a0/web/mensagens.py), [testes/integracao/test_nucleo.py](../../testes/integracao/test_nucleo.py), [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- **Importa no projeto** [pacotes/sinergia_comum/config.py](../../pacotes/sinergia_comum/config.py).
- **Outros imports** `__future__`, `base64`, `hashlib`, `hmac`, `secrets`, `time`.
- **Cuidados na edição** Preserve a validação de identidade e escopo, e teste o caminho autorizado e as recusas.
- **Validação** Exercite os casos em [testes/integracao/test_nucleo.py](../../testes/integracao/test_nucleo.py), [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).
- `_assinar(mensagem: str) → str` (17–19).
- `gerar(finalidade: str, ident: str | int, validade_s: int | None=None) → str` (22–25).
- `conferir(finalidade: str, ident: str | int, token: str | None) → bool` (28–38).
- `aleatorio(n: int=32) → str` (41–42).
- `sha256(texto: str) → str` (45–46).

## Agentes simulados


### `agentes_sim/agente_sim/__init__.py`

Fonte: [agentes_sim/agente_sim/__init__.py](../../agentes_sim/agente_sim/__init__.py).

agente_sim — agente simulado (A1, A2 ou A3, conforme a variável AGENTE). Recebe TAREFAs do A0 em POST /tarefas e responde com modelos prontos (modo automático) ou espera a pessoa escolher a resposta no console (modo manual). Não acessa o banco do SinergIA; guarda só o próprio histórico num SQLite local (volume agentes_sim_dados).


### `agentes_sim/agente_sim/armazem.py`

Fonte: [agentes_sim/agente_sim/armazem.py](../../agentes_sim/agente_sim/armazem.py).

Histórico local do agente simulado (SQLite no volume agentes_sim_dados). Tabelas: tarefas (últimas 500 TAREFAs com o RESULTADO e a resposta do A0) e estado (token, situação do cadastro, modo, atraso, variantes padrão, último sinal).

- **Importado por** [agentes_sim/agente_sim/servidor.py](../../agentes_sim/agente_sim/servidor.py).
- **Outros imports** `__future__`, `datetime`, `json`, `pathlib`, `sqlite3`, `threading`, `zoneinfo`.
- **Persistência local** SQLite, tabelas `tarefas` e `estado`. Preserve a compatibilidade com o arquivo já existente no volume.
- **Validação** Use `make teste-agentes` e verifique modos síncrono e assíncrono.
- `agora() → str` (20–21).
- Classe `Armazem` (24–101).  Métodos: `__init__` (25–39), `get` (42–45), `set` (47–51), `nova` (54–63), `atualizar` (65–72), `obter` (74–77), `listar` (79–84), `pendentes` (86–88), `limpar` (90–93), `_dict` (96–101).

### `agentes_sim/agente_sim/modelos.py`

Fonte: [agentes_sim/agente_sim/modelos.py](../../agentes_sim/agente_sim/modelos.py).

Modelos de resposta (seção 9.2): carrega os JSON de modelos/<AGENTE>/ e preenche as variáveis. Um valor que é exatamente "{{x}}" vira o valor com tipo (número, nulo...); dentro de um texto maior, vira texto. Variáveis saem da TAREFA (payload, registro_inicial, contexto).

- **Importado por** [agentes_sim/agente_sim/servidor.py](../../agentes_sim/agente_sim/servidor.py), [testes/agentes/test_agente_sim.py](../../testes/agentes/test_agente_sim.py).
- **Importa no projeto** [agentes_sim/agente_sim/textos.py](../../agentes_sim/agente_sim/textos.py), [pacotes/sinergia_contratos/__init__.py](../../pacotes/sinergia_contratos/__init__.py).
- **Outros imports** `__future__`, `datetime`, `json`, `pathlib`, `re`, `uuid`, `zoneinfo`.
- **Validação** Exercite os casos em [testes/agentes/test_agente_sim.py](../../testes/agentes/test_agente_sim.py).
- `_br(d: str | None) → str` (25–29).
- `_mais_uteis(d: date, n: int) → date` (32–37).
- `variantes(agente: str, acao: str) → list[str]` (40–44). Variantes da ação (arquivos <acao>__<variante>.json) + as de erro comuns.
- `padroes(agente: str) → dict[str, str]` (47–48).
- `carregar(agente: str, acao: str, variante: str) → dict` (51–57).
- `escolher_variante(agente: str, tarefa: dict, escolhida: str | None) → str` (60–68). Variantes "virtuais": seguem a própria TAREFA (decisão do RH, intenção da pergunta).
- `variaveis(tarefa: dict) → dict` (71–118).
- `_preencher(obj, v: dict)` (121–131).
- `montar_resultado(agente: str, tarefa: dict, variante: str | None=None, corpo: dict | None=None) → dict` (134–143). Monta o RESULTADO (envelope completo) para a TAREFA; `corpo` substitui o modelo (edição manual).
- `corpo_editavel(agente: str, tarefa: dict, variante: str | None=None) → dict` (146–149). Só a parte que a pessoa edita no console (sem os campos fixos do envelope).
- `validar_tarefa(dados: dict) → Tarefa` (152–153).
- `acoes(agente: str) → list[str]` (156–157).

### `agentes_sim/agente_sim/servidor.py`

Fonte: [agentes_sim/agente_sim/servidor.py](../../agentes_sim/agente_sim/servidor.py).

Servidor do agente simulado: API REST (sinergia/1) + console web (HTMX). Variáveis: AGENTE (A1/A2/A3), PORTA, HOST_PUBLICO (nome pelo qual o A0 alcança este agente), A0_URL, CODIGO_REGISTRO, PASTA_DADOS. Não acessa o banco do SinergIA. Rotas para o A0: POST /tarefas, GET /saude, GET /cartao. Console: GET / e parciais em /parcial/...; API JSON para testes em /api/....

- **Importado por** [testes/agentes/conftest.py](../../testes/agentes/conftest.py).
- **Importa no projeto** [agentes_sim/agente_sim/armazem.py](../../agentes_sim/agente_sim/armazem.py), [agentes_sim/agente_sim/modelos.py](../../agentes_sim/agente_sim/modelos.py), [pacotes/sinergia_comum/json_html.py](../../pacotes/sinergia_comum/json_html.py), [pacotes/sinergia_contratos/__init__.py](../../pacotes/sinergia_contratos/__init__.py).
- **Outros imports** `__future__`, `asyncio`, `contextlib`, `fastapi`, `fastapi.responses`, `fastapi.staticfiles`, `fastapi.templating`, `hashlib`, `httpx`, `json`, `logging`, `os`, `pathlib`, `pydantic`.
- **Validação** Use `make teste-agentes` e verifique modos síncrono e assíncrono.
- `cartao() → dict` (53–55).
- `modo() → str` (58–59).
- `registrar(cliente: httpx.AsyncClient) → None` (63–75).
- `sinal(cliente: httpx.AsyncClient) → None` (78–89).
- `laco_cadastro() → None` (92–111). Cadastra no A0 (tenta a cada 10 s se o A0 estiver fora) e manda o sinal de vida a cada 60 s.
- `ciclo(app: FastAPI)` (115–122).
- `_autorizado(request: Request) → bool` (133–139).
- `_erros(exc: ValidationError) → list[dict]` (142–143).
- `_baixar_arquivo(id_mensagem: str, arquivo: dict) → None` (146–159). A1: baixa o anexo pelo link temporário e confere o sha256 (prova que o link funciona).
- `receber_tarefa(request: Request)` (163–202). Rota `app.post('/tarefas')`.
- `saude()` (206–208). Rota `app.get('/saude')`.
- `ver_cartao()` (212–213). Rota `app.get('/cartao')`.
- `enviar_resultado(id_mensagem: str, variante: str | None=None, corpo: dict | None=None) → dict` (217–237). Monta (do modelo ou do JSON editado), valida e envia o RESULTADO ao A0 (forma assíncrona).
- `api_tarefas(limite: int=100)` (242–243). Rota `app.get('/api/tarefas')`.
- `api_tarefa(id_mensagem: str)` (247–252). Rota `app.get('/api/tarefas/{id_mensagem}')`.
- `api_enviar(id_mensagem: str, request: Request)` (256–263). Rota `app.post('/api/tarefas/{id_mensagem}/enviar')`.
- `api_config(request: Request)` (267–278). Rota `app.post('/api/config')`.
- `api_estado()` (282–284). Rota `app.get('/api/estado')`.
- `_contexto_cabecalho() → dict` (288–290).
- `_padroes_efetivos() → dict` (293–295).
- `_opcoes_variantes(acao: str) → list[str]` (298–300).
- `console(request: Request)` (304–307). Rota `app.get('/', response_class=HTMLResponse)`.
- `parcial_cabecalho(request: Request)` (311–312). Rota `app.get('/parcial/cabecalho', response_class=HTMLResponse)`.
- `parcial_tarefas(request: Request)` (316–317). Rota `app.get('/parcial/tarefas', response_class=HTMLResponse)`.
- `parcial_detalhe(request: Request, id_mensagem: str, variante: str | None=None)` (321–331). Rota `app.get('/parcial/tarefas/{id_mensagem}', response_class=HTMLResponse)`.
- `parcial_corpo(request: Request, id_mensagem: str, variante: str)` (335–338). Rota `app.get('/parcial/corpo/{id_mensagem}', response_class=HTMLResponse)`.
- `ver_arquivo(id_mensagem: str)` (342–346). Rota `app.get('/tarefas/{id_mensagem}/arquivo')`.
- `console_enviar(request: Request, id_mensagem: str, corpo: str=Form(...))` (350–362). Rota `app.post('/parcial/tarefas/{id_mensagem}/enviar', response_class=HTMLResponse)`.
- `console_modo(request: Request, modo_novo: str=Form(..., alias='modo'))` (366–370). Rota `app.post('/parcial/modo', response_class=HTMLResponse)`.
- `console_atraso(request: Request, atraso: float=Form(0))` (374–376). Rota `app.post('/parcial/atraso', response_class=HTMLResponse)`.
- `console_variante(acao: str=Form(...), variante: str=Form(...))` (380–382). Rota `app.post('/parcial/variante', response_class=HTMLResponse)`.
- `console_recadastrar(request: Request)` (386–390). Rota `app.post('/parcial/recadastrar', response_class=HTMLResponse)`.
- `console_limpar(request: Request)` (394–396). Rota `app.post('/parcial/limpar', response_class=HTMLResponse)`.

### `agentes_sim/agente_sim/templates/_cabecalho.html`

Fonte: [agentes_sim/agente_sim/templates/_cabecalho.html](../../agentes_sim/agente_sim/templates/_cabecalho.html).

Fornece o template _cabecalho.html com Jinja2.
- **Referenciado por** [agentes_sim/agente_sim/servidor.py](../../agentes_sim/agente_sim/servidor.py), [agentes_sim/agente_sim/templates/console.html](../../agentes_sim/agente_sim/templates/console.html).
- **Variáveis encontradas em interpolação** `a0_url`, `atraso`, `pendentes`, `r`, `ultimo_erro`.
- **Ações no HTML** `/parcial/atraso`, `/parcial/cabecalho`, `/parcial/modo`, `/parcial/recadastrar`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `agentes_sim/agente_sim/templates/_detalhe.html`

Fonte: [agentes_sim/agente_sim/templates/_detalhe.html](../../agentes_sim/agente_sim/templates/_detalhe.html).

Fornece o template _detalhe.html com Jinja2.
- **Referenciado por** [agentes_sim/agente_sim/servidor.py](../../agentes_sim/agente_sim/servidor.py).
- **Composição** `_editor.html`.
- **Variáveis encontradas em interpolação** `t`, `v`.
- **Ações no HTML** `/parcial/corpo/{{ t.id_mensagem }}`, `/parcial/tarefas/{{ t.id_mensagem }}/enviar`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `agentes_sim/agente_sim/templates/_editor.html`

Fonte: [agentes_sim/agente_sim/templates/_editor.html](../../agentes_sim/agente_sim/templates/_editor.html).

Fornece o template _editor.html com Jinja2.
- **Referenciado por** [agentes_sim/agente_sim/servidor.py](../../agentes_sim/agente_sim/servidor.py), [agentes_sim/agente_sim/templates/_detalhe.html](../../agentes_sim/agente_sim/templates/_detalhe.html).
- **Variáveis encontradas em interpolação** `corpo`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `agentes_sim/agente_sim/templates/_lista.html`

Fonte: [agentes_sim/agente_sim/templates/_lista.html](../../agentes_sim/agente_sim/templates/_lista.html).

Fornece o template _lista.html com Jinja2.
- **Referenciado por** [agentes_sim/agente_sim/servidor.py](../../agentes_sim/agente_sim/servidor.py), [agentes_sim/agente_sim/templates/console.html](../../agentes_sim/agente_sim/templates/console.html).
- **Variáveis encontradas em interpolação** `st`, `t`.
- **Ações no HTML** `/parcial/tarefas/{{ t.id_mensagem }}`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `agentes_sim/agente_sim/templates/console.html`

Fonte: [agentes_sim/agente_sim/templates/console.html](../../agentes_sim/agente_sim/templates/console.html).

Fornece o template console.html com Jinja2.
- **Referenciado por** [agentes_sim/agente_sim/servidor.py](../../agentes_sim/agente_sim/servidor.py).
- **Composição** `_cabecalho.html`, `_lista.html`.
- **Variáveis encontradas em interpolação** `AGENTE`, `NOMES`, `acao`, `cor`, `fundo`, `loop`, `v`.
- **Ações no HTML** `/parcial/cabecalho`, `/parcial/limpar`, `/parcial/tarefas`, `/parcial/variante`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `agentes_sim/agente_sim/textos.py`

Fonte: [agentes_sim/agente_sim/textos.py](../../agentes_sim/agente_sim/textos.py).

Textos fictícios usados para preencher os modelos (respostas do A2, avisos do A3).

- **Importado por** [agentes_sim/agente_sim/modelos.py](../../agentes_sim/agente_sim/modelos.py).

**Modelos JSON** [agentes_sim/agente_sim/modelos/A1/a1.aplicar_decisao_rh__correcao.json](../../agentes_sim/agente_sim/modelos/A1/a1.aplicar_decisao_rh__correcao.json), [agentes_sim/agente_sim/modelos/A1/a1.aplicar_decisao_rh__rejeitado.json](../../agentes_sim/agente_sim/modelos/A1/a1.aplicar_decisao_rh__rejeitado.json), [agentes_sim/agente_sim/modelos/A1/a1.aplicar_decisao_rh__validado.json](../../agentes_sim/agente_sim/modelos/A1/a1.aplicar_decisao_rh__validado.json), [agentes_sim/agente_sim/modelos/A1/a1.confirmar__div_profissional.json](../../agentes_sim/agente_sim/modelos/A1/a1.confirmar__div_profissional.json), [agentes_sim/agente_sim/modelos/A1/a1.confirmar__div_valor.json](../../agentes_sim/agente_sim/modelos/A1/a1.confirmar__div_valor.json), [agentes_sim/agente_sim/modelos/A1/a1.confirmar__invalido.json](../../agentes_sim/agente_sim/modelos/A1/a1.confirmar__invalido.json), [agentes_sim/agente_sim/modelos/A1/a1.confirmar__validado.json](../../agentes_sim/agente_sim/modelos/A1/a1.confirmar__validado.json), [agentes_sim/agente_sim/modelos/A1/a1.conversar__pede_foto.json](../../agentes_sim/agente_sim/modelos/A1/a1.conversar__pede_foto.json), [agentes_sim/agente_sim/modelos/A1/a1.conversar__pede_inicio_dias.json](../../agentes_sim/agente_sim/modelos/A1/a1.conversar__pede_inicio_dias.json), [agentes_sim/agente_sim/modelos/A1/a1.processar_documento__campo_vazio.json](../../agentes_sim/agente_sim/modelos/A1/a1.processar_documento__campo_vazio.json), [agentes_sim/agente_sim/modelos/A1/a1.processar_documento__ilegivel.json](../../agentes_sim/agente_sim/modelos/A1/a1.processar_documento__ilegivel.json), [agentes_sim/agente_sim/modelos/A1/a1.processar_documento__ja_recebido.json](../../agentes_sim/agente_sim/modelos/A1/a1.processar_documento__ja_recebido.json), [agentes_sim/agente_sim/modelos/A1/a1.processar_documento__leitura_ok.json](../../agentes_sim/agente_sim/modelos/A1/a1.processar_documento__leitura_ok.json), [agentes_sim/agente_sim/modelos/A1/a1.registrar_baixa_fisica__ok.json](../../agentes_sim/agente_sim/modelos/A1/a1.registrar_baixa_fisica__ok.json), [agentes_sim/agente_sim/modelos/A1/a1.registrar_formulario__div_profissional.json](../../agentes_sim/agente_sim/modelos/A1/a1.registrar_formulario__div_profissional.json), [agentes_sim/agente_sim/modelos/A1/a1.registrar_formulario__div_valor.json](../../agentes_sim/agente_sim/modelos/A1/a1.registrar_formulario__div_valor.json), [agentes_sim/agente_sim/modelos/A1/a1.registrar_formulario__invalido.json](../../agentes_sim/agente_sim/modelos/A1/a1.registrar_formulario__invalido.json), [agentes_sim/agente_sim/modelos/A1/a1.registrar_formulario__validado.json](../../agentes_sim/agente_sim/modelos/A1/a1.registrar_formulario__validado.json), [agentes_sim/agente_sim/modelos/A1/padroes.json](../../agentes_sim/agente_sim/modelos/A1/padroes.json), [agentes_sim/agente_sim/modelos/A2/a2.gerar_lembretes__exemplo.json](../../agentes_sim/agente_sim/modelos/A2/a2.gerar_lembretes__exemplo.json), [agentes_sim/agente_sim/modelos/A2/a2.gerar_lembretes__nenhum.json](../../agentes_sim/agente_sim/modelos/A2/a2.gerar_lembretes__nenhum.json), [agentes_sim/agente_sim/modelos/A2/a2.recomendar_beneficios__exemplo.json](../../agentes_sim/agente_sim/modelos/A2/a2.recomendar_beneficios__exemplo.json), [agentes_sim/agente_sim/modelos/A2/a2.recomendar_beneficios__nenhum.json](../../agentes_sim/agente_sim/modelos/A2/a2.recomendar_beneficios__nenhum.json), [agentes_sim/agente_sim/modelos/A2/a2.responder__com_fonte.json](../../agentes_sim/agente_sim/modelos/A2/a2.responder__com_fonte.json), [agentes_sim/agente_sim/modelos/A2/a2.responder__nao_encontrei.json](../../agentes_sim/agente_sim/modelos/A2/a2.responder__nao_encontrei.json), [agentes_sim/agente_sim/modelos/A2/a2.responder__relato_epi.json](../../agentes_sim/agente_sim/modelos/A2/a2.responder__relato_epi.json), [agentes_sim/agente_sim/modelos/A2/padroes.json](../../agentes_sim/agente_sim/modelos/A2/padroes.json), [agentes_sim/agente_sim/modelos/A3/a3.abrir_acompanhamento__confirmacao.json](../../agentes_sim/agente_sim/modelos/A3/a3.abrir_acompanhamento__confirmacao.json), [agentes_sim/agente_sim/modelos/A3/a3.avisar_evento__por_tipo.json](../../agentes_sim/agente_sim/modelos/A3/a3.avisar_evento__por_tipo.json), [agentes_sim/agente_sim/modelos/A3/a3.consultar_alertas__erro.json](../../agentes_sim/agente_sim/modelos/A3/a3.consultar_alertas__erro.json), [agentes_sim/agente_sim/modelos/A3/a3.consultar_alertas__lista.json](../../agentes_sim/agente_sim/modelos/A3/a3.consultar_alertas__lista.json), [agentes_sim/agente_sim/modelos/A3/a3.consultar_dados__erro.json](../../agentes_sim/agente_sim/modelos/A3/a3.consultar_dados__erro.json), [agentes_sim/agente_sim/modelos/A3/a3.consultar_dados__tabela.json](../../agentes_sim/agente_sim/modelos/A3/a3.consultar_dados__tabela.json), [agentes_sim/agente_sim/modelos/A3/a3.rotina_diaria__avisos_alertas.json](../../agentes_sim/agente_sim/modelos/A3/a3.rotina_diaria__avisos_alertas.json), [agentes_sim/agente_sim/modelos/A3/a3.rotina_diaria__nada.json](../../agentes_sim/agente_sim/modelos/A3/a3.rotina_diaria__nada.json), [agentes_sim/agente_sim/modelos/A3/a3.verificar_caso__divergencia_ponto.json](../../agentes_sim/agente_sim/modelos/A3/a3.verificar_caso__divergencia_ponto.json), [agentes_sim/agente_sim/modelos/A3/a3.verificar_caso__sem_pendencias.json](../../agentes_sim/agente_sim/modelos/A3/a3.verificar_caso__sem_pendencias.json), [agentes_sim/agente_sim/modelos/A3/padroes.json](../../agentes_sim/agente_sim/modelos/A3/padroes.json), [agentes_sim/agente_sim/modelos/comum/qualquer__erro_nao_reprocessavel.json](../../agentes_sim/agente_sim/modelos/comum/qualquer__erro_nao_reprocessavel.json), [agentes_sim/agente_sim/modelos/comum/qualquer__erro_reprocessavel.json](../../agentes_sim/agente_sim/modelos/comum/qualquer__erro_reprocessavel.json). `modelos.py` lê variantes por agente e preenche os dados da TAREFA no RESULTADO. Confira cada alteração com `make teste-agentes`, preservando o catálogo e a estrutura Pydantic.

## Frontend


### `servicos/a0/static/css/entrada.css`

Fonte: [servicos/a0/static/css/entrada.css](../../servicos/a0/static/css/entrada.css).

- Entrada do Tailwind, tema e estilos de componentes.
- Lida pelo CLI durante os dois builds para gerar `app.css`.
- Verifique A0 e consoles em tamanhos diferentes e nos dois temas.

### `servicos/a0/static/img/favicon.svg`

Fonte: [servicos/a0/static/img/favicon.svg](../../servicos/a0/static/img/favicon.svg).

Ativo gráfico servido no frontend. Veja o resultado nas páginas e consoles após alteração.

### `servicos/a0/static/img/simbolo.svg`

Fonte: [servicos/a0/static/img/simbolo.svg](../../servicos/a0/static/img/simbolo.svg).

Ativo gráfico servido no frontend. Veja o resultado nas páginas e consoles após alteração.

### `servicos/a0/static/js/painel.js`

Fonte: [servicos/a0/static/js/painel.js](../../servicos/a0/static/js/painel.js).

- JavaScript do painel de gráficos.
- Trabalha com dados da página e Chart.js.
- Confira a renderização, filtros e tabela do dashboard.

### `servicos/a0/static/js/sinergia.js`

Fonte: [servicos/a0/static/js/sinergia.js](../../servicos/a0/static/js/sinergia.js).

- Comportamento compartilhado da interface.
- Carregado pela interface. Trabalha com o DOM e eventos do navegador.
- Teste no navegador e confira dependências de seletores antes de alterar.

### `servicos/a0/templates/base.html`

Fonte: [servicos/a0/templates/base.html](../../servicos/a0/templates/base.html).

Fornece o template base.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/paginas/admin_agendamentos.html](../../servicos/a0/templates/paginas/admin_agendamentos.html), [servicos/a0/templates/paginas/admin_agentes.html](../../servicos/a0/templates/paginas/admin_agentes.html), [servicos/a0/templates/paginas/admin_assuntos.html](../../servicos/a0/templates/paginas/admin_assuntos.html), [servicos/a0/templates/paginas/admin_historico.html](../../servicos/a0/templates/paginas/admin_historico.html), [servicos/a0/templates/paginas/admin_integracoes.html](../../servicos/a0/templates/paginas/admin_integracoes.html), [servicos/a0/templates/paginas/admin_parametros.html](../../servicos/a0/templates/paginas/admin_parametros.html), [servicos/a0/templates/paginas/admin_restaurar.html](../../servicos/a0/templates/paginas/admin_restaurar.html), [servicos/a0/templates/paginas/admin_usuarios.html](../../servicos/a0/templates/paginas/admin_usuarios.html), [servicos/a0/templates/paginas/atestados.html](../../servicos/a0/templates/paginas/atestados.html), [servicos/a0/templates/paginas/ausencia.html](../../servicos/a0/templates/paginas/ausencia.html), [servicos/a0/templates/paginas/chat.html](../../servicos/a0/templates/paginas/chat.html), [servicos/a0/templates/paginas/dashboard.html](../../servicos/a0/templates/paginas/dashboard.html), [servicos/a0/templates/paginas/erro.html](../../servicos/a0/templates/paginas/erro.html), [servicos/a0/templates/paginas/func_inicio.html](../../servicos/a0/templates/paginas/func_inicio.html), [servicos/a0/templates/paginas/mensagens.html](../../servicos/a0/templates/paginas/mensagens.html), [servicos/a0/templates/paginas/meus_dados.html](../../servicos/a0/templates/paginas/meus_dados.html), [servicos/a0/templates/paginas/rh_alertas.html](../../servicos/a0/templates/paginas/rh_alertas.html), [servicos/a0/templates/paginas/rh_casos.html](../../servicos/a0/templates/paginas/rh_casos.html), [servicos/a0/templates/paginas/rh_chat.html](../../servicos/a0/templates/paginas/rh_chat.html), [servicos/a0/templates/paginas/rh_colaboradores.html](../../servicos/a0/templates/paginas/rh_colaboradores.html), [servicos/a0/templates/paginas/rh_ficha.html](../../servicos/a0/templates/paginas/rh_ficha.html), [servicos/a0/templates/paginas/rh_fila.html](../../servicos/a0/templates/paginas/rh_fila.html), [servicos/a0/templates/paginas/rh_inicio.html](../../servicos/a0/templates/paginas/rh_inicio.html), [servicos/a0/templates/paginas/rh_mensagens.html](../../servicos/a0/templates/paginas/rh_mensagens.html), [servicos/a0/templates/paginas/rh_modelos.html](../../servicos/a0/templates/paginas/rh_modelos.html), [servicos/a0/templates/paginas/rh_referencias.html](../../servicos/a0/templates/paginas/rh_referencias.html), [servicos/a0/templates/paginas/saude.html](../../servicos/a0/templates/paginas/saude.html), [servicos/a0/templates/paginas/trafego.html](../../servicos/a0/templates/paginas/trafego.html).
- **Composição** `componentes/icones.html`, `componentes/marca.html`.
- **Variáveis encontradas em interpolação** `PERFIL_NOME`, `contadores`, `csrf`, `href`, `icone`, `logotipo`, `rotulo`, `toast`, `usuario`.
- **Ações no HTML** `/sair`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/componentes/estado.html`

Fonte: [servicos/a0/templates/componentes/estado.html](../../servicos/a0/templates/componentes/estado.html).

Fornece o template componentes/estado.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/paginas/atestados.html](../../servicos/a0/templates/paginas/atestados.html), [servicos/a0/templates/paginas/func_inicio.html](../../servicos/a0/templates/paginas/func_inicio.html), [servicos/a0/templates/paginas/mensagens.html](../../servicos/a0/templates/paginas/mensagens.html), [servicos/a0/templates/paginas/rh_alertas.html](../../servicos/a0/templates/paginas/rh_alertas.html), [servicos/a0/templates/paginas/rh_casos.html](../../servicos/a0/templates/paginas/rh_casos.html), [servicos/a0/templates/paginas/rh_ficha.html](../../servicos/a0/templates/paginas/rh_ficha.html), [servicos/a0/templates/parciais/conversa_humana.html](../../servicos/a0/templates/parciais/conversa_humana.html), [servicos/a0/templates/parciais/rh_caixa_lista.html](../../servicos/a0/templates/parciais/rh_caixa_lista.html), [servicos/a0/templates/parciais/rh_caso_detalhe.html](../../servicos/a0/templates/parciais/rh_caso_detalhe.html), [servicos/a0/templates/parciais/rh_fila_detalhe.html](../../servicos/a0/templates/parciais/rh_fila_detalhe.html), [servicos/a0/templates/parciais/trafego_detalhe.html](../../servicos/a0/templates/parciais/trafego_detalhe.html), [servicos/a0/templates/parciais/trafego_lista.html](../../servicos/a0/templates/parciais/trafego_lista.html).
- **Variáveis encontradas em interpolação** `CORES_AGENTE`, `CORES_STATUS`, `agente`, `e`, `status`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/componentes/icones.html`

Fonte: [servicos/a0/templates/componentes/icones.html](../../servicos/a0/templates/componentes/icones.html).

Fornece o template componentes/icones.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/base.html](../../servicos/a0/templates/base.html), [servicos/a0/templates/paginas/admin_agentes.html](../../servicos/a0/templates/paginas/admin_agentes.html), [servicos/a0/templates/paginas/admin_assuntos.html](../../servicos/a0/templates/paginas/admin_assuntos.html), [servicos/a0/templates/paginas/admin_integracoes.html](../../servicos/a0/templates/paginas/admin_integracoes.html), [servicos/a0/templates/paginas/admin_usuarios.html](../../servicos/a0/templates/paginas/admin_usuarios.html), [servicos/a0/templates/paginas/atestados.html](../../servicos/a0/templates/paginas/atestados.html), [servicos/a0/templates/paginas/ausencia.html](../../servicos/a0/templates/paginas/ausencia.html), [servicos/a0/templates/paginas/chat.html](../../servicos/a0/templates/paginas/chat.html), [servicos/a0/templates/paginas/func_inicio.html](../../servicos/a0/templates/paginas/func_inicio.html), [servicos/a0/templates/paginas/mensagens.html](../../servicos/a0/templates/paginas/mensagens.html), [servicos/a0/templates/paginas/meus_dados.html](../../servicos/a0/templates/paginas/meus_dados.html), [servicos/a0/templates/paginas/rh_chat.html](../../servicos/a0/templates/paginas/rh_chat.html), [servicos/a0/templates/paginas/rh_fila.html](../../servicos/a0/templates/paginas/rh_fila.html), [servicos/a0/templates/paginas/rh_inicio.html](../../servicos/a0/templates/paginas/rh_inicio.html), [servicos/a0/templates/paginas/rh_mensagens.html](../../servicos/a0/templates/paginas/rh_mensagens.html), [servicos/a0/templates/paginas/rh_referencias.html](../../servicos/a0/templates/paginas/rh_referencias.html), [servicos/a0/templates/paginas/saude.html](../../servicos/a0/templates/paginas/saude.html), [servicos/a0/templates/paginas/trafego.html](../../servicos/a0/templates/paginas/trafego.html), [servicos/a0/templates/parciais/agente_cartao.html](../../servicos/a0/templates/parciais/agente_cartao.html), [servicos/a0/templates/parciais/chat_mensagem.html](../../servicos/a0/templates/parciais/chat_mensagem.html), [servicos/a0/templates/parciais/rh_fila_detalhe.html](../../servicos/a0/templates/parciais/rh_fila_detalhe.html).
- **Variáveis encontradas em interpolação** `_P`, `classe`, `icone`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/componentes/marca.html`

Fonte: [servicos/a0/templates/componentes/marca.html](../../servicos/a0/templates/componentes/marca.html).

Fornece o template componentes/marca.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/base.html](../../servicos/a0/templates/base.html), [servicos/a0/templates/ola.html](../../servicos/a0/templates/ola.html), [servicos/a0/templates/simples.html](../../servicos/a0/templates/simples.html).
- **Variáveis encontradas em interpolação** `t`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/ola.html`

Fonte: [servicos/a0/templates/ola.html](../../servicos/a0/templates/ola.html).

Fornece o template ola.html com Jinja2.
- **Composição** `componentes/marca.html`.
- **Variáveis encontradas em interpolação** `logotipo`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/admin_agendamentos.html`

Fonte: [servicos/a0/templates/paginas/admin_agendamentos.html](../../servicos/a0/templates/paginas/admin_agendamentos.html).

Fornece o template paginas/admin_agendamentos.html com Jinja2.
- **Referenciado por** [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Composição** `base.html`, `parciais/admin_jobs.html`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/admin_agentes.html`

Fonte: [servicos/a0/templates/paginas/admin_agentes.html](../../servicos/a0/templates/paginas/admin_agentes.html).

Fornece o template paginas/admin_agentes.html com Jinja2.
- **Referenciado por** [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py).
- **Composição** `base.html`, `componentes/icones.html`, `parciais/agente_cartao.html`.
- **Variáveis encontradas em interpolação** `icone`.
- **Ações no HTML** `/admin/agentes/codigo`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/admin_assuntos.html`

Fonte: [servicos/a0/templates/paginas/admin_assuntos.html](../../servicos/a0/templates/paginas/admin_assuntos.html).

Fornece o template paginas/admin_assuntos.html com Jinja2.
- **Referenciado por** [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Composição** `base.html`, `componentes/icones.html`, `parciais/admin_assuntos_lista.html`.
- **Variáveis encontradas em interpolação** `icone`.
- **Ações no HTML** `/admin/assuntos/novo`, `/admin/assuntos/testar`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/admin_historico.html`

Fonte: [servicos/a0/templates/paginas/admin_historico.html](../../servicos/a0/templates/paginas/admin_historico.html).

Fornece o template paginas/admin_historico.html com Jinja2.
- **Referenciado por** [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Composição** `base.html`.
- **Variáveis encontradas em interpolação** `a`, `h`, `o`, `objeto`, `pagina_n`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/admin_integracoes.html`

Fonte: [servicos/a0/templates/paginas/admin_integracoes.html](../../servicos/a0/templates/paginas/admin_integracoes.html).

Fornece o template paginas/admin_integracoes.html com Jinja2.
- **Referenciado por** [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Composição** `base.html`, `componentes/icones.html`.
- **Variáveis encontradas em interpolação** `c`, `chave_mascarada`, `csrf`, `estado_llm`, `groq`, `icone`, `smtp`.
- **Ações no HTML** `/admin/integracoes/groq`, `/admin/integracoes/groq/testar`, `/admin/integracoes/smtp`, `/admin/integracoes/smtp/testar`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/admin_parametros.html`

Fonte: [servicos/a0/templates/paginas/admin_parametros.html](../../servicos/a0/templates/paginas/admin_parametros.html).

Fornece o template paginas/admin_parametros.html com Jinja2.
- **Referenciado por** [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Composição** `base.html`.
- **Variáveis encontradas em interpolação** `p`.
- **Ações no HTML** `/admin/parametros/{{ p.chave }}`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/admin_restaurar.html`

Fonte: [servicos/a0/templates/paginas/admin_restaurar.html](../../servicos/a0/templates/paginas/admin_restaurar.html).

Fornece o template paginas/admin_restaurar.html com Jinja2.
- **Referenciado por** [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Composição** `base.html`.
- **Variáveis encontradas em interpolação** `csrf`, `erro`.
- **Ações no HTML** `/admin/restaurar`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/admin_usuarios.html`

Fonte: [servicos/a0/templates/paginas/admin_usuarios.html](../../servicos/a0/templates/paginas/admin_usuarios.html).

Fornece o template paginas/admin_usuarios.html com Jinja2.
- **Referenciado por** [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Composição** `base.html`, `componentes/icones.html`, `parciais/admin_usuarios_lista.html`.
- **Variáveis encontradas em interpolação** `PERFIL_NOME`, `busca`, `icone`, `p`, `s`.
- **Ações no HTML** `/admin/usuarios`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/atestados.html`

Fonte: [servicos/a0/templates/paginas/atestados.html](../../servicos/a0/templates/paginas/atestados.html).

Fornece o template paginas/atestados.html com Jinja2.
- **Referenciado por** [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py).
- **Composição** `base.html`, `componentes/estado.html`, `componentes/icones.html`.
- **Variáveis encontradas em interpolação** `a`, `etiqueta_agente`, `etiqueta_estado`, `h`, `icone`, `k`, `t`, `tipos`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/ausencia.html`

Fonte: [servicos/a0/templates/paginas/ausencia.html](../../servicos/a0/templates/paginas/ausencia.html).

Fornece o template paginas/ausencia.html com Jinja2.
- **Referenciado por** [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py).
- **Composição** `base.html`, `componentes/icones.html`.
- **Variáveis encontradas em interpolação** `csrf`, `desc`, `erro`, `f`, `icone`, `n`, `nome`, `t`, `valor`, `x`.
- **Ações no HTML** `/ausencia`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/chat.html`

Fonte: [servicos/a0/templates/paginas/chat.html](../../servicos/a0/templates/paginas/chat.html).

Fornece o template paginas/chat.html com Jinja2.
- **Referenciado por** [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py).
- **Composição** `base.html`, `componentes/icones.html`, `parciais/chat_mensagem.html`, `parciais/chat_sentinela.html`.
- **Variáveis encontradas em interpolação** `csrf`, `icone`.
- **Ações no HTML** `/chat/mensagem`, `/chat/nova`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/dashboard.html`

Fonte: [servicos/a0/templates/paginas/dashboard.html](../../servicos/a0/templates/paginas/dashboard.html).

Fornece o template paginas/dashboard.html com Jinja2.
- **Referenciado por** [servicos/a0/web/dashboard.py](../../servicos/a0/web/dashboard.py).
- **Composição** `base.html`.
- **Variáveis encontradas em interpolação** `a`, `aba`, `area`, `g`, `json_graficos`, `m`, `meses`, `nome`, `r`, `recorte_txt`, `rotulo`, `s`, `setor`, `valor`.
- **Ações no HTML** `/dashboard`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/entrar.html`

Fonte: [servicos/a0/templates/paginas/entrar.html](../../servicos/a0/templates/paginas/entrar.html).

Fornece o template paginas/entrar.html com Jinja2.
- **Referenciado por** [servicos/a0/autenticacao/rotas.py](../../servicos/a0/autenticacao/rotas.py).
- **Composição** `simples.html`.
- **Variáveis encontradas em interpolação** `csrf`, `erro`, `login`, `proximo`.
- **Ações no HTML** `/entrar`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/erro.html`

Fonte: [servicos/a0/templates/paginas/erro.html](../../servicos/a0/templates/paginas/erro.html).

Fornece o template paginas/erro.html com Jinja2.
- **Referenciado por** [servicos/a0/principal.py](../../servicos/a0/principal.py).
- **Composição** `base.html`.
- **Variáveis encontradas em interpolação** `codigo`, `mensagem`, `titulo_erro`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/func_inicio.html`

Fonte: [servicos/a0/templates/paginas/func_inicio.html](../../servicos/a0/templates/paginas/func_inicio.html).

Fornece o template paginas/func_inicio.html com Jinja2.
- **Referenciado por** [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py).
- **Composição** `base.html`, `componentes/estado.html`, `componentes/icones.html`.
- **Variáveis encontradas em interpolação** `a`, `c`, `contadores`, `cor`, `desc`, `etiqueta_estado`, `href`, `icone`, `k`, `saudacao`, `titulo`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/lida.html`

Fonte: [servicos/a0/templates/paginas/lida.html](../../servicos/a0/templates/paginas/lida.html).

Fornece o template paginas/lida.html com Jinja2.
- **Referenciado por** [servicos/a0/web/mensagens.py](../../servicos/a0/web/mensagens.py).
- **Composição** `simples.html`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/mensagens.html`

Fonte: [servicos/a0/templates/paginas/mensagens.html](../../servicos/a0/templates/paginas/mensagens.html).

Fornece o template paginas/mensagens.html com Jinja2.
- **Referenciado por** [servicos/a0/web/mensagens.py](../../servicos/a0/web/mensagens.py).
- **Composição** `base.html`, `componentes/estado.html`, `componentes/icones.html`.
- **Variáveis encontradas em interpolação** `a`, `aberta`, `ch`, `etiqueta_status`, `icone`.
- **Ações no HTML** `/mensagens/aviso/{{ a.id_entrega }}`, `/mensagens/conversa/{{ aberta.id_conversa_humana }}`, `/mensagens/conversa/{{ ch.id_conversa_humana }}`, `/mensagens/nova-form`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/meus_dados.html`

Fonte: [servicos/a0/templates/paginas/meus_dados.html](../../servicos/a0/templates/paginas/meus_dados.html).

Fornece o template paginas/meus_dados.html com Jinja2.
- **Referenciado por** [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py).
- **Composição** `base.html`, `componentes/icones.html`, `parciais/dados_contato.html`, `parciais/dados_email.html`.
- **Variáveis encontradas em interpolação** `csrf`, `icone`, `rotulo`, `valor`, `x`.
- **Ações no HTML** `/meus-dados/pedir-rh`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/privacidade.html`

Fonte: [servicos/a0/templates/paginas/privacidade.html](../../servicos/a0/templates/paginas/privacidade.html).

Fornece o template paginas/privacidade.html com Jinja2.
- **Referenciado por** [servicos/a0/autenticacao/rotas.py](../../servicos/a0/autenticacao/rotas.py).
- **Composição** `simples.html`.
- **Variáveis encontradas em interpolação** `csrf`.
- **Ações no HTML** `/privacidade`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/rh_alertas.html`

Fonte: [servicos/a0/templates/paginas/rh_alertas.html](../../servicos/a0/templates/paginas/rh_alertas.html).

Fornece o template paginas/rh_alertas.html com Jinja2.
- **Referenciado por** [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py).
- **Composição** `base.html`, `componentes/estado.html`.
- **Variáveis encontradas em interpolação** `al`, `codigo`, `etiqueta_status`, `nomes`, `r`, `s`, `status`, `t`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/rh_casos.html`

Fonte: [servicos/a0/templates/paginas/rh_casos.html](../../servicos/a0/templates/paginas/rh_casos.html).

Fornece o template paginas/rh_casos.html com Jinja2.
- **Referenciado por** [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py).
- **Composição** `base.html`, `componentes/estado.html`.
- **Variáveis encontradas em interpolação** `abrir`, `busca`, `contagem`, `e`, `estado`, `etiqueta_estado`, `k`, `pagina_n`.
- **Ações no HTML** `/rh/casos/{{ abrir }}`, `/rh/casos/{{ k.id_caso }}`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/rh_chat.html`

Fonte: [servicos/a0/templates/paginas/rh_chat.html](../../servicos/a0/templates/paginas/rh_chat.html).

Fornece o template paginas/rh_chat.html com Jinja2.
- **Referenciado por** [servicos/a0/web/rh_chat.py](../../servicos/a0/web/rh_chat.py).
- **Composição** `base.html`, `componentes/icones.html`, `parciais/chat_mensagem.html`, `parciais/chat_sentinela.html`.
- **Variáveis encontradas em interpolação** `csrf`, `icone`, `s`.
- **Ações no HTML** `/rh/chat/mensagem`, `/rh/chat/nova`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/rh_colaboradores.html`

Fonte: [servicos/a0/templates/paginas/rh_colaboradores.html](../../servicos/a0/templates/paginas/rh_colaboradores.html).

Fornece o template paginas/rh_colaboradores.html com Jinja2.
- **Referenciado por** [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py).
- **Composição** `base.html`.
- **Variáveis encontradas em interpolação** `busca`, `c`, `s`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/rh_ficha.html`

Fonte: [servicos/a0/templates/paginas/rh_ficha.html](../../servicos/a0/templates/paginas/rh_ficha.html).

Fornece o template paginas/rh_ficha.html com Jinja2.
- **Referenciado por** [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py).
- **Composição** `base.html`, `componentes/estado.html`.
- **Variáveis encontradas em interpolação** `a`, `b`, `c`, `e`, `etiqueta_estado`, `f`, `k`, `p`, `r`, `t`, `v`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/rh_fila.html`

Fonte: [servicos/a0/templates/paginas/rh_fila.html](../../servicos/a0/templates/paginas/rh_fila.html).

Fornece o template paginas/rh_fila.html com Jinja2.
- **Referenciado por** [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py).
- **Composição** `base.html`, `componentes/icones.html`, `parciais/rh_fila_lista.html`.
- **Variáveis encontradas em interpolação** `abrir`, `icone`.
- **Ações no HTML** `/rh/fila/{{ abrir }}`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/rh_inicio.html`

Fonte: [servicos/a0/templates/paginas/rh_inicio.html](../../servicos/a0/templates/paginas/rh_inicio.html).

Fornece o template paginas/rh_inicio.html com Jinja2.
- **Referenciado por** [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py).
- **Composição** `base.html`, `componentes/icones.html`.
- **Variáveis encontradas em interpolação** `a`, `cor`, `href`, `icone`, `k`, `n`, `situacao`, `t`, `v`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/rh_mensagens.html`

Fonte: [servicos/a0/templates/paginas/rh_mensagens.html](../../servicos/a0/templates/paginas/rh_mensagens.html).

Fornece o template paginas/rh_mensagens.html com Jinja2.
- **Referenciado por** [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py).
- **Composição** `base.html`, `componentes/icones.html`, `parciais/rh_caixa_lista.html`.
- **Variáveis encontradas em interpolação** `abrir`, `f`, `filtro`, `icone`, `t`.
- **Ações no HTML** `/rh/mensagens/lista?filtro={{ filtro }}`, `/rh/mensagens/nova-form`, `/rh/mensagens/{{ abrir }}`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/rh_modelos.html`

Fonte: [servicos/a0/templates/paginas/rh_modelos.html](../../servicos/a0/templates/paginas/rh_modelos.html).

Fornece o template paginas/rh_modelos.html com Jinja2.
- **Referenciado por** [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py).
- **Composição** `base.html`.
- **Variáveis encontradas em interpolação** `abrir`, `m`.
- **Ações no HTML** `/rh/modelos/{{ abrir }}`, `/rh/modelos/{{ m.codigo }}`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/rh_referencias.html`

Fonte: [servicos/a0/templates/paginas/rh_referencias.html](../../servicos/a0/templates/paginas/rh_referencias.html).

Fornece o template paginas/rh_referencias.html com Jinja2.
- **Referenciado por** [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py).
- **Composição** `base.html`, `componentes/icones.html`.
- **Variáveis encontradas em interpolação** `busca`, `c`, `clin`, `icone`, `p`, `prof`.
- **Ações no HTML** `/rh/referencias/clinica`, `/rh/referencias/clinica/{{ c.id_clinica }}/ativo`, `/rh/referencias/importar`, `/rh/referencias/profissional`, `/rh/referencias/profissional/{{ p.id_profissional }}/ativo`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/saude.html`

Fonte: [servicos/a0/templates/paginas/saude.html](../../servicos/a0/templates/paginas/saude.html).

Fornece o template paginas/saude.html com Jinja2.
- **Referenciado por** [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py).
- **Composição** `base.html`, `componentes/icones.html`.
- **Variáveis encontradas em interpolação** `ambiente`, `c`, `i`, `icone`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/trafego.html`

Fonte: [servicos/a0/templates/paginas/trafego.html](../../servicos/a0/templates/paginas/trafego.html).

Fornece o template paginas/trafego.html com Jinja2.
- **Referenciado por** [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py).
- **Composição** `base.html`, `componentes/icones.html`, `parciais/trafego_lista.html`.
- **Variáveis encontradas em interpolação** `filtros`, `icone`, `selecionada`, `x`.
- **Ações no HTML** `/admin/trafego/lista`, `/admin/trafego/{{ selecionada }}`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/paginas/trocar_senha.html`

Fonte: [servicos/a0/templates/paginas/trocar_senha.html](../../servicos/a0/templates/paginas/trocar_senha.html).

Fornece o template paginas/trocar_senha.html com Jinja2.
- **Referenciado por** [servicos/a0/autenticacao/rotas.py](../../servicos/a0/autenticacao/rotas.py).
- **Composição** `simples.html`.
- **Variáveis encontradas em interpolação** `csrf`, `erro`.
- **Ações no HTML** `/trocar-senha`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/admin_assunto_form.html`

Fonte: [servicos/a0/templates/parciais/admin_assunto_form.html](../../servicos/a0/templates/parciais/admin_assunto_form.html).

Fornece o template parciais/admin_assunto_form.html com Jinja2.
- **Referenciado por** [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Variáveis encontradas em interpolação** `a`, `x`.
- **Ações no HTML** `/admin/assuntos/salvar`, `/admin/assuntos/{{ a.id_assunto }}/excluir`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/admin_assuntos_lista.html`

Fonte: [servicos/a0/templates/parciais/admin_assuntos_lista.html](../../servicos/a0/templates/parciais/admin_assuntos_lista.html).

Fornece o template parciais/admin_assuntos_lista.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/paginas/admin_assuntos.html](../../servicos/a0/templates/paginas/admin_assuntos.html), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Variáveis encontradas em interpolação** `a`, `nomes`, `p`.
- **Ações no HTML** `/admin/assuntos/{{ a.id_assunto }}`, `/admin/assuntos/{{ a.id_assunto }}/mover`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/admin_jobs.html`

Fonte: [servicos/a0/templates/parciais/admin_jobs.html](../../servicos/a0/templates/parciais/admin_jobs.html).

Fornece o template parciais/admin_jobs.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/paginas/admin_agendamentos.html](../../servicos/a0/templates/paginas/admin_agendamentos.html), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Variáveis encontradas em interpolação** `j`.
- **Ações no HTML** `/admin/agendamentos/{{ j.nome }}`, `/admin/agendamentos/{{ j.nome }}/executar`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/admin_teste_groq.html`

Fonte: [servicos/a0/templates/parciais/admin_teste_groq.html](../../servicos/a0/templates/parciais/admin_teste_groq.html).

Fornece o template parciais/admin_teste_groq.html com Jinja2.
- **Referenciado por** [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Variáveis encontradas em interpolação** `r`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/admin_teste_roteamento.html`

Fonte: [servicos/a0/templates/parciais/admin_teste_roteamento.html](../../servicos/a0/templates/parciais/admin_teste_roteamento.html).

Fornece o template parciais/admin_teste_roteamento.html com Jinja2.
- **Referenciado por** [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Variáveis encontradas em interpolação** `frase`, `rota`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/admin_usuario_form.html`

Fonte: [servicos/a0/templates/parciais/admin_usuario_form.html](../../servicos/a0/templates/parciais/admin_usuario_form.html).

Fornece o template parciais/admin_usuario_form.html com Jinja2.
- **Referenciado por** [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Variáveis encontradas em interpolação** `PERFIL_NOME`, `alvo`, `p`, `s`.
- **Ações no HTML** `/admin/usuarios/{{ alvo.id_usuario }}`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/admin_usuarios_lista.html`

Fonte: [servicos/a0/templates/parciais/admin_usuarios_lista.html](../../servicos/a0/templates/parciais/admin_usuarios_lista.html).

Fornece o template parciais/admin_usuarios_lista.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/paginas/admin_usuarios.html](../../servicos/a0/templates/paginas/admin_usuarios.html), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).
- **Variáveis encontradas em interpolação** `PERFIL_NOME`, `x`.
- **Ações no HTML** `/admin/usuarios/{{ x.id_usuario }}`, `/admin/usuarios/{{ x.id_usuario }}/desbloquear`, `/admin/usuarios/{{ x.id_usuario }}/redefinir-senha`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/agente_cartao.html`

Fonte: [servicos/a0/templates/parciais/agente_cartao.html](../../servicos/a0/templates/parciais/agente_cartao.html).

Fornece o template parciais/agente_cartao.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/paginas/admin_agentes.html](../../servicos/a0/templates/paginas/admin_agentes.html), [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py).
- **Composição** `componentes/icones.html`.
- **Variáveis encontradas em interpolação** `a`, `ac`, `acao`, `borda`, `icone`, `sit`, `teste`, `texto`.
- **Ações no HTML** `/admin/agentes/{{ a.agente }}/aprovar`, `/admin/agentes/{{ a.agente }}/cartao`, `/admin/agentes/{{ a.agente }}/desativar`, `/admin/agentes/{{ a.agente }}/editar`, `/admin/agentes/{{ a.agente }}/reativar`, `/admin/agentes/{{ a.agente }}/tarefa-teste`, `/admin/agentes/{{ a.agente }}/testar`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/aviso_detalhe.html`

Fonte: [servicos/a0/templates/parciais/aviso_detalhe.html](../../servicos/a0/templates/parciais/aviso_detalhe.html).

Fornece o template parciais/aviso_detalhe.html com Jinja2.
- **Referenciado por** [servicos/a0/web/mensagens.py](../../servicos/a0/web/mensagens.py).
- **Variáveis encontradas em interpolação** `e`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/chat_mensagem.html`

Fonte: [servicos/a0/templates/parciais/chat_mensagem.html](../../servicos/a0/templates/parciais/chat_mensagem.html).

Fornece o template parciais/chat_mensagem.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/paginas/chat.html](../../servicos/a0/templates/paginas/chat.html), [servicos/a0/templates/paginas/rh_chat.html](../../servicos/a0/templates/paginas/rh_chat.html), [servicos/a0/templates/parciais/chat_novas.html](../../servicos/a0/templates/parciais/chat_novas.html).
- **Composição** `componentes/icones.html`.
- **Variáveis encontradas em interpolação** `a`, `b`, `base_chat`, `c`, `cor`, `icone`, `k`, `m`, `nome_autor`, `v`, `x`.
- **Ações no HTML** `/rh/chat/cancelar`, `/rh/chat/executar`, `{{ base_chat or `.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/chat_novas.html`

Fonte: [servicos/a0/templates/parciais/chat_novas.html](../../servicos/a0/templates/parciais/chat_novas.html).

Fornece o template parciais/chat_novas.html com Jinja2.
- **Referenciado por** [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py), [servicos/a0/web/rh_chat.py](../../servicos/a0/web/rh_chat.py).
- **Composição** `parciais/chat_mensagem.html`, `parciais/chat_sentinela.html`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/chat_sentinela.html`

Fonte: [servicos/a0/templates/parciais/chat_sentinela.html](../../servicos/a0/templates/parciais/chat_sentinela.html).

Fornece o template parciais/chat_sentinela.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/paginas/chat.html](../../servicos/a0/templates/paginas/chat.html), [servicos/a0/templates/paginas/rh_chat.html](../../servicos/a0/templates/paginas/rh_chat.html), [servicos/a0/templates/parciais/chat_novas.html](../../servicos/a0/templates/parciais/chat_novas.html).
- **Variáveis encontradas em interpolação** `base_chat`, `depois`, `esperando`.
- **Ações no HTML** `{{ base_chat or `.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/codigo_registro.html`

Fonte: [servicos/a0/templates/parciais/codigo_registro.html](../../servicos/a0/templates/parciais/codigo_registro.html).

Fornece o template parciais/codigo_registro.html com Jinja2.
- **Referenciado por** [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py).
- **Variáveis encontradas em interpolação** `agente`, `codigo`, `validade_h`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/conversa_humana.html`

Fonte: [servicos/a0/templates/parciais/conversa_humana.html](../../servicos/a0/templates/parciais/conversa_humana.html).

Fornece o template parciais/conversa_humana.html com Jinja2.
- **Referenciado por** [servicos/a0/web/mensagens.py](../../servicos/a0/web/mensagens.py), [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py).
- **Composição** `componentes/estado.html`.
- **Variáveis encontradas em interpolação** `PERFIL_NOME`, `ch`, `etiqueta_status`, `m`.
- **Ações no HTML** `{{ '/rh/mensagens/' ~ ch.id_conversa_humana ~ '/responder' if lado == 'rh' else '/mensagens/conversa/' ~ ch.id_conversa_humana ~ '/responder' }}`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/conversa_nova.html`

Fonte: [servicos/a0/templates/parciais/conversa_nova.html](../../servicos/a0/templates/parciais/conversa_nova.html).

Fornece o template parciais/conversa_nova.html com Jinja2.
- **Referenciado por** [servicos/a0/web/mensagens.py](../../servicos/a0/web/mensagens.py), [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py).
- **Variáveis encontradas em interpolação** `acao`, `titulo`.
- **Ações no HTML** `{{ acao or '/mensagens/nova' }}`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/dados_contato.html`

Fonte: [servicos/a0/templates/parciais/dados_contato.html](../../servicos/a0/templates/parciais/dados_contato.html).

Fornece o template parciais/dados_contato.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/paginas/meus_dados.html](../../servicos/a0/templates/paginas/meus_dados.html), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py).
- **Variáveis encontradas em interpolação** `c`, `d`, `t`, `v`.
- **Ações no HTML** `/meus-dados/contato`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/dados_email.html`

Fonte: [servicos/a0/templates/parciais/dados_email.html](../../servicos/a0/templates/parciais/dados_email.html).

Fornece o template parciais/dados_email.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/paginas/meus_dados.html](../../servicos/a0/templates/paginas/meus_dados.html), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py).
- **Variáveis encontradas em interpolação** `c`, `erro_email`, `pendente`.
- **Ações no HTML** `/meus-dados/email`, `/meus-dados/email/confirmar`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/rh_caixa_lista.html`

Fonte: [servicos/a0/templates/parciais/rh_caixa_lista.html](../../servicos/a0/templates/parciais/rh_caixa_lista.html).

Fornece o template parciais/rh_caixa_lista.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/paginas/rh_mensagens.html](../../servicos/a0/templates/paginas/rh_mensagens.html), [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py).
- **Composição** `componentes/estado.html`.
- **Variáveis encontradas em interpolação** `PERFIL_NOME`, `ch`, `etiqueta_status`.
- **Ações no HTML** `/rh/mensagens/{{ ch.id_conversa_humana }}`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/rh_caso_detalhe.html`

Fonte: [servicos/a0/templates/parciais/rh_caso_detalhe.html](../../servicos/a0/templates/parciais/rh_caso_detalhe.html).

Fornece o template parciais/rh_caso_detalhe.html com Jinja2.
- **Referenciado por** [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py).
- **Composição** `componentes/estado.html`.
- **Variáveis encontradas em interpolação** `a`, `d`, `etiqueta_agente`, `etiqueta_estado`, `etiqueta_status`, `k`, `t`.
- **Ações no HTML** `/rh/casos/{{ k.id_caso }}/baixa`, `/rh/casos/{{ k.id_caso }}/retomar`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/rh_fila_detalhe.html`

Fonte: [servicos/a0/templates/parciais/rh_fila_detalhe.html](../../servicos/a0/templates/parciais/rh_fila_detalhe.html).

Fornece o template parciais/rh_fila_detalhe.html com Jinja2.
- **Referenciado por** [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py).
- **Composição** `componentes/estado.html`, `componentes/icones.html`.
- **Variáveis encontradas em interpolação** `a`, `d`, `erro`, `etiqueta_agente`, `etiqueta_estado`, `icone`, `k`, `t`.
- **Ações no HTML** `/rh/fila/{{ k.id_caso }}/decidir`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/rh_fila_lista.html`

Fonte: [servicos/a0/templates/parciais/rh_fila_lista.html](../../servicos/a0/templates/parciais/rh_fila_lista.html).

Fornece o template parciais/rh_fila_lista.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/paginas/rh_fila.html](../../servicos/a0/templates/paginas/rh_fila.html), [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py).
- **Variáveis encontradas em interpolação** `d`, `k`.
- **Ações no HTML** `/rh/fila/{{ k.id_caso }}`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/rh_modelo_form.html`

Fonte: [servicos/a0/templates/parciais/rh_modelo_form.html](../../servicos/a0/templates/parciais/rh_modelo_form.html).

Fornece o template parciais/rh_modelo_form.html com Jinja2.
- **Referenciado por** [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py).
- **Composição** `parciais/rh_modelo_previa.html`.
- **Variáveis encontradas em interpolação** `m`.
- **Ações no HTML** `/rh/modelos/{{ m.codigo }}`, `/rh/modelos/{{ m.codigo }}/previa`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/rh_modelo_previa.html`

Fonte: [servicos/a0/templates/parciais/rh_modelo_previa.html](../../servicos/a0/templates/parciais/rh_modelo_previa.html).

Fornece o template parciais/rh_modelo_previa.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/parciais/rh_modelo_form.html](../../servicos/a0/templates/parciais/rh_modelo_form.html), [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py).
- **Variáveis encontradas em interpolação** `previa`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/trafego_detalhe.html`

Fonte: [servicos/a0/templates/parciais/trafego_detalhe.html](../../servicos/a0/templates/parciais/trafego_detalhe.html).

Fornece o template parciais/trafego_detalhe.html com Jinja2.
- **Referenciado por** [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py).
- **Composição** `componentes/estado.html`.
- **Variáveis encontradas em interpolação** `etiqueta_agente`, `etiqueta_status`, `t`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/parciais/trafego_lista.html`

Fonte: [servicos/a0/templates/parciais/trafego_lista.html](../../servicos/a0/templates/parciais/trafego_lista.html).

Fornece o template parciais/trafego_lista.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/paginas/trafego.html](../../servicos/a0/templates/paginas/trafego.html), [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py).
- **Composição** `componentes/estado.html`.
- **Variáveis encontradas em interpolação** `etiqueta_agente`, `etiqueta_status`, `t`.
- **Ações no HTML** `/admin/trafego/{{ t.id_tarefa_agente }}`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/templates/simples.html`

Fonte: [servicos/a0/templates/simples.html](../../servicos/a0/templates/simples.html).

Fornece o template simples.html com Jinja2.
- **Referenciado por** [servicos/a0/templates/paginas/entrar.html](../../servicos/a0/templates/paginas/entrar.html), [servicos/a0/templates/paginas/erro.html](../../servicos/a0/templates/paginas/erro.html), [servicos/a0/templates/paginas/lida.html](../../servicos/a0/templates/paginas/lida.html), [servicos/a0/templates/paginas/privacidade.html](../../servicos/a0/templates/paginas/privacidade.html), [servicos/a0/templates/paginas/trocar_senha.html](../../servicos/a0/templates/paginas/trocar_senha.html).
- **Composição** `componentes/marca.html`.
- **Variáveis encontradas em interpolação** `csrf`, `logotipo`.
- **Validação e edição** Abra a tela ou a parcial pelo fluxo correspondente. Preserve nomes dos campos, destinos HTMX, contexto e seletores usados pelos scripts.

### `servicos/a0/web/__init__.py`

Fonte: [servicos/a0/web/__init__.py](../../servicos/a0/web/__init__.py).

Rotas das páginas (HTMX) por perfil.

- **Importado por** [servicos/a0/principal.py](../../servicos/a0/principal.py).
- **Outros imports** `importlib`.
- **Validação** Exercite a rota pelo perfil autorizado e confira sucesso, erro de entrada e autorização.
- `rotas_registradas()` (8–10).

### `servicos/a0/web/admin.py`

Fonte: [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py).

Painel do admin: usuários, assuntos (com Testar roteamento), integrações, parâmetros, agendamentos, histórico de alterações e restauração dos dados de demonstração. Toda mudança vai para configuracao.historico (segredos mascarados). Proteções: o admin não se desativa e o sistema nunca fica sem um admin ativo. Tabelas: cadastro.usuario/usuario_setor/parametro_sistema, configuracao.assunto/integracao/job/historico.

- **Importa no projeto** [pacotes/sinergia_comum/cifra.py](../../pacotes/sinergia_comum/cifra.py), [pacotes/sinergia_comum/config.py](../../pacotes/sinergia_comum/config.py), [servicos/a0/agendador/agenda.py](../../servicos/a0/agendador/agenda.py), [servicos/a0/auditoria.py](../../servicos/a0/auditoria.py), [servicos/a0/autenticacao/permissoes.py](../../servicos/a0/autenticacao/permissoes.py), [servicos/a0/autenticacao/senhas.py](../../servicos/a0/autenticacao/senhas.py), [servicos/a0/autenticacao/sessao.py](../../servicos/a0/autenticacao/sessao.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/entrega/email.py](../../servicos/a0/entrega/email.py), [servicos/a0/llm.py](../../servicos/a0/llm.py), [servicos/a0/parametros.py](../../servicos/a0/parametros.py), [servicos/a0/roteamento/assuntos.py](../../servicos/a0/roteamento/assuntos.py), [servicos/a0/roteamento/classificar.py](../../servicos/a0/roteamento/classificar.py), [servicos/a0/web/visual.py](../../servicos/a0/web/visual.py), [servicos/db_init/restaurar.py](../../servicos/db_init/restaurar.py).
- **Outros imports** `__future__`, `fastapi`, `fastapi.responses`, `json`.
- **Referências de banco** `cadastro.colaborador`, `cadastro.parametro_sistema`, `cadastro.setor`, `cadastro.usuario`, `cadastro.usuario_setor`, `configuracao.assunto`, `configuracao.historico`, `configuracao.integracao`, `configuracao.job`, `orquestracao.log_acesso`.
- **Leituras SQL explícitas** `cadastro.colaborador`, `cadastro.parametro_sistema`, `cadastro.setor`, `cadastro.usuario`, `cadastro.usuario_setor`, `configuracao.assunto`, `configuracao.historico`, `configuracao.integracao`, `configuracao.job`, `orquestracao.log_acesso`.
- **Escritas SQL explícitas** `cadastro.parametro_sistema`, `cadastro.usuario`, `cadastro.usuario_setor`, `configuracao.assunto`, `configuracao.integracao`, `configuracao.job`.
- **Validação** Exercite a rota pelo perfil autorizado e confira sucesso, erro de entrada e autorização.
- `_aviso(tipo: str, texto: str) → dict` (29–30).
- `_usuarios(busca: str, perfil: str) → list[dict]` (34–46).
- `tela_usuarios(request: Request, busca: str='', perfil: str='', u: dict=Depends(ADMIN))` (50–52). Rota `rotas.get('/admin/usuarios')`.
- `_lista_usuarios(request: Request, aviso: tuple[str, str])` (55–56).
- `_admins_ativos(con, exceto: int | None=None) → int` (59–60).
- `criar_usuario(request: Request, u: dict=Depends(ADMIN))` (64–87). Rota `rotas.post('/admin/usuarios')`.
- `form_usuario(request: Request, id_usuario: int, u: dict=Depends(ADMIN))` (91–97). Rota `rotas.get('/admin/usuarios/{id_usuario}')`.
- `editar_usuario(request: Request, id_usuario: int, u: dict=Depends(ADMIN))` (101–126). Rota `rotas.post('/admin/usuarios/{id_usuario}')`.
- `desbloquear(request: Request, id_usuario: int, u: dict=Depends(ADMIN))` (130–134). Rota `rotas.post('/admin/usuarios/{id_usuario}/desbloquear')`.
- `redefinir_senha(request: Request, id_usuario: int, u: dict=Depends(ADMIN))` (138–143). Rota `rotas.post('/admin/usuarios/{id_usuario}/redefinir-senha')`.
- `tela_assuntos(request: Request, u: dict=Depends(ADMIN))` (151–153). Rota `rotas.get('/admin/assuntos')`.
- `novo_assunto(request: Request, u: dict=Depends(ADMIN))` (157–159). Rota `rotas.get('/admin/assuntos/novo')`.
- `form_assunto(request: Request, id_assunto: int, u: dict=Depends(ADMIN))` (163–167). Rota `rotas.get('/admin/assuntos/{id_assunto}')`.
- `_lista_assuntos(request: Request, aviso: tuple[str, str])` (170–173).
- `salvar_assunto(request: Request, id_assunto: int | None=Form(None), nome: str=Form(...), descricao: str=Form(...), palavras_chave: str=Form(''), exemplos: str=Form(''), agente_destino: str=Form(...), acao_destino: str=Form(''), intencao: str=Form(''), ordem: int=Form(100), prioridade: str=Form('NORMAL'), ativo: bool=Form(False), u: dict=Depends(ADMIN))` (177–204). Rota `rotas.post('/admin/assuntos/salvar')`.
- `mover_assunto(request: Request, id_assunto: int, direcao: str=Form(...), u: dict=Depends(ADMIN))` (208–220). Rota `rotas.post('/admin/assuntos/{id_assunto}/mover')`.
- `excluir_assunto(request: Request, id_assunto: int, u: dict=Depends(ADMIN))` (224–231). Rota `rotas.post('/admin/assuntos/{id_assunto}/excluir')`.
- `testar_roteamento(request: Request, frase: str=Form(...), u: dict=Depends(ADMIN))` (235–238). Rota `rotas.post('/admin/assuntos/testar')`.
- `tela_integracoes(request: Request, u: dict=Depends(ADMIN))` (243–251). Rota `rotas.get('/admin/integracoes')`.
- `salvar_groq(request: Request, url_base: str=Form(...), chave: str=Form(''), apagar_chave: bool=Form(False), modelo_rapido: str=Form(...), modelo_principal: str=Form(...), tempo_limite_s: int=Form(20), ativo: bool=Form(False), u: dict=Depends(ADMIN))` (255–269). Rota `rotas.post('/admin/integracoes/groq')`.
- `testar_groq(request: Request, u: dict=Depends(ADMIN))` (273–275). Rota `rotas.post('/admin/integracoes/groq/testar')`.
- `salvar_smtp(request: Request, host: str=Form(...), porta: int=Form(...), remetente: str=Form(...), u: dict=Depends(ADMIN))` (279–286). Rota `rotas.post('/admin/integracoes/smtp')`.
- `testar_smtp(request: Request, para: str=Form(''), u: dict=Depends(ADMIN))` (290–299). Rota `rotas.post('/admin/integracoes/smtp/testar')`.
- `tela_parametros(request: Request, u: dict=Depends(ADMIN))` (304–306). Rota `rotas.get('/admin/parametros')`.
- `salvar_parametro(request: Request, chave: str, valor: str=Form(...), u: dict=Depends(ADMIN))` (310–328). Rota `rotas.post('/admin/parametros/{chave}')`.
- `_jobs() → list[dict]` (332–338).
- `tela_agendamentos(request: Request, u: dict=Depends(ADMIN))` (342–343). Rota `rotas.get('/admin/agendamentos')`.
- `salvar_job(request: Request, nome: str, agendamento: str=Form(...), ativo: bool=Form(False), u: dict=Depends(ADMIN))` (347–362). Rota `rotas.post('/admin/agendamentos/{nome}')`.
- `executar_job(request: Request, nome: str, u: dict=Depends(ADMIN))` (366–372). Rota `rotas.post('/admin/agendamentos/{nome}/executar')`.
- `tela_historico(request: Request, objeto: str='', pagina_n: int=1, u: dict=Depends(ADMIN))` (377–383). Rota `rotas.get('/admin/historico')`.
- `tela_restaurar(request: Request, u: dict=Depends(ADMIN))` (388–389). Rota `rotas.get('/admin/restaurar')`.
- `restaurar(request: Request, confirmacao: str=Form(''), u: dict=Depends(ADMIN))` (393–411). Rota `rotas.post('/admin/restaurar')`.

### `servicos/a0/web/admin_agentes.py`

Fonte: [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py).

Painel do admin: agentes (cadastro, aprovação, conexão, teste), tráfego entre agentes e saúde do sistema. Tráfego também em leitura para o RH. Tabelas: configuracao.agente, codigo_registro, orquestracao.tarefa_agente.

- **Importa no projeto** [pacotes/sinergia_comum/config.py](../../pacotes/sinergia_comum/config.py), [pacotes/sinergia_contratos/__init__.py](../../pacotes/sinergia_contratos/__init__.py), [servicos/a0/agentes/cadastro.py](../../servicos/a0/agentes/cadastro.py), [servicos/a0/agentes/cliente.py](../../servicos/a0/agentes/cliente.py), [servicos/a0/autenticacao/permissoes.py](../../servicos/a0/autenticacao/permissoes.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/entrega/email.py](../../servicos/a0/entrega/email.py), [servicos/a0/llm.py](../../servicos/a0/llm.py), [servicos/a0/web/visual.py](../../servicos/a0/web/visual.py).
- **Outros imports** `__future__`, `fastapi`, `json`.
- **Referências de banco** `configuracao.agente`, `orquestracao.entrega`, `orquestracao.tarefa_agente`, `public.migracao_aplicada`.
- **Leituras SQL explícitas** `orquestracao.entrega`, `orquestracao.tarefa_agente`, `public.migracao_aplicada`.
- **Validação** Exercite a rota pelo perfil autorizado e confira sucesso, erro de entrada e autorização.
- `_aviso(tipo: str, texto: str) → dict` (25–26).
- `tela_agentes(request: Request, u: dict=Depends(ADMIN))` (31–32). Rota `rotas.get('/admin/agentes')`.
- `_cartao(request: Request, agente: str, headers: dict | None=None, extra: dict | None=None)` (35–37).
- `cartao_agente(request: Request, agente: str, u: dict=Depends(ADMIN))` (41–42). Rota `rotas.get('/admin/agentes/{agente}/cartao')`.
- `aprovar(request: Request, agente: str, u: dict=Depends(ADMIN))` (46–51). Rota `rotas.post('/admin/agentes/{agente}/aprovar')`.
- `desativar(request: Request, agente: str, u: dict=Depends(ADMIN))` (55–57). Rota `rotas.post('/admin/agentes/{agente}/desativar')`.
- `reativar(request: Request, agente: str, u: dict=Depends(ADMIN))` (61–63). Rota `rotas.post('/admin/agentes/{agente}/reativar')`.
- `editar(request: Request, agente: str, modo: str=Form(...), esquema: str=Form(...), host: str=Form(...), porta: int=Form(...), tempo_limite_s: int=Form(...), tempo_limite_assincrono_min: int=Form(...), tentativas: int=Form(...), verificar_certificado: bool=Form(False), caminho_certificado: str=Form(''), u: dict=Depends(ADMIN))` (67–77). Rota `rotas.post('/admin/agentes/{agente}/editar')`.
- `testar(request: Request, agente: str, u: dict=Depends(ADMIN))` (81–83). Rota `rotas.post('/admin/agentes/{agente}/testar')`.
- `tarefa_teste(request: Request, agente: str, acao: str=Form(...), u: dict=Depends(ADMIN))` (87–95). Rota `rotas.post('/admin/agentes/{agente}/tarefa-teste')`.
- `gerar_codigo(request: Request, agente: str=Form(''), validade_h: int=Form(24), u: dict=Depends(ADMIN))` (99–101). Rota `rotas.post('/admin/agentes/codigo')`.
- `_consulta_trafego(f: dict, limite: int=100) → list[dict]` (108–126).
- `tela_trafego(request: Request, u: dict=Depends(LEITURA_TRAFEGO))` (130–137). Rota `rotas.get('/admin/trafego')`.
- `lista_trafego(request: Request, u: dict=Depends(LEITURA_TRAFEGO))` (141–143). Rota `rotas.get('/admin/trafego/lista')`.
- `detalhe_trafego(request: Request, id_tarefa: int, u: dict=Depends(LEITURA_TRAFEGO))` (147–151). Rota `rotas.get('/admin/trafego/{id_tarefa}')`.
- `verificar_saude() → list[dict]` (155–181).
- `tela_saude(request: Request, u: dict=Depends(ADMIN))` (185–187). Rota `rotas.get('/admin/saude')`.

### `servicos/a0/web/dashboard.py`

Fonte: [servicos/a0/web/dashboard.py](../../servicos/a0/web/dashboard.py).

Dashboards (seção 11.3) a partir das visões de `relatorio` (grupo mínimo já aplicado no banco). Recorte por perfil (seção 10.2): RH e auditor veem a empresa toda; o gestor só os setores dele; o TST vê visão geral, absenteísmo e SST. Valores protegidos (NULL nas visões) aparecem como "menos de 5". Os dados dos gráficos vão para a página em JSON (<script type="application/json">) e o Chart.js desenha.

- **Importa no projeto** [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [servicos/a0/autenticacao/permissoes.py](../../servicos/a0/autenticacao/permissoes.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/web/visual.py](../../servicos/a0/web/visual.py).
- **Outros imports** `__future__`, `collections`, `datetime`, `fastapi`, `json`.
- **Referências de banco** `cadastro.area`, `cadastro.setor`, `relatorio.vw_absenteismo_mensal`, `relatorio.vw_alertas_resumo`, `relatorio.vw_atestados_status`, `relatorio.vw_casos_estado`, `relatorio.vw_entregas_status`, `relatorio.vw_ferias_proximas`, `relatorio.vw_fila_validacao_rh`, `relatorio.vw_situacao_colaborador`, `relatorio.vw_sst_pendencias`.
- **Leituras SQL explícitas** `cadastro.area`, `cadastro.setor`, `relatorio.vw_absenteismo_mensal`, `relatorio.vw_alertas_resumo`, `relatorio.vw_atestados_status`, `relatorio.vw_casos_estado`, `relatorio.vw_entregas_status`, `relatorio.vw_ferias_proximas`, `relatorio.vw_fila_validacao_rh`, `relatorio.vw_situacao_colaborador`, `relatorio.vw_sst_pendencias`.
- **Validação** Exercite a rota pelo perfil autorizado e confira sucesso, erro de entrada e autorização.
- `_mes(d: date) → str` (33–34).
- `recorte(u: dict, area: int | None, setor: int | None) → dict` (37–49). Decide o nível das visões (EMPRESA, AREA, SETOR) e os filtros permitidos para o perfil.
- `_where(r: dict, prefixo: str='') → tuple[str, dict]` (52–61).
- `_soma(valores) → int | None` (64–69). Soma valores protegidos: se algum grupo está protegido, o total não pode ser mostrado com exatidão.
- `_exib(v) → str` (72–73).
- `grafico(id_: str, titulo: str, rotulos: list, series: list[dict], tipo: str='bar', unidade: str='', horizontal: bool=False, descricao: str='') → dict` (76–79).
- `dados_aba(aba: str, r: dict, meses: int) → dict` (82–166).
- `tela_dashboard(request: Request, aba: str='geral', meses: int=12, area: int | None=None, setor: int | None=None, u: dict=Depends(LEITORES))` (170–190). Rota `rotas.get('/dashboard')`.

### `servicos/a0/web/funcionario.py`

Fonte: [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py).

Portal do funcionário (pensado primeiro para o celular): início, chat, registrar ausência, meus atestados e meus dados. As mensagens ficam em web/mensagens.py (compartilhadas com gestor, TST e auditor). Tabelas: orquestracao.conversa/mensagem/caso/arquivo/verificacao_contato, cadastro.colaborador (só contato), afastamento.atestado (histórico, leitura).

- **Importado por** [servicos/a0/web/inicio.py](../../servicos/a0/web/inicio.py).
- **Importa no projeto** [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [servicos/a0/agentes/cliente.py](../../servicos/a0/agentes/cliente.py), [servicos/a0/api/agentes.py](../../servicos/a0/api/agentes.py), [servicos/a0/arquivos.py](../../servicos/a0/arquivos.py), [servicos/a0/auditoria.py](../../servicos/a0/auditoria.py), [servicos/a0/autenticacao/permissoes.py](../../servicos/a0/autenticacao/permissoes.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/casos/estados.py](../../servicos/a0/casos/estados.py), [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py), [servicos/a0/entrega/email.py](../../servicos/a0/entrega/email.py), [servicos/a0/grafo/conversa.py](../../servicos/a0/grafo/conversa.py), [servicos/a0/grafo/mensagens.py](../../servicos/a0/grafo/mensagens.py), [servicos/a0/modelos_mensagem.py](../../servicos/a0/modelos_mensagem.py), [servicos/a0/roteamento/assuntos.py](../../servicos/a0/roteamento/assuntos.py), [servicos/a0/seguranca.py](../../servicos/a0/seguranca.py), [servicos/a0/web/visual.py](../../servicos/a0/web/visual.py).
- **Outros imports** `__future__`, `datetime`, `fastapi`, `fastapi.responses`, `json`, `secrets`, `starlette.datastructures`.
- **Referências de banco** `afastamento.atestado`, `afastamento.baixa_fisica`, `cadastro.area`, `cadastro.cargo`, `cadastro.colaborador`, `cadastro.setor`, `orquestracao.arquivo`, `orquestracao.caso`, `orquestracao.caso_transicao`, `orquestracao.conversa`, `orquestracao.conversa_humana`, `orquestracao.entrega`, `orquestracao.mensagem_humana`, `orquestracao.tarefa_agente`, `orquestracao.verificacao_contato`.
- **Leituras SQL explícitas** `afastamento.atestado`, `afastamento.baixa_fisica`, `cadastro.area`, `cadastro.cargo`, `cadastro.colaborador`, `cadastro.setor`, `orquestracao.arquivo`, `orquestracao.caso`, `orquestracao.caso_transicao`, `orquestracao.entrega`, `orquestracao.tarefa_agente`, `orquestracao.verificacao_contato`.
- **Escritas SQL explícitas** `cadastro.colaborador`, `orquestracao.caso`, `orquestracao.conversa_humana`, `orquestracao.mensagem_humana`, `orquestracao.verificacao_contato`.
- **Validação** Exercite a rota pelo perfil autorizado e confira sucesso, erro de entrada e autorização.
- `_colaborador(u: dict) → dict` (39–42).
- `tela_inicio(request: Request, u: dict)` (46–55).
- `tela_chat(request: Request, u: dict=Depends(FUNC))` (60–67). Rota `rotas.get('/chat')`.
- `_ctx_chat(conv: dict, msgs: list[dict]) → dict` (70–77).
- `esperando(msgs: list[dict], estados_caso: dict) → list[int]` (80–83). Mensagens que podem mudar sozinhas: 'aguardando o agente' e campos lidos ainda sem conferência.
- `chat_novas(request: Request, depois: int=0, esperando_ids: str='', u: dict=Depends(FUNC))` (87–96). Rota `rotas.get('/chat/novas')`.
- `chat_mensagem(request: Request, u: dict=Depends(FUNC))` (100–128). Rota `rotas.post('/chat/mensagem')`.
- `chat_nova(u: dict=Depends(FUNC))` (132–134). Rota `rotas.post('/chat/nova')`.
- `chat_arquivo(id_arquivo: int, u: dict=Depends(exigir('COLABORADOR', 'RH')))` (138–144). Rota `rotas.get('/chat/arquivo/{id_arquivo}')`.
- `tela_ausencia(request: Request, u: dict=Depends(FUNC))` (149–150). Rota `rotas.get('/ausencia')`.
- `registrar_ausencia(request: Request, tipo: str=Form(...), inicio: str=Form(...), dias: int=Form(...), data_emissao: str=Form(''), prof_nome: str=Form(''), prof_conselho: str=Form('CRM'), prof_numero: str=Form(''), prof_uf: str=Form('SP'), clinica: str=Form(''), arquivo: UploadFile | None=File(None), u: dict=Depends(FUNC))` (154–201). Rota `rotas.post('/ausencia')`.
- `tela_atestados(request: Request, u: dict=Depends(FUNC))` (206–220). Rota `rotas.get('/atestados')`.
- `_ctx_dados(u: dict, **extra) → dict` (224–228).
- `tela_dados(request: Request, u: dict=Depends(FUNC))` (232–233). Rota `rotas.get('/meus-dados')`.
- `salvar_contato(request: Request, telefone: str=Form(''), preferencia_aviso: str=Form('PAINEL'), u: dict=Depends(FUNC))` (237–247). Rota `rotas.post('/meus-dados/contato')`.
- `pedir_troca_email(request: Request, email_novo: str=Form(...), u: dict=Depends(FUNC))` (251–266). Rota `rotas.post('/meus-dados/email')`.
- `confirmar_email(request: Request, codigo: str=Form(...), u: dict=Depends(FUNC))` (270–296). Rota `rotas.post('/meus-dados/email/confirmar')`.
- `pedir_ao_rh(request: Request, campo: str=Form(...), texto: str=Form(''), u: dict=Depends(FUNC))` (300–307). Rota `rotas.post('/meus-dados/pedir-rh')`.

### `servicos/a0/web/inicio.py`

Fonte: [servicos/a0/web/inicio.py](../../servicos/a0/web/inicio.py).

Página inicial: o funcionário vê o portal; os demais perfis vão para a página de entrada deles.

- **Importa no projeto** [servicos/a0/autenticacao/permissoes.py](../../servicos/a0/autenticacao/permissoes.py), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py), [servicos/a0/web/visual.py](../../servicos/a0/web/visual.py).
- **Outros imports** `__future__`, `fastapi`, `fastapi.responses`.
- **Validação** Exercite a rota pelo perfil autorizado e confira sucesso, erro de entrada e autorização.
- `inicio(request: Request, u: dict=Depends(exigir()))` (15–20). Rota `rotas.get('/')`.

### `servicos/a0/web/mensagens.py`

Fonte: [servicos/a0/web/mensagens.py](../../servicos/a0/web/mensagens.py).

Mensagens de quem não é do RH (funcionário, gestor, TST, auditor): avisos do sistema (entregas no painel) e conversas com o RH (caixa do RH). Também o link "marcar como lida" dos e-mails. Tabelas: orquestracao.entrega, conversa_humana, mensagem_humana.

- **Importa no projeto** [servicos/a0/autenticacao/permissoes.py](../../servicos/a0/autenticacao/permissoes.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/entrega/servico.py](../../servicos/a0/entrega/servico.py), [servicos/a0/seguranca.py](../../servicos/a0/seguranca.py), [servicos/a0/web/visual.py](../../servicos/a0/web/visual.py).
- **Outros imports** `__future__`, `fastapi`, `fastapi.responses`, `json`.
- **Referências de banco** `cadastro.usuario`, `orquestracao.conversa_humana`, `orquestracao.entrega`, `orquestracao.mensagem_humana`.
- **Leituras SQL explícitas** `cadastro.usuario`, `orquestracao.conversa_humana`, `orquestracao.entrega`, `orquestracao.mensagem_humana`.
- **Escritas SQL explícitas** `orquestracao.conversa_humana`, `orquestracao.mensagem_humana`.
- **Validação** Exercite a rota pelo perfil autorizado e confira sucesso, erro de entrada e autorização.
- `_avisos(u: dict, limite: int=60) → list[dict]` (23–26).
- `_conversas(u: dict) → list[dict]` (29–33).
- `_conversa(u: dict, idch: int) → dict` (36–42).
- `tela_mensagens(request: Request, conversa: int | None=None, u: dict=Depends(PESSOA))` (46–51). Rota `rotas.get('/mensagens')`.
- `nova_form(request: Request, u: dict=Depends(PESSOA))` (55–56). Rota `rotas.get('/mensagens/nova-form')`.
- `ver_aviso(request: Request, id_entrega: int, u: dict=Depends(PESSOA))` (60–67). Rota `rotas.get('/mensagens/aviso/{id_entrega}')`.
- `ver_conversa(request: Request, idch: int, u: dict=Depends(PESSOA))` (71–74). Rota `rotas.get('/mensagens/conversa/{idch}')`.
- `responder(request: Request, idch: int, texto: str=Form(...), u: dict=Depends(PESSOA))` (78–87). Rota `rotas.post('/mensagens/conversa/{idch}/responder')`.
- `nova(request: Request, assunto: str=Form(...), texto: str=Form(...), u: dict=Depends(PESSOA))` (91–102). Rota `rotas.post('/mensagens/nova')`.
- `lida_por_email(request: Request, id_entrega: int, token: str='')` (106–110). Rota `rotas.get('/entregas/{id_entrega}/lida')`. Link do e-mail: marca como lida sem precisar entrar (token assinado).

### `servicos/a0/web/rh.py`

Fonte: [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py).

Telas do RH: início, casos (linha do tempo, baixa do original, retomar acompanhamento), alertas (leitura), médicos e clínicas (lista de referência), modelos de mensagem e colaboradores (ficha, sem CID). A fila de validação e a caixa de mensagens ficam em web/rh_fila.py. O RH nunca vê CID: ele não existe no banco. Tabelas: orquestracao.caso/caso_transicao, apoio.alerta (leitura), cadastro.profissional_saude/clinica, configuracao.modelo_mensagem, cadastro.* (leitura).

- **Importa no projeto** [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [servicos/a0/agentes/cliente.py](../../servicos/a0/agentes/cliente.py), [servicos/a0/auditoria.py](../../servicos/a0/auditoria.py), [servicos/a0/autenticacao/permissoes.py](../../servicos/a0/autenticacao/permissoes.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/casos/estados.py](../../servicos/a0/casos/estados.py), [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py), [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py), [servicos/a0/web/visual.py](../../servicos/a0/web/visual.py).
- **Outros imports** `__future__`, `collections`, `csv`, `fastapi`, `io`, `json`.
- **Referências de banco** `afastamento.atestado`, `afastamento.baixa_fisica`, `apoio.alerta`, `apoio.alerta_historico`, `apoio.entrega_epi`, `cadastro.area`, `cadastro.beneficio`, `cadastro.cargo`, `cadastro.cargo_epi`, `cadastro.clinica`, `cadastro.colaborador`, `cadastro.colaborador_beneficio`, `cadastro.colaborador_treinamento`, `cadastro.epi`, `cadastro.exame_colaborador`, `cadastro.ferias`, `cadastro.municipio`, `cadastro.periodo_aquisitivo`, `cadastro.profissional_saude`, `cadastro.setor`, `cadastro.treinamento`, `configuracao.modelo_mensagem`, `orquestracao.caso`, `orquestracao.conversa_humana`, `orquestracao.decisao`, `orquestracao.entrega`, `orquestracao.tarefa_agente`, `relatorio.vw_situacao_colaborador`.
- **Leituras SQL explícitas** `afastamento.atestado`, `afastamento.baixa_fisica`, `apoio.alerta`, `apoio.alerta_historico`, `apoio.entrega_epi`, `cadastro.area`, `cadastro.beneficio`, `cadastro.cargo`, `cadastro.cargo_epi`, `cadastro.clinica`, `cadastro.colaborador`, `cadastro.colaborador_beneficio`, `cadastro.colaborador_treinamento`, `cadastro.epi`, `cadastro.exame_colaborador`, `cadastro.ferias`, `cadastro.municipio`, `cadastro.periodo_aquisitivo`, `cadastro.profissional_saude`, `cadastro.setor`, `cadastro.treinamento`, `configuracao.modelo_mensagem`, `orquestracao.caso`, `orquestracao.conversa_humana`, `orquestracao.decisao`, `orquestracao.entrega`, `orquestracao.tarefa_agente`, `relatorio.vw_situacao_colaborador`.
- **Escritas SQL explícitas** `cadastro.clinica`, `cadastro.profissional_saude`, `configuracao.modelo_mensagem`.
- **Validação** Exercite a rota pelo perfil autorizado e confira sucesso, erro de entrada e autorização.
- `_aviso(tipo: str, texto: str) → dict` (30–31).
- `inicio_rh(request: Request, u: dict=Depends(RH))` (36–50). Rota `rotas.get('/rh')`.
- `tela_casos(request: Request, estado: str='', busca: str='', pagina_n: int=1, abrir: int | None=None, u: dict=Depends(RH))` (55–68). Rota `rotas.get('/rh/casos')`.
- `_caso_completo(id_caso: int) → dict` (71–78).
- `detalhe_caso(request: Request, id_caso: int, u: dict=Depends(RH))` (82–83). Rota `rotas.get('/rh/casos/{id_caso}')`.
- `baixa_original(request: Request, id_caso: int, u: dict=Depends(RH))` (87–102). Rota `rotas.post('/rh/casos/{id_caso}/baixa')`.
- `retomar(request: Request, id_caso: int, motivo: str=Form(''), u: dict=Depends(RH))` (106–111). Rota `rotas.post('/rh/casos/{id_caso}/retomar')`.
- `tela_alertas(request: Request, codigo: str='', status: str='abertos', u: dict=Depends(RH))` (116–134). Rota `rotas.get('/rh/alertas')`.
- `tela_referencias(request: Request, busca: str='', u: dict=Depends(RH))` (139–144). Rota `rotas.get('/rh/referencias')`.
- `salvar_profissional(request: Request, id_profissional: int | None=Form(None), nome: str=Form(...), conselho: str=Form(...), numero: str=Form(...), uf: str=Form(...), u: dict=Depends(RH))` (148–163). Rota `rotas.post('/rh/referencias/profissional')`.
- `ativar_profissional(request: Request, id_profissional: int, ativo: bool=Form(...), u: dict=Depends(RH))` (167–171). Rota `rotas.post('/rh/referencias/profissional/{id_profissional}/ativo')`.
- `salvar_clinica(request: Request, id_clinica: int | None=Form(None), nome: str=Form(...), cnpj: str=Form(''), u: dict=Depends(RH))` (175–188). Rota `rotas.post('/rh/referencias/clinica')`.
- `ativar_clinica(request: Request, id_clinica: int, ativo: bool=Form(...), u: dict=Depends(RH))` (192–196). Rota `rotas.post('/rh/referencias/clinica/{id_clinica}/ativo')`.
- `importar_csv(request: Request, arquivo: UploadFile=File(...), u: dict=Depends(RH))` (200–221). Rota `rotas.post('/rh/referencias/importar')`. Planilha CSV (separador ; ou ,) com colunas nome, conselho, numero, uf.
- `tela_modelos(request: Request, abrir: str | None=None, u: dict=Depends(RH))` (230–232). Rota `rotas.get('/rh/modelos')`.
- `editar_modelo(request: Request, codigo: str, u: dict=Depends(RH))` (236–240). Rota `rotas.get('/rh/modelos/{codigo}')`.
- `_previa(titulo: str, texto: str) → dict` (243–248).
- `previa_modelo(request: Request, codigo: str, titulo: str=Form(''), texto: str=Form(''), u: dict=Depends(RH))` (252–253). Rota `rotas.post('/rh/modelos/{codigo}/previa')`.
- `salvar_modelo(request: Request, codigo: str, titulo: str=Form(...), texto: str=Form(...), ativo: bool=Form(False), u: dict=Depends(RH))` (257–273). Rota `rotas.post('/rh/modelos/{codigo}')`.
- `tela_colaboradores(request: Request, busca: str='', setor: int | None=None, situacao: str='ATIVO', u: dict=Depends(RH))` (278–298). Rota `rotas.get('/rh/colaboradores')`.
- `ficha(request: Request, id_colaborador: int, u: dict=Depends(RH))` (302–328). Rota `rotas.get('/rh/colaboradores/{id_colaborador}')`.

### `servicos/a0/web/rh_chat.py`

Fonte: [servicos/a0/web/rh_chat.py](../../servicos/a0/web/rh_chat.py).

Página do chat de dados do RH (usa chat_rh/servico.py).

- **Importa no projeto** [servicos/a0/autenticacao/permissoes.py](../../servicos/a0/autenticacao/permissoes.py), [servicos/a0/chat_rh/servico.py](../../servicos/a0/chat_rh/servico.py), [servicos/a0/grafo/mensagens.py](../../servicos/a0/grafo/mensagens.py), [servicos/a0/web/visual.py](../../servicos/a0/web/visual.py).
- **Outros imports** `__future__`, `fastapi`, `fastapi.responses`, `json`.
- **Validação** Exercite a rota pelo perfil autorizado e confira sucesso, erro de entrada e autorização.
- `_ctx(conv: dict, msgs: list[dict], **extra) → dict` (21–25).
- `tela(request: Request, u: dict=Depends(RH))` (29–35). Rota `rotas.get('/rh/chat')`.
- `novas(request: Request, depois: int=0, esperando_ids: str='', u: dict=Depends(RH))` (39–47). Rota `rotas.get('/rh/chat/novas')`.
- `mensagem(texto: str=Form(''), u: dict=Depends(RH))` (51–54). Rota `rotas.post('/rh/chat/mensagem')`.
- `executar(id_mensagem: int=Form(...), u: dict=Depends(RH))` (58–60). Rota `rotas.post('/rh/chat/executar')`.
- `cancelar(id_mensagem: int=Form(...), u: dict=Depends(RH))` (64–66). Rota `rotas.post('/rh/chat/cancelar')`.
- `nova(u: dict=Depends(RH))` (70–72). Rota `rotas.post('/rh/chat/nova')`.

### `servicos/a0/web/rh_fila.py`

Fonte: [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py).

RH: fila de validação (seção 10.6) e caixa de mensagens com funcionários, gestores, TST e auditor. Fila: casos em EM_VALIDACAO_RH com divergências, anexo (abrir o documento fica em log_acesso) e as decisões Validar, Validar e adicionar à lista, Pedir correção, Rejeitar — cada uma chama a1.aplicar_decisao_rh e segue os eventos. Caixa: responder gera o evento mensagem_rh.nova (→ a3.avisar_evento). Tabelas: orquestracao.caso, conversa_humana, mensagem_humana; cadastro.profissional_saude/clinica (lista).

- **Importado por** [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py).
- **Importa no projeto** [servicos/a0/agentes/cliente.py](../../servicos/a0/agentes/cliente.py), [servicos/a0/arquivos.py](../../servicos/a0/arquivos.py), [servicos/a0/auditoria.py](../../servicos/a0/auditoria.py), [servicos/a0/autenticacao/permissoes.py](../../servicos/a0/autenticacao/permissoes.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/casos/eventos.py](../../servicos/a0/casos/eventos.py), [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py), [servicos/a0/entrega/servico.py](../../servicos/a0/entrega/servico.py), [servicos/a0/fundo.py](../../servicos/a0/fundo.py), [servicos/a0/web/visual.py](../../servicos/a0/web/visual.py).
- **Outros imports** `__future__`, `fastapi`, `json`.
- **Referências de banco** `cadastro.cargo`, `cadastro.clinica`, `cadastro.colaborador`, `cadastro.profissional_saude`, `cadastro.setor`, `cadastro.usuario`, `orquestracao.arquivo`, `orquestracao.caso`, `orquestracao.caso_transicao`, `orquestracao.conversa_humana`, `orquestracao.mensagem_humana`, `orquestracao.tarefa_agente`.
- **Leituras SQL explícitas** `cadastro.cargo`, `cadastro.colaborador`, `cadastro.setor`, `cadastro.usuario`, `orquestracao.arquivo`, `orquestracao.caso`, `orquestracao.caso_transicao`, `orquestracao.conversa_humana`, `orquestracao.mensagem_humana`, `orquestracao.tarefa_agente`.
- **Escritas SQL explícitas** `cadastro.clinica`, `cadastro.profissional_saude`, `orquestracao.caso`, `orquestracao.conversa_humana`, `orquestracao.mensagem_humana`.
- **Validação** Exercite a rota pelo perfil autorizado e confira sucesso, erro de entrada e autorização.
- `_aviso(tipo: str, texto: str) → dict` (26–27).
- `_fila() → list[dict]` (30–36).
- `_caso(id_caso: int) → dict` (39–47).
- `tela_fila(request: Request, abrir: int | None=None, u: dict=Depends(RH))` (51–53). Rota `rotas.get('/rh/fila')`.
- `detalhe_fila(request: Request, id_caso: int, u: dict=Depends(RH))` (57–58). Rota `rotas.get('/rh/fila/{id_caso}')`.
- `anexo(request: Request, id_caso: int, u: dict=Depends(RH))` (62–69). Rota `rotas.get('/rh/casos/{id_caso}/anexo')`.
- `_adicionar_a_lista(k: dict, quem: str) → list[str]` (72–94). 'Validar e adicionar à lista': grava o profissional e/ou a clínica das divergências na lista de referência.
- `decidir(request: Request, id_caso: int, decisao: str=Form(...), motivo: str=Form(''), u: dict=Depends(RH))` (98–128). Rota `rotas.post('/rh/fila/{id_caso}/decidir')`.
- `_caixa(filtro: str) → list[dict]` (136–142).
- `_conversa_rh(idch: int) → dict` (145–152).
- `tela_caixa(request: Request, filtro: str='abertas', abrir: int | None=None, u: dict=Depends(RH))` (156–157). Rota `rotas.get('/rh/mensagens')`.
- `lista_caixa(request: Request, filtro: str='abertas', u: dict=Depends(RH))` (161–162). Rota `rotas.get('/rh/mensagens/lista')`.
- `nova_form_rh(request: Request, u: dict=Depends(RH))` (166–167). Rota `rotas.get('/rh/mensagens/nova-form')`.
- `ver_conversa_rh(request: Request, idch: int, u: dict=Depends(RH))` (171–173). Rota `rotas.get('/rh/mensagens/{idch}')`.
- `avisar_nova_mensagem_rh(ch: dict) → None` (176–188). Evento mensagem_rh.nova (emitido pelo próprio A0) → a3.avisar_evento para o funcionário.
- `responder_rh(request: Request, idch: int, texto: str=Form(...), fechar: bool=Form(False), u: dict=Depends(RH))` (192–207). Rota `rotas.post('/rh/mensagens/{idch}/responder')`.
- `fechar_rh(request: Request, idch: int, u: dict=Depends(RH))` (211–213). Rota `rotas.post('/rh/mensagens/{idch}/fechar')`.
- `nova_rh(request: Request, login: str=Form(...), assunto: str=Form(...), texto: str=Form(...), u: dict=Depends(RH))` (217–229). Rota `rotas.post('/rh/mensagens/nova')`.

### `servicos/a0/web/visual.py`

Fonte: [servicos/a0/web/visual.py](../../servicos/a0/web/visual.py).

Templates Jinja2 do A0: filtros, menu por perfil e a função `pagina()` que monta o contexto comum. Quem chama: todas as rotas de páginas (web/*.py).

- **Importado por** [servicos/a0/autenticacao/rotas.py](../../servicos/a0/autenticacao/rotas.py), [servicos/a0/principal.py](../../servicos/a0/principal.py), [servicos/a0/web/admin.py](../../servicos/a0/web/admin.py), [servicos/a0/web/admin_agentes.py](../../servicos/a0/web/admin_agentes.py), [servicos/a0/web/dashboard.py](../../servicos/a0/web/dashboard.py), [servicos/a0/web/funcionario.py](../../servicos/a0/web/funcionario.py), [servicos/a0/web/inicio.py](../../servicos/a0/web/inicio.py), [servicos/a0/web/mensagens.py](../../servicos/a0/web/mensagens.py), [servicos/a0/web/rh.py](../../servicos/a0/web/rh.py), [servicos/a0/web/rh_chat.py](../../servicos/a0/web/rh_chat.py), [servicos/a0/web/rh_fila.py](../../servicos/a0/web/rh_fila.py).
- **Importa no projeto** [pacotes/sinergia_comum/json_html.py](../../pacotes/sinergia_comum/json_html.py), [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [servicos/a0/bd.py](../../servicos/a0/bd.py).
- **Outros imports** `__future__`, `datetime`, `fastapi`, `fastapi.templating`, `json`, `pathlib`, `urllib.parse`.
- **Referências de banco** `orquestracao.caso`, `orquestracao.conversa_humana`, `orquestracao.entrega`.
- **Leituras SQL explícitas** `orquestracao.caso`, `orquestracao.conversa_humana`, `orquestracao.entrega`.
- **Validação** Exercite a rota pelo perfil autorizado e confira sucesso, erro de entrada e autorização.
- `_dt(v) → datetime | None` (46–53).
- `data_br(v) → str` (56–63).
- `data_hora_br(v) → str` (66–68).
- `hora(v) → str` (71–73).
- `relativo(v) → str` (76–90).
- `mascara_cpf(cpf: str | None) → str` (93–94).
- `nome_tipo(v) → str` (101–102).
- `menu_ativo(menu: list, caminho: str) → str | None` (105–108). O item mais específico do menu que corresponde ao caminho (para não destacar 'Início' junto).
- `contadores(u: dict) → dict` (116–125). Números do menu (não lidas).
- `com_aviso(resposta, tipo: str, texto: str)` (128–132). Aviso (toast) que aparece na próxima página — usado depois de um redirecionamento.
- `pagina(request: Request, nome: str, contexto: dict | None=None, status_code: int=200)` (135–151).
- `parcial(request: Request, nome: str, contexto: dict | None=None, status_code: int=200, headers: dict | None=None)` (154–161).

**Bibliotecas e fontes vendorizadas** [servicos/a0/static/fontes/inter-400.woff2](../../servicos/a0/static/fontes/inter-400.woff2), [servicos/a0/static/fontes/inter-500.woff2](../../servicos/a0/static/fontes/inter-500.woff2), [servicos/a0/static/fontes/inter-600.woff2](../../servicos/a0/static/fontes/inter-600.woff2), [servicos/a0/static/fontes/inter-700.woff2](../../servicos/a0/static/fontes/inter-700.woff2), [servicos/a0/static/fontes/poppins-500.woff2](../../servicos/a0/static/fontes/poppins-500.woff2), [servicos/a0/static/fontes/poppins-600.woff2](../../servicos/a0/static/fontes/poppins-600.woff2), [servicos/a0/static/fontes/poppins-700.woff2](../../servicos/a0/static/fontes/poppins-700.woff2), [servicos/a0/static/fontes/poppins-800.woff2](../../servicos/a0/static/fontes/poppins-800.woff2), [servicos/a0/static/js/chart.umd.min.js](../../servicos/a0/static/js/chart.umd.min.js), [servicos/a0/static/js/htmx.min.js](../../servicos/a0/static/js/htmx.min.js). O CSS compilado `app.css` é gerado pelo Tailwind nos builds. Ao atualizar ativos, valide os dois frontends.

## Dados fictícios


### `servicos/dados_ficticios/__init__.py`

Fonte: [servicos/dados_ficticios/__init__.py](../../servicos/dados_ficticios/__init__.py).

Marcador do pacote, carregado na importação.


### `servicos/dados_ficticios/catalogo.py`

Fonte: [servicos/dados_ficticios/catalogo.py](../../servicos/dados_ficticios/catalogo.py).

Listas fixas da empresa fictícia Metalúrgica Horizonte S.A. Quem usa: dados_ficticios.gerador. Nenhum nome de marca ou pessoa real.

- **Importado por** [servicos/dados_ficticios/gerador.py](../../servicos/dados_ficticios/gerador.py).

### `servicos/dados_ficticios/configuracao_inicial.py`

Fonte: [servicos/dados_ficticios/configuracao_inicial.py](../../servicos/dados_ficticios/configuracao_inicial.py).

Configuração inicial do sistema (seção 7.2). Gravada a cada execução do db-init com ON CONFLICT DO NOTHING: nunca sobrescreve o que já foi mudado no painel. Tabelas: configuracao.assunto, agente, codigo_registro, integracao, modelo_mensagem, job; cadastro.parametro_sistema.

- **Importado por** [servicos/dados_ficticios/semear.py](../../servicos/dados_ficticios/semear.py).
- **Importa no projeto** [pacotes/sinergia_comum/cifra.py](../../pacotes/sinergia_comum/cifra.py), [pacotes/sinergia_comum/config.py](../../pacotes/sinergia_comum/config.py).
- **Outros imports** `__future__`, `hashlib`, `json`, `sqlalchemy`.
- **Referências de banco** `cadastro.parametro_sistema`, `configuracao.agente`, `configuracao.assunto`, `configuracao.codigo_registro`, `configuracao.integracao`, `configuracao.job`, `configuracao.modelo_mensagem`.
- **Escritas SQL explícitas** `cadastro.parametro_sistema`, `configuracao.agente`, `configuracao.assunto`, `configuracao.codigo_registro`, `configuracao.integracao`, `configuracao.job`, `configuracao.modelo_mensagem`.
- **Validação** Use banco descartável e confira esquema, papéis e carga com `make teste-banco` e `make teste-dados`.
- `parametros(dev: bool) → list[tuple]` (116–130).
- `aplicar(con: Connection) → dict[str, int]` (133–183).

### `servicos/dados_ficticios/gerador.py`

Fonte: [servicos/dados_ficticios/gerador.py](../../servicos/dados_ficticios/gerador.py).

Gerador do banco fictício (seção 7). Monta tudo em memória (dicionário tabela → lista de linhas, com ids explícitos) e devolve para `semear.py` gravar com COPY. Semente fixa (SEED) e datas relativas ao "hoje" do sistema (SINERGIA_DATA_REFERENCIA ou a data real), então a mesma data gera o mesmo banco. Ids fixos usados pelos padrões plantados (seção 7.3) e pelo histórico do A0 estão em PADROES e CASOS_A0 e documentados em docs/BANCO.md.

- **Importado por** [servicos/dados_ficticios/historico_a0.py](../../servicos/dados_ficticios/historico_a0.py), [servicos/dados_ficticios/semear.py](../../servicos/dados_ficticios/semear.py), [testes/dados/test_dados.py](../../testes/dados/test_dados.py).
- **Importa no projeto** [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [servicos/dados_ficticios/catalogo.py](../../servicos/dados_ficticios/catalogo.py), [servicos/dados_ficticios/historico_a0.py](../../servicos/dados_ficticios/historico_a0.py), [servicos/dados_ficticios/util.py](../../servicos/dados_ficticios/util.py).
- **Outros imports** `__future__`, `collections`, `datetime`, `faker`, `numpy`, `random`.
- **Referências de banco** `afastamento.atestado`, `afastamento.atestado_divergencia`, `afastamento.baixa_fisica`, `apoio.alerta`, `apoio.alerta_historico`, `apoio.aviso`, `apoio.entrega_epi`, `apoio.solicitacao_epi`, `bem_estar.lembrete`, `bem_estar.preferencia_pausa`, `bem_estar.recomendacao_beneficio`, `bem_estar.tipo_pausa`, `cadastro.area`, `cadastro.beneficio`, `cadastro.cargo`, `cadastro.cargo_epi`, `cadastro.cargo_treinamento`, `cadastro.clinica`, `cadastro.colaborador`, `cadastro.colaborador_beneficio`, `cadastro.colaborador_treinamento`, `cadastro.empresa`, `cadastro.epi`, `cadastro.exame_colaborador`, `cadastro.feriado`, `cadastro.ferias`, `cadastro.municipio`, `cadastro.periodo_aquisitivo`, `cadastro.profissional_saude`, `cadastro.setor`, `cadastro.treinamento`, `cadastro.usuario`, `cadastro.usuario_setor`, `cadastro.vacinacao_colaborador`.
- **Validação** Exercite os casos em [testes/dados/test_dados.py](../../testes/dados/test_dados.py).
- `dt(d: date, h: int=9, m: int=0) → datetime` (76–77).
- Classe `Gerador` (80–827).  Métodos: `__init__` (81–93), `novo_id` (96–98), `add` (100–102), `livre` (104–105), `ativo_em` (107–108), `estrutura` (111–171), `pessoas` (174–270), `usuarios` (273–301), `ferias` (304–399), `profissionais` (402–416), `_profissional` (418–426), `_clinica` (428–432), `_dias` (434–442), `novo_atestado` (444–469), `atestados_naturais` (471–483), `_um_atestado_natural` (485–506), `atestados_plantados` (508–533), `ponto` (536–565), `sst` (568–621), `epis` (623–660), `beneficios_bem_estar` (663–709), `alerta` (712–727), `alertas` (729–802), `historico_a0` (805–808), `gerar` (811–827).

### `servicos/dados_ficticios/historico_a0.py`

Fonte: [servicos/dados_ficticios/historico_a0.py](../../servicos/dados_ficticios/historico_a0.py).

Histórico do A0 para as telas não começarem vazias (seção 7.1, última linha). Gera ~30 casos em estados variados (5 em EM_VALIDACAO_RH, 3 ESCALADO), as transições, o tráfego com os agentes (tarefa_agente), conversas do chat, anexos fictícios (SVG), a caixa de mensagens do RH, ~200 entregas e alguns registros de acesso. Grava em memória no Gerador.

- **Importado por** [servicos/dados_ficticios/gerador.py](../../servicos/dados_ficticios/gerador.py).
- **Importa no projeto** [servicos/dados_ficticios/gerador.py](../../servicos/dados_ficticios/gerador.py), [servicos/dados_ficticios/util.py](../../servicos/dados_ficticios/util.py).
- **Outros imports** `__future__`, `datetime`, `hashlib`, `os`, `typing`, `uuid`.
- **Referências de banco** `afastamento.atestado`, `afastamento.atestado_arquivo`, `afastamento.atestado_divergencia`, `orquestracao.arquivo`, `orquestracao.caso`, `orquestracao.caso_transicao`, `orquestracao.conversa`, `orquestracao.conversa_humana`, `orquestracao.decisao`, `orquestracao.entrega`, `orquestracao.log_acesso`, `orquestracao.mensagem`, `orquestracao.mensagem_humana`, `orquestracao.tarefa_agente`.
- **Validação** Use banco descartável e confira esquema, papéis e carga com `make teste-banco` e `make teste-dados`.
- `svg_atestado(nome: str, inicio: str, dias: int, profissional: str, clinica: str, numero: int) → bytes` (32–44). Imagem fictícia de atestado (sem doença, sem CID) para o anexo dos casos do histórico.
- Classe `HistoricoA0` (47–433).  Métodos: `__init__` (48–51), `uid` (53–54), `tarefa` (57–78), `saida` (80–83), `entregar` (85–102), `gerar` (105–112), `caso` (114–223), `percorrer` (225–323), `conversa` (325–350), `caixa_rh` (353–396), `entregas_avulsas` (398–422), `acessos` (424–433).

### `servicos/dados_ficticios/semear.py`

Fonte: [servicos/dados_ficticios/semear.py](../../servicos/dados_ficticios/semear.py).

Grava os dados fictícios no banco (chamado pelo db-init e pela restauração da demonstração). - Idempotente: se já há dados (cadastro.empresa não vazia), só aplica a configuração inicial que estiver faltando e mostra as contagens. - Conecta com o papel `carga_dados` (ou `manutencao`, na restauração). - Usa COPY para as tabelas grandes e acerta as sequências das colunas identity no fim.

- **Importado por** [servicos/db_init/__main__.py](../../servicos/db_init/__main__.py), [servicos/db_init/restaurar.py](../../servicos/db_init/restaurar.py), [testes/dados/test_dados.py](../../testes/dados/test_dados.py).
- **Importa no projeto** [pacotes/sinergia_comum/bd.py](../../pacotes/sinergia_comum/bd.py), [pacotes/sinergia_comum/config.py](../../pacotes/sinergia_comum/config.py), [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [servicos/dados_ficticios/configuracao_inicial.py](../../servicos/dados_ficticios/configuracao_inicial.py), [servicos/dados_ficticios/gerador.py](../../servicos/dados_ficticios/gerador.py), [servicos/dados_ficticios/util.py](../../servicos/dados_ficticios/util.py).
- **Outros imports** `__future__`, `argon2`, `collections`, `datetime`, `logging`, `psycopg.types.json`, `sqlalchemy`.
- **Referências de banco** `afastamento.atestado`, `afastamento.atestado_arquivo`, `afastamento.atestado_campo`, `afastamento.atestado_divergencia`, `afastamento.baixa_fisica`, `apoio.alerta`, `apoio.alerta_historico`, `apoio.aviso`, `apoio.entrega_epi`, `apoio.indicador_setor`, `apoio.solicitacao_epi`, `bem_estar.lembrete`, `bem_estar.preferencia_pausa`, `bem_estar.recomendacao_beneficio`, `bem_estar.tipo_pausa`, `cadastro.area`, `cadastro.beneficio`, `cadastro.cargo`, `cadastro.cargo_epi`, `cadastro.cargo_treinamento`, `cadastro.clinica`, `cadastro.colaborador`, `cadastro.colaborador_beneficio`, `cadastro.colaborador_treinamento`, `cadastro.empresa`, `cadastro.epi`, `cadastro.exame_colaborador`, `cadastro.feriado`, `cadastro.ferias`, `cadastro.municipio`, `cadastro.parametro_sistema`, `cadastro.periodo_aquisitivo`, `cadastro.profissional_saude`, `cadastro.registro_ponto`, `cadastro.setor`, `cadastro.treinamento`, `cadastro.usuario`, `cadastro.usuario_setor`, `cadastro.vacinacao_colaborador`, `configuracao.agente`, `configuracao.assunto`, `configuracao.codigo_registro`, `configuracao.integracao`, `configuracao.job`, `configuracao.modelo_mensagem`, `orquestracao.arquivo`, `orquestracao.caso`, `orquestracao.caso_transicao`, `orquestracao.conversa`, `orquestracao.conversa_humana`, `orquestracao.decisao`, `orquestracao.entrega`, `orquestracao.log_acesso`, `orquestracao.mensagem`, `orquestracao.mensagem_humana`, `orquestracao.tarefa_agente`.
- **Leituras SQL explícitas** `cadastro.empresa`.
- **Persistência indireta** As tabelas da carga são escolhidas dinamicamente. Mudanças no gerador podem alterar IDs e padrões usados nos testes.
- **Validação** Exercite os casos em [testes/dados/test_dados.py](../../testes/dados/test_dados.py).
- `_cursor(con: Connection)` (45–46).
- `_tipos(con: Connection, tabela: str) → dict[str, str]` (49–53).
- `copiar(con: Connection, tabela: str, colunas: list[str], linhas) → int` (56–62).
- `gravar_tabela(con: Connection, tabela: str, linhas: list[dict]) → int` (65–75).
- `acertar_sequencias(con: Connection) → None` (78–85).
- `indicadores(g: Gerador) → list[dict]` (88–119). apoio.indicador_setor: absenteísmo mensal por setor (mesma regra da visão vw_absenteismo_mensal).
- `contagens(con: Connection) → dict[str, int]` (122–125).
- `gerar_e_gravar(con: Connection) → dict` (128–140).
- `executar(papel: str='carga_dados') → dict` (143–161).
- `limpar(con: Connection) → None` (164–170). Apaga os dados fictícios (restauração). Mantém configuracao (assuntos, agentes, integrações...).

### `servicos/dados_ficticios/util.py`

Fonte: [servicos/dados_ficticios/util.py](../../servicos/dados_ficticios/util.py).

Funções de apoio do gerador: calendário (feriados, dias úteis), CPF fictício, textos.

- **Importado por** [servicos/dados_ficticios/gerador.py](../../servicos/dados_ficticios/gerador.py), [servicos/dados_ficticios/historico_a0.py](../../servicos/dados_ficticios/historico_a0.py), [servicos/dados_ficticios/semear.py](../../servicos/dados_ficticios/semear.py), [testes/dados/test_dados.py](../../testes/dados/test_dados.py).
- **Outros imports** `__future__`, `datetime`, `random`, `unicodedata`.
- **Validação** Exercite os casos em [testes/dados/test_dados.py](../../testes/dados/test_dados.py).
- `pascoa(ano: int) → date` (10–22). Domingo de Páscoa (algoritmo de Meeus/Jones/Butcher).
- `feriados(ano: int) → list[tuple[date, str, str]]` (25–41).
- Classe `Calendario` (44–67).  Métodos: `__init__` (45–47), `util` (49–50), `somar_uteis` (52–57), `proximo_util` (59–62), `anterior_util` (64–67).
- `cpf_ficticio(rng: random.Random) → str` (70–79). CPF com dígitos verificadores válidos (formato), gerado ao acaso — fictício.
- `cpf_valido(cpf: str) → bool` (82–90).
- `sem_acento(texto: str) → str` (93–94).
- `slug(texto: str) → str` (97–98).
- `somar_anos(d: date, anos: int) → date` (101–105).
- `somar_meses(d: date, meses: int) → date` (108–113).
- `br(d: date) → str` (116–117).

## Testes


### `testes/__init__.py`

Fonte: [testes/__init__.py](../../testes/__init__.py).

Marcador do pacote, carregado na importação.


### `testes/agentes/__init__.py`

Fonte: [testes/agentes/__init__.py](../../testes/agentes/__init__.py).

Marcador do pacote, carregado na importação.

- **Validação** `make teste-agentes`. Na edição, preserve fixtures e isole alterações de dados.

### `testes/agentes/conftest.py`

Fonte: [testes/agentes/conftest.py](../../testes/agentes/conftest.py).

Fixtures do agente simulado: sobe o app em memória (TestClient), sem cadastro automático no A0.

- **Importado por** [testes/agentes/test_agente_sim.py](../../testes/agentes/test_agente_sim.py).
- **Importa no projeto** [agentes_sim/agente_sim/servidor.py](../../agentes_sim/agente_sim/servidor.py).
- **Outros imports** `fastapi.testclient`, `importlib`, `json`, `pathlib`, `pytest`.
- **Validação** `make teste-agentes`. Na edição, preserve fixtures e isole alterações de dados.
- `exemplo(acao: str) → dict` (13–14).
- `agente(tmp_path, monkeypatch)` (18–36). Fábrica: agente("A1") devolve (cliente, módulo servidor).

### `testes/agentes/test_agente_sim.py`

Fonte: [testes/agentes/test_agente_sim.py](../../testes/agentes/test_agente_sim.py).

Agente simulado (seção 9): cadastro, sinal, /tarefas síncrono e assíncrono, envio do resultado, modelos.

- **Importa no projeto** [agentes_sim/agente_sim/modelos.py](../../agentes_sim/agente_sim/modelos.py), [pacotes/sinergia_contratos/__init__.py](../../pacotes/sinergia_contratos/__init__.py), [testes/agentes/conftest.py](../../testes/agentes/conftest.py).
- **Outros imports** `asyncio`, `httpx`, `json`, `pytest`, `uuid`.
- **Validação** `make teste-agentes`. Na edição, preserve fixtures e isole alterações de dados.
- `test_saude_e_cartao(agente)` (14–20).
- `test_sem_token_recusa(agente)` (23–25).
- `test_token_certo_aceita_e_teste_sem_token_so_antes_da_aprovacao(agente)` (28–36).
- `test_envelope_invalido_explica_o_erro(agente)` (39–46).
- `test_tarefa_de_outro_agente(agente)` (49–52).
- `test_automatico_responde_200_e_e_idempotente(agente)` (55–67).
- `test_variante_padrao_configuravel(agente)` (70–76).
- `test_decisao_do_rh_segue_a_tarefa(agente)` (79–84).
- `test_relato_de_epi_abre_solicitacao(agente)` (87–93).
- `test_manual_responde_202_e_envia_ao_a0(agente)` (96–117).
- `test_manual_com_json_editado_invalido(agente)` (120–127).
- `test_console_abre(agente)` (130–138).
- `test_cadastro_e_sinal(agente)` (141–168).
- `test_todos_os_modelos_geram_resultado_valido(agente_nome)` (172–181). Cada variante de cada ação, preenchida com a TAREFA de exemplo, valida no schema sinergia/1.
- `test_variantes_minimas_da_especificacao()` (184–195).

### `testes/banco/__init__.py`

Fonte: [testes/banco/__init__.py](../../testes/banco/__init__.py).

Marcador do pacote, carregado na importação.

- **Validação** `make teste-banco`. Na edição, preserve fixtures e isole alterações de dados.

### `testes/banco/conftest.py`

Fonte: [testes/banco/conftest.py](../../testes/banco/conftest.py).

Fixtures dos testes de banco. Precisam do núcleo no ar (make up).

- **Importado por** [testes/banco/test_estrutura.py](../../testes/banco/test_estrutura.py), [testes/banco/test_permissoes.py](../../testes/banco/test_permissoes.py), [testes/dados/test_dados.py](../../testes/dados/test_dados.py).
- **Importa no projeto** [pacotes/sinergia_comum/bd.py](../../pacotes/sinergia_comum/bd.py).
- **Outros imports** `psycopg`, `pytest`, `sqlalchemy`, `sqlalchemy.exc`.
- **Validação** `make teste-banco`. Na edição, preserve fixtures e isole alterações de dados.
- `engine(papel: str | None=None)` (12–15).
- `_banco_no_ar()` (19–24).
- `pode(papel: str, sql: str, params: dict | None=None) → bool` (27–40). Executa o SQL com o papel dentro de uma transação desfeita. True = permitido; False = recusado por falta de privilégio (outros erros sobem).

### `testes/banco/test_estrutura.py`

Fonte: [testes/banco/test_estrutura.py](../../testes/banco/test_estrutura.py).

Triggers de só inserção, grupo mínimo das visões, controle de migrações.

- **Importa no projeto** [servicos/db_init/migrar.py](../../servicos/db_init/migrar.py), [testes/banco/conftest.py](../../testes/banco/conftest.py).
- **Outros imports** `psycopg`, `pytest`, `sqlalchemy`, `sqlalchemy.exc`.
- **Referências de banco** `apoio.alerta_historico`, `cadastro.area`, `cadastro.cargo`, `cadastro.colaborador`, `cadastro.empresa`, `cadastro.municipio`, `cadastro.parametro_sistema`, `cadastro.setor`, `configuracao.historico`, `orquestracao.caso_transicao`, `orquestracao.log_acesso`, `public.migracao_aplicada`, `relatorio.vw_situacao_colaborador`.
- **Leituras SQL explícitas** `public.migracao_aplicada`, `relatorio.vw_situacao_colaborador`.
- **Escritas SQL explícitas** `cadastro.area`, `cadastro.cargo`, `cadastro.colaborador`, `cadastro.empresa`, `cadastro.municipio`, `cadastro.parametro_sistema`, `cadastro.setor`, `configuracao.historico`, `orquestracao.log_acesso`, `public.migracao_aplicada`.
- **Validação** `make teste-banco`. Na edição, preserve fixtures e isole alterações de dados.
- `test_trigger_so_insercao_recusa_update_e_delete_ate_do_superusuario(tabela, coluna)` (17–35).
- `test_caso_transicao_so_insercao()` (38–47).
- `test_grupo_minimo_mascara_setor_pequeno()` (50–82). Cria um setor com 3 pessoas (dentro de uma transação desfeita) e confere "menos de 5".
- `test_nenhuma_visao_expoe_cpf_ou_senha()` (85–91).
- `test_migracao_alterada_e_erro()` (94–102).
- `test_todas_as_migracoes_aplicadas()` (105–109).
- `test_toda_tabela_tem_comentario()` (112–118).

### `testes/banco/test_permissoes.py`

Fonte: [testes/banco/test_permissoes.py](../../testes/banco/test_permissoes.py).

Matriz de acesso dos papéis (seção 6.3): o que cada um pode e o que NÃO pode. Usa UPDATE/INSERT com "WHERE false": o PostgreSQL confere o privilégio mesmo sem tocar linha, então o teste não depende dos dados.

- **Importa no projeto** [testes/banco/conftest.py](../../testes/banco/conftest.py).
- **Outros imports** `pytest`, `sqlalchemy`.
- **Referências de banco** `afastamento.atestado`, `apoio.alerta`, `apoio.alerta_historico`, `apoio.solicitacao_epi`, `bem_estar.lembrete`, `cadastro.colaborador`, `cadastro.parametro_sistema`, `cadastro.profissional_saude`, `cadastro.setor`, `cadastro.usuario`, `configuracao.assunto`, `configuracao.historico`, `orquestracao.caso`, `orquestracao.caso_transicao`, `orquestracao.log_acesso`, `public.migracao_aplicada`, `relatorio.vw_absenteismo_mensal`, `relatorio.vw_alertas_abertos`, `relatorio.vw_casos_estado`, `relatorio.vw_fila_validacao_rh`.
- **Leituras SQL explícitas** `afastamento.atestado`, `apoio.alerta`, `apoio.solicitacao_epi`, `bem_estar.lembrete`, `cadastro.colaborador`, `cadastro.profissional_saude`, `configuracao.historico`, `orquestracao.caso`, `orquestracao.caso_transicao`, `orquestracao.log_acesso`, `public.migracao_aplicada`, `relatorio.vw_absenteismo_mensal`, `relatorio.vw_alertas_abertos`, `relatorio.vw_casos_estado`, `relatorio.vw_fila_validacao_rh`.
- **Escritas SQL explícitas** `afastamento.atestado`, `apoio.alerta`, `apoio.alerta_historico`, `apoio.solicitacao_epi`, `bem_estar.lembrete`, `cadastro.colaborador`, `cadastro.parametro_sistema`, `cadastro.profissional_saude`, `cadastro.setor`, `cadastro.usuario`, `configuracao.assunto`, `configuracao.historico`, `orquestracao.caso`, `orquestracao.caso_transicao`, `orquestracao.log_acesso`.
- **Validação** `make teste-banco`. Na edição, preserve fixtures e isole alterações de dados.
- `test_matriz_de_acesso(papel, sql, esperado)` (79–80).
- `test_manutencao_pode_truncar()` (83–90).
- `test_rh_consulta_tem_tempo_limite()` (93–99).
- `test_papeis_nao_sao_superusuarios()` (102–113).

### `testes/conftest.py`

Fonte: [testes/conftest.py](../../testes/conftest.py).

Configuração comum dos testes: os serviços são alcançados por localhost.

- **Outros imports** `os`.

### `testes/dados/__init__.py`

Fonte: [testes/dados/__init__.py](../../testes/dados/__init__.py).

Marcador do pacote, carregado na importação.

- **Validação** `make teste-dados`. Na edição, preserve fixtures e isole alterações de dados.

### `testes/dados/test_dados.py`

Fonte: [testes/dados/test_dados.py](../../testes/dados/test_dados.py).

Testes dos dados fictícios (seção 7.4): contagens, coerência e padrões plantados.

- **Importa no projeto** [servicos/dados_ficticios/gerador.py](../../servicos/dados_ficticios/gerador.py), [servicos/dados_ficticios/semear.py](../../servicos/dados_ficticios/semear.py), [servicos/dados_ficticios/util.py](../../servicos/dados_ficticios/util.py), [testes/banco/conftest.py](../../testes/banco/conftest.py).
- **Outros imports** `argon2`, `psycopg`, `pytest`, `sqlalchemy`, `sqlalchemy.exc`.
- **Referências de banco** `afastamento.atestado`, `afastamento.baixa_fisica`, `apoio.alerta`, `apoio.alerta_historico`, `apoio.entrega_epi`, `apoio.solicitacao_epi`, `cadastro.area`, `cadastro.beneficio`, `cadastro.cargo`, `cadastro.cargo_epi`, `cadastro.clinica`, `cadastro.colaborador`, `cadastro.empresa`, `cadastro.epi`, `cadastro.exame_colaborador`, `cadastro.ferias`, `cadastro.parametro_sistema`, `cadastro.periodo_aquisitivo`, `cadastro.profissional_saude`, `cadastro.registro_ponto`, `cadastro.setor`, `cadastro.usuario`, `cadastro.usuario_setor`, `configuracao.agente`, `configuracao.assunto`, `configuracao.codigo_registro`, `configuracao.job`, `configuracao.modelo_mensagem`, `orquestracao.caso`, `orquestracao.caso_transicao`, `orquestracao.conversa_humana`, `orquestracao.entrega`, `relatorio.vw_absenteismo_mensal`, `relatorio.vw_ferias_proximas`.
- **Leituras SQL explícitas** `afastamento.atestado`, `afastamento.baixa_fisica`, `apoio.alerta`, `apoio.alerta_historico`, `apoio.entrega_epi`, `apoio.solicitacao_epi`, `cadastro.area`, `cadastro.beneficio`, `cadastro.cargo`, `cadastro.cargo_epi`, `cadastro.clinica`, `cadastro.colaborador`, `cadastro.empresa`, `cadastro.epi`, `cadastro.exame_colaborador`, `cadastro.ferias`, `cadastro.parametro_sistema`, `cadastro.periodo_aquisitivo`, `cadastro.profissional_saude`, `cadastro.registro_ponto`, `cadastro.setor`, `cadastro.usuario`, `cadastro.usuario_setor`, `configuracao.agente`, `configuracao.assunto`, `configuracao.codigo_registro`, `configuracao.job`, `configuracao.modelo_mensagem`, `orquestracao.caso`, `orquestracao.caso_transicao`, `orquestracao.conversa_humana`, `orquestracao.entrega`, `relatorio.vw_absenteismo_mensal`, `relatorio.vw_ferias_proximas`.
- **Escritas SQL explícitas** `apoio.alerta_historico`.
- **Validação** `make teste-dados`. Na edição, preserve fixtures e isole alterações de dados.
- `um(sql: str, **p)` (14–16).
- `todos(sql: str, **p)` (19–21).
- `test_contagens(sql, esperado)` (46–47).
- `test_volumes_aproximados()` (50–55).
- `test_absenteismo_medio_perto_de_3_e_meio()` (58–63).
- `test_cpf_unico_e_valido()` (67–70).
- `test_toda_matricula_tem_usuario()` (73–77).
- `test_usuarios_especiais()` (80–86).
- `test_senha_padrao_funciona()` (89–93).
- `test_datas_coerentes(sql)` (112–113).
- `test_caso_bate_com_o_ultimo_estado_da_linha_do_tempo()` (116–119).
- `test_fila_do_rh_tem_divergencias_diferentes()` (122–127).
- `test_nenhum_cid_no_banco()` (130–132).
- `test_a3_1_ponto_durante_afastamento()` (136–140).
- `test_a3_2_quatro_atestados_mesmo_setor_em_7_dias()` (143–146).
- `test_a3_3_concessivo_vencendo_sem_ferias()` (149–153).
- `test_a3_3_setor_com_mais_de_30_por_cento_de_ferias_no_mes_seguinte()` (156–160).
- `test_a3_4_epi()` (163–169).
- `test_a3_5_original_vencido_sem_baixa()` (172–177).
- `test_a3_6_afastamentos_longos()` (180–185).
- `test_a3_7_alertas_sem_resposta()` (188–190).
- `test_alertas_abertos_de_todas_as_regras()` (193–195).
- `test_alerta_historico_so_insercao()` (198–206).
- `test_funcionario_do_roteiro_esta_limpo()` (209–214).
- `test_configuracao_inicial()` (217–221).
- `test_rodar_duas_vezes_nao_duplica()` (225–231).

### `testes/e2e/__init__.py`

Fonte: [testes/e2e/__init__.py](../../testes/e2e/__init__.py).

Marcador do pacote, carregado na importação.

- **Validação** `make teste-e2e`. Na edição, preserve fixtures e isole alterações de dados.

### `testes/e2e/conftest.py`

Fonte: [testes/e2e/conftest.py](../../testes/e2e/conftest.py).

Ponta a ponta: os roteiros da seção 14.3 pela interface HTTP do A0, com os agentes em modo automático (o roteiro 3 usa o modo manual). Reaproveita as fixtures de integração.

- **Importado por** [testes/e2e/test_roteiros.py](../../testes/e2e/test_roteiros.py).
- **Importa no projeto** [servicos/a0/bd.py](../../servicos/a0/bd.py), [testes/integracao/conftest.py](../../testes/integracao/conftest.py).
- **Outros imports** `httpx`, `pytest`, `struct`, `zlib`.
- **Referências de banco** `afastamento.atestado`, `cadastro.colaborador`, `cadastro.usuario`, `orquestracao.caso`, `orquestracao.conversa`, `orquestracao.conversa_humana`, `orquestracao.mensagem`.
- **Leituras SQL explícitas** `afastamento.atestado`, `cadastro.colaborador`, `cadastro.usuario`, `orquestracao.caso`, `orquestracao.conversa`, `orquestracao.conversa_humana`, `orquestracao.mensagem`.
- **Validação** `make teste-e2e`. Na edição, preserve fixtures e isole alterações de dados.
- `png_minimo() → bytes` (15–21). PNG 2×2 válido, gerado na hora (sem biblioteca de imagem).
- `emails(para: str | None=None, assunto: str | None=None) → list[dict]` (24–34).
- `texto_email(id_msg: str) → str` (37–38).
- `bd()` (41–44).
- `colaborador_livre(n: int=0, email: bool=True) → dict` (47–56). Colaborador ativo, sem caso aberto, fora dos ids reservados, para não misturar os roteiros.
- `entrar(login: str) → Sessao` (59–64).
- `mensagens_chat(id_usuario: int) → list[dict]` (67–69).
- `aprovados(agentes_aprovados)` (73–78).

### `testes/e2e/test_roteiros.py`

Fonte: [testes/e2e/test_roteiros.py](../../testes/e2e/test_roteiros.py).

Roteiros 1 a 9 (seção 14.3) pela interface HTTP do A0.

- **Importa no projeto** [servicos/a0/llm.py](../../servicos/a0/llm.py), [testes/e2e/conftest.py](../../testes/e2e/conftest.py).
- **Outros imports** `httpx`, `pytest`, `re`.
- **Referências de banco** `cadastro.colaborador`, `cadastro.profissional_saude`, `cadastro.usuario`, `orquestracao.caso`, `orquestracao.caso_transicao`, `orquestracao.conversa_humana`, `orquestracao.entrega`, `orquestracao.tarefa_agente`.
- **Leituras SQL explícitas** `cadastro.colaborador`, `cadastro.profissional_saude`, `cadastro.usuario`, `orquestracao.caso`, `orquestracao.caso_transicao`, `orquestracao.conversa_humana`, `orquestracao.entrega`, `orquestracao.tarefa_agente`.
- **Validação** `make teste-e2e`. Na edição, preserve fixtures e isole alterações de dados.
- `_form(s: Sessao, prof_nome='Dra. Helena Prado', numero='123456', dias='2')` (23–26).
- `_caso(id_colaborador)` (29–30).
- `_transicoes(id_caso)` (33–35).
- `_acoes(id_caso)` (38–39).
- `test_roteiro_1_formulario_sem_divergencia(aprovados)` (42–54).
- `test_roteiro_2_divergencia_e_decisao_do_rh(aprovados)` (57–78).
- `test_roteiro_3_chat_com_anexo_em_modo_manual(aprovados)` (81–107).
- `test_roteiro_4_pergunta_de_beneficio(aprovados)` (110–117).
- `test_roteiro_5_sem_palavra_chave_cai_no_menu_sem_llm(aprovados)` (120–132).
- `test_roteiro_6_mensagem_sensivel(aprovados)` (135–145).
- `test_roteiro_7_falar_com_o_rh_e_resposta(aprovados)` (148–163).
- `test_roteiro_8_fora_do_escopo(aprovados)` (166–173).
- `test_roteiro_9_troca_de_email_com_codigo(aprovados)` (176–190).
- `test_formulario_nunca_pede_doenca(aprovados)` (193–196).

### `testes/integracao/__init__.py`

Fonte: [testes/integracao/__init__.py](../../testes/integracao/__init__.py).

Marcador do pacote, carregado na importação.

- **Validação** `make teste-integracao`. Na edição, preserve fixtures e isole alterações de dados.

### `testes/integracao/conftest.py`

Fonte: [testes/integracao/conftest.py](../../testes/integracao/conftest.py).

Fixtures de integração: falam com o A0 (localhost:8000) e os agentes (8101–8103) que estão no ar. Rode `make up && make agentes` antes. Os agentes são aprovados aqui se ainda não estiverem.

- **Importado por** [testes/e2e/conftest.py](../../testes/e2e/conftest.py), [testes/integracao/test_agendador_chat_rh.py](../../testes/integracao/test_agendador_chat_rh.py), [testes/integracao/test_nucleo.py](../../testes/integracao/test_nucleo.py), [testes/integracao/test_paineis.py](../../testes/integracao/test_paineis.py).
- **Outros imports** `httpx`, `pytest`, `re`, `time`.
- **Validação** `make teste-integracao`. Na edição, preserve fixtures e isole alterações de dados.
- Classe `Sessao` (16–36).  Métodos: `__init__` (17–27), `get` (29–30), `post` (32–36).
- `config_agente(agente: str, **cfg)` (39–40).
- `esperar(cond, segundos=15, passo=0.3)` (43–50).
- `no_ar()` (54–60).
- `admin(no_ar)` (64–67).
- `agentes_aprovados(admin)` (71–81). Garante A1, A2 e A3 aprovados e em modo automático, sem atraso, com as variantes padrão.

### `testes/integracao/test_agendador_chat_rh.py`

Fonte: [testes/integracao/test_agendador_chat_rh.py](../../testes/integracao/test_agendador_chat_rh.py).

Fase 7: jobs aparecem no tráfego; chat de dados do RH com rastro; ações só depois do "Sim, executar".

- **Importa no projeto** [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/llm.py](../../servicos/a0/llm.py), [testes/integracao/conftest.py](../../testes/integracao/conftest.py).
- **Outros imports** `json`, `pytest`.
- **Referências de banco** `cadastro.usuario`, `orquestracao.caso`, `orquestracao.conversa`, `orquestracao.conversa_humana`, `orquestracao.entrega`, `orquestracao.mensagem`, `orquestracao.tarefa_agente`.
- **Leituras SQL explícitas** `cadastro.usuario`, `orquestracao.caso`, `orquestracao.conversa`, `orquestracao.conversa_humana`, `orquestracao.entrega`, `orquestracao.mensagem`, `orquestracao.tarefa_agente`.
- **Validação** `make teste-integracao`. Na edição, preserve fixtures e isole alterações de dados.
- `_bd()` (12–15).
- `_conv_rh()` (18–20).
- `_msgs()` (23–24).
- `rh(agentes_aprovados)` (28–32).
- `test_consulta_de_dados_com_rastro(rh)` (35–40).
- `test_consulta_de_alertas_e_norma(rh)` (43–50).
- `test_ajuda_sem_palavra_chave(rh)` (53–58).
- `test_acao_so_executa_depois_da_confirmacao(rh)` (61–72).
- `test_baixa_do_original_pelo_chat_e_cancelamento(rh)` (75–91).
- `test_jobs_que_chamam_agentes_aparecem_no_trafego(agentes_aprovados, admin, job, acao)` (96–101).
- `test_rotina_a3_entrega_avisos_e_trata_eventos(agentes_aprovados, admin)` (104–111).
- `test_job_confirmacoes_lembra_e_encerra(admin)` (114–122).

### `testes/integracao/test_nucleo.py`

Fonte: [testes/integracao/test_nucleo.py](../../testes/integracao/test_nucleo.py).

Fase 4: cadastro e aprovação dos agentes, despacho síncrono e assíncrono, idempotência, expiração, link de arquivo, permissões por perfil e bloqueio de login.

- **Importa no projeto** [servicos/a0/agentes/resultados.py](../../servicos/a0/agentes/resultados.py), [servicos/a0/bd.py](../../servicos/a0/bd.py), [servicos/a0/principal.py](../../servicos/a0/principal.py), [servicos/a0/seguranca.py](../../servicos/a0/seguranca.py), [testes/integracao/conftest.py](../../testes/integracao/conftest.py).
- **Outros imports** `fastapi.testclient`, `httpx`, `json`, `pytest`, `re`, `uuid`.
- **Referências de banco** `cadastro.usuario`, `configuracao.vw_agente`, `orquestracao.arquivo`, `orquestracao.log_acesso`, `orquestracao.tarefa_agente`.
- **Leituras SQL explícitas** `cadastro.usuario`, `configuracao.vw_agente`, `orquestracao.arquivo`, `orquestracao.log_acesso`, `orquestracao.tarefa_agente`.
- **Escritas SQL explícitas** `cadastro.usuario`, `orquestracao.arquivo`, `orquestracao.tarefa_agente`.
- **Validação** `make teste-integracao`. Na edição, preserve fixtures e isole alterações de dados.
- `_db()` (16–19).
- `test_agentes_aprovados_e_online(agentes_aprovados, admin)` (22–28).
- `test_testar_conexao(agentes_aprovados, admin)` (31–34).
- `_ultima_tarefa(acao)` (37–38).
- `test_tarefa_de_teste_sincrona(agentes_aprovados, admin)` (41–46).
- `test_tarefa_de_teste_assincrona_modo_manual(agentes_aprovados, admin)` (49–69).
- `test_resultado_assincrono_exige_token(no_ar)` (72–75).
- `test_registro_com_codigo_errado(no_ar)` (78–81).
- `test_expiracao_de_tarefa_assincrona(agentes_aprovados)` (84–94).
- `test_link_de_arquivo(tmp_path, monkeypatch)` (97–110).
- `test_permissoes_por_perfil(no_ar, login, url, esperado)` (118–122).
- `test_sem_sessao_vai_para_o_login(no_ar)` (125–129).
- `test_post_sem_csrf_recusado(admin)` (132–134).
- `test_login_bloqueia_depois_de_5_falhas(no_ar)` (137–151).
- `test_cabecalhos_de_seguranca(no_ar)` (154–157).
- `test_trafego_lista_atualiza(agentes_aprovados, admin)` (160–163).

### `testes/integracao/test_paineis.py`

Fonte: [testes/integracao/test_paineis.py](../../testes/integracao/test_paineis.py).

Fase 6: cada perfil vê só o que pode (403 no resto) e os roteiros 12 a 14.

- **Importa no projeto** [servicos/a0/bd.py](../../servicos/a0/bd.py), [testes/integracao/conftest.py](../../testes/integracao/conftest.py).
- **Outros imports** `json`, `pytest`, `re`, `uuid`.
- **Referências de banco** `cadastro.setor`, `cadastro.usuario`, `configuracao.assunto`, `configuracao.historico`, `configuracao.job`, `configuracao.modelo_mensagem`, `orquestracao.conversa_humana`.
- **Leituras SQL explícitas** `cadastro.setor`, `cadastro.usuario`, `configuracao.assunto`, `configuracao.historico`, `configuracao.job`, `configuracao.modelo_mensagem`, `orquestracao.conversa_humana`.
- **Escritas SQL explícitas** `cadastro.usuario`.
- **Validação** `make teste-integracao`. Na edição, preserve fixtures e isole alterações de dados.
- `sessao(login)` (32–38).
- `test_cada_perfil_ve_so_o_que_pode(no_ar, login)` (42–52).
- `test_nenhuma_tela_mostra_cid(no_ar)` (55–59).
- `test_gestor_so_ve_os_seus_setores(no_ar)` (62–69).
- `test_dashboard_tem_dados(no_ar)` (72–75).
- `test_roteiro_12_admin_assunto_ordem_codigo_job(no_ar)` (78–101).
- `test_roteiro_13_bloqueio_e_desbloqueio_pelo_admin(no_ar)` (104–115).
- `test_admin_nao_se_desativa(no_ar)` (118–124).
- `test_roteiro_14_gestor_manda_mensagem_ao_rh(no_ar)` (127–134).
- `test_parametro_e_modelo_editaveis(no_ar)` (137–147).

### `testes/tarefas_exemplo/__init__.py`

Fonte: [testes/tarefas_exemplo/__init__.py](../../testes/tarefas_exemplo/__init__.py).

Marcador do pacote, carregado na importação.


### `testes/unitarios/__init__.py`

Fonte: [testes/unitarios/__init__.py](../../testes/unitarios/__init__.py).

Marcador do pacote, carregado na importação.

- **Validação** `make teste-unit`. Na edição, preserve fixtures e isole alterações de dados.

### `testes/unitarios/test_contratos.py`

Fonte: [testes/unitarios/test_contratos.py](../../testes/unitarios/test_contratos.py).

Validação do envelope sinergia/1.

- **Importa no projeto** [pacotes/sinergia_comum/json_html.py](../../pacotes/sinergia_comum/json_html.py), [pacotes/sinergia_contratos/__init__.py](../../pacotes/sinergia_contratos/__init__.py).
- **Outros imports** `datetime`, `pydantic`, `pytest`, `uuid`.
- **Validação** `make teste-unit`. Na edição, preserve fixtures e isole alterações de dados.
- `test_nova_tarefa_preenche_destino_e_correlacao()` (14–17).
- `test_acao_desconhecida_e_destino_errado()` (20–24).
- `test_campo_extra_recusado()` (27–29).
- `test_resultado_erro_exige_erro_e_evento_conhecido()` (32–39).
- `test_resultado_de_outro_agente_recusado()` (42–44).
- `test_estado_invalido_recusado()` (47–50).
- `test_json_colorido_escapa_html()` (53–56).

### `testes/unitarios/test_entrega.py`

Fonte: [testes/unitarios/test_entrega.py](../../testes/unitarios/test_entrega.py).

Regras de entrega (seção 10.7): espera fora da jornada, afastado, férias.

- **Importa no projeto** [pacotes/sinergia_comum/tempo.py](../../pacotes/sinergia_comum/tempo.py), [servicos/a0/entrega/servico.py](../../servicos/a0/entrega/servico.py).
- **Outros imports** `datetime`, `pytest`.
- **Validação** `make teste-unit`. Na edição, preserve fixtures e isole alterações de dados.
- `sem_ausencia(monkeypatch)` (14–15).
- `dt(dia, h, m=0)` (18–19).
- `test_dentro_da_jornada_sai_na_hora(sem_ausencia)` (22–23).
- `test_fora_da_jornada_espera_o_proximo_turno(sem_ausencia)` (26–28).
- `test_fim_de_semana_espera_segunda(sem_ausencia)` (31–33).
- `test_turno_da_tarde(sem_ausencia)` (36–38).
- `test_afastado_espera_o_retorno(monkeypatch)` (41–47).
- `test_usuario_interno_nao_espera()` (50–51).

### `testes/unitarios/test_llm.py`

Fonte: [testes/unitarios/test_llm.py](../../testes/unitarios/test_llm.py).

Cliente do LLM (seção 10.11): modo falso, saída estruturada, falha → indisponível, Testar conexão. A Groq é simulada (sem rede): troca-se a classe ChatGroq e o transporte HTTP.

- **Importa no projeto** [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py), [servicos/a0/llm.py](../../servicos/a0/llm.py).
- **Outros imports** `httpx`, `langchain_groq`, `pytest`.
- **Validação** `make teste-unit`. Na edição, preserve fixtures e isole alterações de dados.
- `com_chave(monkeypatch)` (13–16).
- Classe `FalsoChatGroq` (19–40).  Métodos: `__init__` (24–25), `with_structured_output` (27–30), `invoke` (32–40).
- `groq_falsa(monkeypatch, com_chave)` (44–49).
- `test_sem_chave_e_modo_falso(monkeypatch)` (52–59).
- `test_classificacao_estruturada_usa_modelo_rapido_e_protege_cpf(groq_falsa)` (62–70).
- `test_decisao_nas_excecoes_usa_modelo_principal(groq_falsa)` (73–76).
- `test_falha_da_groq_vira_indisponivel(groq_falsa)` (79–83).
- `test_resposta_fora_do_formato_vira_indisponivel(groq_falsa)` (86–89).
- `test_divergencia_sem_llm_usa_regra_de_reserva(monkeypatch)` (92–97).
- `test_testar_conexao(com_chave, monkeypatch)` (100–111).

### `testes/unitarios/test_regras.py`

Fonte: [testes/unitarios/test_regras.py](../../testes/unitarios/test_regras.py).

Regras do A0 como dados: máquina de estados, tabela evento → ações, roteamento, proteção, cifra.

- **Importa no projeto** [pacotes/sinergia_comum/cifra.py](../../pacotes/sinergia_comum/cifra.py), [pacotes/sinergia_comum/protecao.py](../../pacotes/sinergia_comum/protecao.py), [pacotes/sinergia_contratos/__init__.py](../../pacotes/sinergia_contratos/__init__.py), [servicos/a0/casos/estados.py](../../servicos/a0/casos/estados.py), [servicos/a0/casos/eventos.py](../../servicos/a0/casos/eventos.py), [servicos/a0/casos/processador.py](../../servicos/a0/casos/processador.py), [servicos/a0/llm.py](../../servicos/a0/llm.py), [servicos/a0/roteamento/assuntos.py](../../servicos/a0/roteamento/assuntos.py), [servicos/a0/roteamento/classificar.py](../../servicos/a0/roteamento/classificar.py), [servicos/a0/seguranca.py](../../servicos/a0/seguranca.py).
- **Outros imports** `pytest`, `time`.
- **Validação** `make teste-unit`. Na edição, preserve fixtures e isole alterações de dados.
- `test_transicao_permitida(de, para, quem)` (20–21).
- `test_tabela_tem_exatamente_as_transicoes_da_especificacao()` (24–25).
- `test_transicao_proibida(de, para, quem)` (32–33).
- `_ctx(estado='VALIDADO', **dados)` (36–40).
- `_nomes(tipo, ctx, **dados)` (43–44).
- `test_evento_registrado_validado_chama_a3_duas_vezes()` (47–48).
- `test_evento_registrado_em_validacao_so_abre_acompanhamento()` (51–52).
- `test_evento_em_validacao_rh()` (55–58).
- `test_evento_decisao_rh(decisao, tipo, verifica)` (63–67).
- `test_demais_linhas_da_tabela(evento, esperado)` (75–76).
- `test_toda_reacao_interna_existe_e_todo_evento_do_catalogo_tem_linha()` (79–84).
- `cache(monkeypatch)` (105–114).
- `test_normalizar()` (117–118).
- `test_palavra_chave(cache, texto, assunto)` (125–127).
- `test_palavra_inteira_e_assunto_inativo(cache)` (130–132).
- `test_anexo_e_botao(cache)` (135–137).
- `test_llm_indisponivel_cai_no_menu_com_aviso(cache, monkeypatch)` (140–147).
- `test_llm_escolhe_assunto(cache, monkeypatch)` (150–157).
- `test_remove_cpf_e_senha(entrada, esperado)` (166–167).
- `test_cifra_ida_e_volta_e_mascara()` (170–173).
- `test_tokens_assinados()` (176–181).

**Exemplos de TAREFA** [testes/tarefas_exemplo/a1.aplicar_decisao_rh.json](../../testes/tarefas_exemplo/a1.aplicar_decisao_rh.json), [testes/tarefas_exemplo/a1.confirmar.json](../../testes/tarefas_exemplo/a1.confirmar.json), [testes/tarefas_exemplo/a1.conversar.json](../../testes/tarefas_exemplo/a1.conversar.json), [testes/tarefas_exemplo/a1.processar_documento.json](../../testes/tarefas_exemplo/a1.processar_documento.json), [testes/tarefas_exemplo/a1.registrar_baixa_fisica.json](../../testes/tarefas_exemplo/a1.registrar_baixa_fisica.json), [testes/tarefas_exemplo/a1.registrar_formulario.json](../../testes/tarefas_exemplo/a1.registrar_formulario.json), [testes/tarefas_exemplo/a2.gerar_lembretes.json](../../testes/tarefas_exemplo/a2.gerar_lembretes.json), [testes/tarefas_exemplo/a2.recomendar_beneficios.json](../../testes/tarefas_exemplo/a2.recomendar_beneficios.json), [testes/tarefas_exemplo/a2.responder.json](../../testes/tarefas_exemplo/a2.responder.json), [testes/tarefas_exemplo/a3.abrir_acompanhamento.json](../../testes/tarefas_exemplo/a3.abrir_acompanhamento.json), [testes/tarefas_exemplo/a3.avisar_evento.json](../../testes/tarefas_exemplo/a3.avisar_evento.json), [testes/tarefas_exemplo/a3.consultar_alertas.json](../../testes/tarefas_exemplo/a3.consultar_alertas.json), [testes/tarefas_exemplo/a3.consultar_dados.json](../../testes/tarefas_exemplo/a3.consultar_dados.json), [testes/tarefas_exemplo/a3.rotina_diaria.json](../../testes/tarefas_exemplo/a3.rotina_diaria.json), [testes/tarefas_exemplo/a3.verificar_caso.json](../../testes/tarefas_exemplo/a3.verificar_caso.json). Use como entradas de estudo e confira as mudanças com os testes de contrato e do simulador. Envio HTTP pode persistir tarefas.

## Documentação e configuração


### `.dockerignore`

Fonte: [.dockerignore](../../.dockerignore).

- Controla os arquivos enviados ao contexto Docker.
- Consumido pelo builder. Exclui ambientes locais, caches e arquivos de segredo listados.
- Revise o contexto após editar. Preservar as exclusões dos dois `.env`.

### `.env.example`

Fonte: [.env.example](../../.env.example).

- Modelo das variáveis do núcleo.
- Lido pelo operador ao preparar a configuração local.
- Compare nomes com `Config` e Compose. Use valores fictícios em exemplos.

### `.gitignore`

Fonte: [.gitignore](../../.gitignore).

- Controla arquivos locais ignorados pelo Git.
- Consumido pelo Git.
- Use `git check-ignore .env agentes_sim/.env`.

### `.python-version`

Fonte: [.python-version](../../.python-version).

- Seleciona a versão do Python no ambiente local.
- Consumido por ferramentas que leem o pin de Python.
- Confira a compatibilidade com o intervalo do projeto e as imagens.

### `CHANGELOG.md`

Fonte: [CHANGELOG.md](../../CHANGELOG.md).

Referência de estudo ou operação sobre **Changelog**. Ao editar, confirme comandos, caminhos e afirmações com o código e mantenha os links válidos.

### `CLAUDE.md`

Fonte: [CLAUDE.md](../../CLAUDE.md).

Referência de estudo ou operação sobre **SinergIA 2 — convenções para o Claude Code**. Ao editar, confirme comandos, caminhos e afirmações com o código e mantenha os links válidos.

### `Makefile`

Fonte: [Makefile](../../Makefile).

- Oferece atalhos para operação, testes, contratos e CSS.
- Chamado no terminal. Delega a Docker Compose, uv, pytest e ao CLI do Tailwind.
- Use `make -n teste-unit` para inspecionar a receita. `reset` remove volumes e `restaurar-demo` altera dados.

### `README.md`

Fonte: [README.md](../../README.md).

Referência de estudo ou operação sobre **SinergIA 2**. Ao editar, confirme comandos, caminhos e afirmações com o código e mantenha os links válidos.

### `agentes_sim/.env.example`

Fonte: [agentes_sim/.env.example](../../agentes_sim/.env.example).

- Modelo das variáveis dos simuladores.
- Lido pelo operador ao preparar o ambiente do Compose dos agentes.
- Compare nomes com o servidor e o Compose. Preserve tokens e códigos fora do Git.

### `docs/A0.md`

Fonte: [docs/A0.md](../../docs/A0.md).

Referência de estudo ou operação sobre **A0 — Orquestrador**. Ao editar, confirme comandos, caminhos e afirmações com o código e mantenha os links válidos.

### `docs/AGENTES_SIMULADOS.md`

Fonte: [docs/AGENTES_SIMULADOS.md](../../docs/AGENTES_SIMULADOS.md).

Referência de estudo ou operação sobre **Agentes simulados**. Ao editar, confirme comandos, caminhos e afirmações com o código e mantenha os links válidos.

### `docs/ARQUITETURA.md`

Fonte: [docs/ARQUITETURA.md](../../docs/ARQUITETURA.md).

Referência de estudo ou operação sobre **Arquitetura**. Ao editar, confirme comandos, caminhos e afirmações com o código e mantenha os links válidos.

### `docs/BANCO.md`

Fonte: [docs/BANCO.md](../../docs/BANCO.md).

Referência de estudo ou operação sobre **Banco de dados**. Ao editar, confirme comandos, caminhos e afirmações com o código e mantenha os links válidos.

### `docs/COMO_RODAR.md`

Fonte: [docs/COMO_RODAR.md](../../docs/COMO_RODAR.md).

Referência de estudo ou operação sobre **Como rodar o SinergIA 2**. Ao editar, confirme comandos, caminhos e afirmações com o código e mantenha os links válidos.

### `docs/DECISOES.md`

Fonte: [docs/DECISOES.md](../../docs/DECISOES.md).

Referência de estudo ou operação sobre **Decisões tomadas durante a construção**. Ao editar, confirme comandos, caminhos e afirmações com o código e mantenha os links válidos.

### `docs/FRONTEND.md`

Fonte: [docs/FRONTEND.md](../../docs/FRONTEND.md).

Referência de estudo ou operação sobre **Frontend**. Ao editar, confirme comandos, caminhos e afirmações com o código e mantenha os links válidos.

### `docs/PROTOCOLO.md`

Fonte: [docs/PROTOCOLO.md](../../docs/PROTOCOLO.md).

Referência de estudo ou operação sobre **Protocolo `sinergia/1`**. Ao editar, confirme comandos, caminhos e afirmações com o código e mantenha os links válidos.

### `docs/ROTEIRO_DE_TESTE.md`

Fonte: [docs/ROTEIRO_DE_TESTE.md](../../docs/ROTEIRO_DE_TESTE.md).

Referência de estudo ou operação sobre **Roteiro de teste manual**. Ao editar, confirme comandos, caminhos e afirmações com o código e mantenha os links válidos.

### `pyproject.toml`

Fonte: [pyproject.toml](../../pyproject.toml).

- Declara Python, dependências, extras, empacotamento, lint e marcadores de teste.
- Lido por uv, Hatchling, Ruff e pytest.
- Confira a coerência com `uv.lock` e os builds. Alterar extras impacta as imagens.

### `uv.lock`

Fonte: [uv.lock](../../uv.lock).

- Fixa a resolução de dependências usada pelos builds.
- Gerado e consumido pelo uv, a partir do projeto declarado.
- Verifique junto ao `pyproject.toml`. Atualize via resolução do uv.

**Contratos gerados** [docs/contratos/catalogo.json](../../docs/contratos/catalogo.json), [docs/contratos/resultado.schema.json](../../docs/contratos/resultado.schema.json), [docs/contratos/tarefa.schema.json](../../docs/contratos/tarefa.schema.json). `pacotes/sinergia_contratos/exportar.py` (`main`, linha 12) exporta os modelos e o catálogo. Compare a saída com os arquivos versionados ao alterar contrato.
