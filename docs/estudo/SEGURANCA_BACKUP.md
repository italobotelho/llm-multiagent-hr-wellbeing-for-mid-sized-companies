# Segurança, backup e recuperação

Este guia usa como fonte o SinergIA 2 da revisão `1e7a9b6`. Os comandos de recuperação destinam-se a um PostgreSQL descartável, com configuração e volumes separados. Identifique o destino antes de qualquer comando que altere dados.

## Fronteiras de acesso

| Área | Controles observados | O que conferir ao mudar |
|---|---|---|
| Web | Sessão no servidor, cookie HttpOnly, verificação de perfil, CSRF em rotas web protegidas e limite de falhas de login. | Login, troca de senha, privacidade, leitura por perfil e escopo de recurso. |
| Agentes | Código de registro, aprovação, token Bearer e identidade correlacionada ao resultado. | Reenvio, rotação do token, callback aprovado e conectividade nos dois sentidos. |
| Anexos | Metadados no PostgreSQL e bytes em volume. O download para agentes usa URL assinada de validade curta. | Alcance da base de URL, tipo e tamanho, SHA-256 e tratamento de link vencido. |
| PostgreSQL | Papéis de serviço, concessões por schema e objeto, visões de relatório e proteção de histórico por trigger. | Separe contas de aplicação, leitura e manutenção. Agentes reais usam papéis específicos. |
| LLM | Cliente central, modo falso e proteção de padrões de CPF e senha no texto tratado. | Confira que cada entrada, prompt, rastro e checkpoint respeita o tratamento de dados definido. O estado estruturado e os blobs não devem ser usados como fonte de exportação ampla. |
| Entregas | Destinatário, preferência e supressão de e-mail para saídas marcadas como sensíveis. | Confirme canal, consentimento, horário e cópias enviadas. Mailpit contém mensagens recebidas. |

O PostgreSQL atual é publicado em `127.0.0.1:5432`. A0, Mailpit, Adminer e consoles têm portas publicadas com vínculo mais amplo. Antes de usar a LAN, modele os fluxos permitidos e aplique TLS e regras de rede no ambiente autorizado. Os consoles dos simuladores e Mailpit são ferramentas de demonstração. Use o [manual de conexões](MANUAL_CONEXOES.md) para revisar endereços, TLS e papéis.

O projeto usa `CHAVE_MESTRA` para material cifrado no banco e `SEGREDO_SESSAO` para assinatura de links. Preserve a chave de decifragem em armazenamento de segredos protegido. Para recuperar tokens e chave de integração já cifrados, o valor de `CHAVE_MESTRA` precisa corresponder ao backup. A rotação sem plano de recifragem invalida a leitura de segredos existentes. Ao restaurar em laboratório, mantenha a Groq em modo falso, os agendamentos desativados inicialmente e o SMTP apontando para Mailpit local. Evite abrir acesso a usuários reais enquanto o destino ainda estiver sendo validado.

Fontes: `servicos/a0/autenticacao/sessao.py` (`criar` e `carregar`, 17–43), `servicos/a0/autenticacao/permissoes.py` (`exigir` e `csrf`, 34–62), `servicos/a0/api/agentes.py` (`receber_resultado` e `link_arquivo`, 42–61), `pacotes/sinergia_comum/cifra.py` (`cifrar` e `decifrar`), `servicos/a0/seguranca.py` (`gerar` e `conferir`, 22–38), [matriz de privilégios](DICIONARIO_BANCO.md#matriz-de-permissões).

## O que preservar

| Item | Fonte | Utilidade na recuperação |
|---|---|---|
| Dump lógico do PostgreSQL | Banco `sinergia` e volume `pg_dados` | Casos, mensagens, tarefas, configurações cifradas, catálogo e checkpoints. |
| Anexos | Volume `arquivos` em `/dados/arquivos` | Bytes que correspondem a `orquestracao.arquivo.caminho` e `sha256`. |
| Estado dos simuladores, quando necessário | Volume `agentes_sim_dados` em `/dados` | SQLite, pendências, histórico e token local. Coordene com o cadastro restaurado do A0. |
| Configuração e segredos | Configurações privadas do núcleo e dos agentes | URLs, CA, papel, política de sessões e acesso a valores cifrados. Guarde referências de credenciais em cofre ou equivalente. |
| Código, lock e imagens | Revisão Git e imagens usadas | Reproduz o conjunto de migrações e o formato esperado pela aplicação. |
| Configuração PostgreSQL fora do dump | Provisionamento, `db/permissoes.sql`, rede e parâmetros | Papéis, proprietários, `pg_hba.conf`, TLS e parâmetros como `sinergia.hoje` requerem verificação explícita. |

O volume `backups` é o destino local da aplicação. Faça uma cópia protegida em outro armazenamento, registre a revisão, a data, o banco de origem, os objetos incluídos e checksums. Restrinja leitura e retenção do material. Para obter um par coerente de dump e anexos, interrompa as escritas na origem autorizada durante a janela de coleta ou use um procedimento de snapshot consistente testado. Um dump lógico oferece consistência para o banco; ele não congela o volume de anexos.

## Backup lógico sem recriar dados

Para recuperação previsível em PostgreSQL 16, gere o dump com o cliente PostgreSQL 16 e valide o arquivo com `pg_restore` da mesma versão principal. No Ubuntu, configure libpq para a origem e use um arquivo de senhas privado. Os executáveis abaixo presumem a instalação de clientes PostgreSQL 16 no caminho padrão dos pacotes Debian/Ubuntu. Confira as versões antes de usar.

```bash
umask 077
backup_dir="$(mktemp -d)"
export PGHOST=127.0.0.1 PGPORT=5432 PGDATABASE=sinergia PGUSER=manutencao
# Selecione o PGPASSFILE privado antes da conexão.
/usr/lib/postgresql/16/bin/pg_dump --version
/usr/lib/postgresql/16/bin/pg_dump -Fc --no-privileges > "$backup_dir/sinergia.dump"
/usr/lib/postgresql/16/bin/pg_restore --list "$backup_dir/sinergia.dump" > "$backup_dir/inventario.txt"
```

O código também oferece `fazer_backup()` em `servicos/db_init/restaurar.py:23–31`. Usa o cliente instalado na imagem da aplicação, a conta `manutencao` e grava `sinergia_<data-hora>.dump` no volume de backups. Confira a versão desse cliente e teste a abertura do arquivo com a ferramenta de recuperação. A imagem da aplicação instala `postgresql-client` do sistema base sem fixar a versão principal. No ensaio, a imagem da aplicação tinha `pg_dump 17.12`. O `pg_restore 16.16` rejeitou o formato de arquivo custom gerado por esse cliente. Se o único backup disponível foi produzido por cliente mais novo, liste com a versão que o escreveu e ensaie a restauração em servidor de versão compatível. Valide quaisquer comandos SQL específicos da versão antes de planejar transferência para um servidor mais antigo.

Comando para acionar apenas o backup embutido no projeto de origem autorizado:

```bash
docker compose run --rm --no-deps -T db-init python -c 'from db_init.restaurar import fazer_backup; print(fazer_backup())'
```

Se usar o backup embutido, copie-o para um diretório privado com `docker compose cp "a0:/dados/backups/NOME_RETORNADO.dump" "$backup_dir/sinergia.dump"`, substituindo o nome no comando. Se já gerou o dump diretamente, use o mesmo diretório para copiar os anexos. Faça as duas operações na janela definida para manter os pares coerentes.

```bash
mkdir "$backup_dir/arquivos"
docker compose cp a0:/dados/arquivos/. "$backup_dir/arquivos"
tar -C "$backup_dir/arquivos" -cf "$backup_dir/arquivos.tar" .
(cd "$backup_dir" && sha256sum sinergia.dump arquivos.tar > SHA256SUMS)
```

Liste o conteúdo com `pg_restore --list` e verifique o arquivo contra o checksum na transferência. Um arquivo custom requer `pg_restore`. A rotina passa `--no-privileges` ao gerar o dump. Ao restaurar o formato custom, use explicitamente `--no-owner` e `--no-privileges` quando quiser reprovisionar donos e concessões no destino, como no procedimento abaixo.

Referências: [pg_dump no PostgreSQL 16](https://www.postgresql.org/docs/16/app-pgdump.html), [pg_restore no PostgreSQL 16](https://www.postgresql.org/docs/16/app-pgrestore.html).

## Recuperar em destino isolado

Exemplo para um Compose descartável com o serviço `db`, o mesmo código da origem, um dump gerado com cliente 16 e um serviço recuperado com volume de anexos vazio. Substitua `lab-recuperacao`, `/caminho/compose-lab.yml` e os nomes de papéis/serviços de acordo com o laboratório. Durante o procedimento, mantenha a aplicação e os agentes do destino parados. A conta administrativa é usada somente para restaurar e provisionar.

1. **Confirme o destino e o backup.** Verifique nome de projeto, portas e volumes e confira o checksum do arquivo transferido. Provisione o PostgreSQL da major compatível. Use um banco vazio e um arquivo de origem confiável.
2. **Restaure o conteúdo.** O exemplo usa o próprio cliente da imagem PostgreSQL para ler o arquivo pela entrada padrão. `--exit-on-error --single-transaction` faz o ensaio falhar na primeira operação inválida e mantém a restauração em uma transação.

```bash
lab() { docker compose -p lab-recuperacao -f /caminho/compose-lab.yml "$@"; }
lab exec -T db pg_restore --list < "$backup_dir/sinergia.dump"
lab exec -T db createdb -U lab_admin sinergia_recuperada
lab exec -T db pg_restore -U lab_admin --dbname=sinergia_recuperada \
  --no-owner --no-privileges --exit-on-error --single-transaction < "$backup_dir/sinergia.dump"
```

3. **Reconcilie papéis, donos e parâmetros.** Provisione os papéis no cluster de destino. No exemplo, o mesmo cluster descartável já tinha os papéis, pois foi usado para ensaiar origem e destino em bancos distintos. Em cluster novo, ajuste `db-init` para o destino e provisione antes de ajustar donos. As tabelas de `langgraph` devem ficar sob `a0_orquestrador`, como no ambiente original. Em PostgreSQL, `\gexec` executa os comandos produzidos pela consulta abaixo. Confira a data de referência da origem antes de substituir o valor ilustrativo.

```bash
lab exec -T db psql -X -v ON_ERROR_STOP=1 -U lab_admin -d sinergia_recuperada <<'SQL'
SELECT format('ALTER TABLE %I.%I OWNER TO a0_orquestrador;', schemaname, tablename)
FROM pg_tables
WHERE schemaname = 'langgraph';
\gexec
ALTER DATABASE sinergia_recuperada SET sinergia.hoje = '2026-11-24';
SQL
lab run --rm --no-deps -T -e DB_NOME=sinergia_recuperada db-init python -m db_init.migrar
```

Com a mesma revisão, o comando deve validar os hashes de migração e reaplicar privilégios. Em instância nova, ele pode ser usado primeiro para criar papéis e conferir hashes, seguido por ajuste de donos e nova reaplicação para conferir a matriz. O comando também reconfigura as credenciais dos papéis conforme o ambiente do laboratório. Não o aponte a um cluster que compartilhe contas com a aplicação ativa. Alinhe `SINERGIA_DATA_REFERENCIA` no processo A0 com o valor SQL ou remova ambos se a instalação usar a data corrente.

4. **Recupere os anexos no volume novo.** Confirme que o serviço do destino usa o banco recuperado e monta o volume de recuperação em `/dados/arquivos`. Use apenas um arquivo de anexos de procedência conhecida.

```bash
lab run --rm --no-deps -T a0 tar -C /dados/arquivos -xf - < "$backup_dir/arquivos.tar"
```

5. **Valide antes de liberar.** Compare contagens e chaves representativas com a origem. Confira privilégios, dono das tabelas de checkpoint e consistência de arquivos pelo SHA-256 registrado. Inicie o A0 isolado e confira `GET /saude`. Teste login autorizado, atestados, um download assinado, um fluxo de chat e comunicação com os simuladores de laboratório quando necessário. Para avaliar retomada de uma tarefa pendente, preserve o contexto e a versão do checkpointer e ensaie esse caso explicitamente. O simples fato de o A0 iniciar não comprova uma retomada específica.

## Backup, restauração da demonstração e retorno de versão

No Makefile, `restaurar-demo` chama `db_init.restaurar`. A interface administrativa também chama essa rotina. Ela faz um dump, executa a limpeza dos schemas de dados e gera uma nova carga fictícia. A limpeza e a geração são transações distintas. Essa operação pode invalidar sessões, retirar casos e substituí-los por dados da demonstração. A finalidade é reinicializar a demonstração. Para recuperar um ponto de backup, use o procedimento de `pg_restore` em outro destino.

Depois de uma mudança mal-sucedida de código, uma imagem anterior pode ser suficiente se o banco e o protocolo forem compatíveis. Após mudança incompatível em esquema ou dados, use migração corretiva ou backup restaurado em destino separado, com plano de troca e teste prévio. O [guia de desenvolvimento](GUIA_DESENVOLVIMENTO.md) trata de Git, imagens e migrações.

Fontes: `servicos/db_init/restaurar.py` (`fazer_backup`, 23–31, e `restaurar`, 34–47), `servicos/dados_ficticios/semear.py` (`limpar`, 164–170), `servicos/a0/web/admin.py` (`restaurar`, a partir de 393), `servicos/db_init/migrar.py` (`aplicar`, 40–60).

## Ensaio da Fase 7

No laboratório, gerei um dump com o cliente PostgreSQL 16 e restaurei em outro banco vazio do cluster descartável. Reapliquei as permissões, reatribuí as quatro tabelas do LangGraph ao papel do A0 e copiei os anexos para outro volume. O A0 restaurado respondeu com banco saudável e conseguiu ler a visão de agentes. O SHA-256 dos 16 arquivos recuperados coincidiu com as referências do banco, e um download assinado devolveu os mesmos bytes.

As contagens de origem e destino coincidiram em 400 colaboradores, 30 casos, 16 anexos, sete migrações da aplicação e dez registros de migração do checkpointer. O ensaio usou dados fictícios. Retomada de callback pendente e restauração do SQLite dos simuladores ficaram fora desse ensaio.
