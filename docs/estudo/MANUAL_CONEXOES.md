# Manual de conexões com Docker, PostgreSQL e LAN

O destino depende de onde o cliente está rodando. Na configuração atual, o PostgreSQL do SinergIA 2 está publicado em `127.0.0.1:5432` no Ubuntu. O A0 está publicado na porta `8000`. Dentro da rede Docker, os nomes de serviço são `db` e `a0`.

## Escolher o endereço

| Origem da conexão | PostgreSQL | A0 |
|---|---|---|
| Terminal do Ubuntu | `127.0.0.1:5432` | `http://127.0.0.1:8000` |
| Python no Ubuntu | `127.0.0.1:5432` | `http://127.0.0.1:8000` |
| Contêiner em `sinergia2-rede` | `db:5432` | `http://a0:8000` |
| Outro Compose no mesmo host, ligado à rede externa | `db:5432` | `http://a0:8000` |
| Outro computador na LAN | Exige túnel ou publicação específica com TLS e acesso restrito | DNS ou IP do Ubuntu, com HTTPS na configuração proposta |
| Raspberry Pi ou servidor externo | Acesso privado ou túnel autorizado, com papel específico | HTTPS por rede privada ou VPN, com nomes resolvíveis em ambos os sentidos |

`localhost` sempre é o ambiente onde o cliente roda. De dentro do agente em Docker, `localhost:8000` aponta para o próprio contêiner. `db` e `a0` são aliases DNS do Docker disponíveis aos participantes da bridge no mesmo host. No Ubuntu, use a porta publicada. De outro computador, o endereço do host é o IP da interface LAN ou um nome DNS que a resolva. Uma rede bridge local com o mesmo nome em dois computadores continua sendo duas redes distintas.

Na inspeção, a bridge usava a sub-rede `172.20.0.0/16` e gateway `172.20.0.1`. Para exercícios no mesmo host, prefira nomes de serviço. Consulte nomes, vínculos e endereços sem listar o ambiente dos contêineres:

```bash
docker compose ps
docker compose port db 5432
docker compose port a0 8000
docker network inspect sinergia2-rede --format '{{range .Containers}}{{println .Name .IPv4Address}}{{end}}'
```

Fontes: `docker-compose.yml:5–11,14–29,42–57,88–90` e `agentes_sim/docker-compose.yml:13–40`.

## 1. Terminal do Ubuntu

Use `rh_consulta` para estudar as visões agregadas. O prompt do `psql` lê a senha sem colocá-la no comando. O banco padrão do projeto é `sinergia`.

```bash
PGOPTIONS='-c default_transaction_read_only=on' psql -X -W \
  -h 127.0.0.1 -p 5432 -U rh_consulta -d sinergia \
  -c "SELECT current_user, current_database(), current_setting('transaction_read_only');"

curl -fsS --max-time 5 http://127.0.0.1:8000/saude
curl -fsS --max-time 5 http://127.0.0.1:8101/cartao
```

`/saude` no A0 é uma sonda de saúde do serviço. `/cartao` acima é do A1 simulado. A sonda e o cartão não confirmam cadastramento, aprovação, token válido ou entrega de uma tarefa. A API de registro, sinal e resultado está descrita no [protocolo existente](../PROTOCOLO.md).

## 2. Python no Ubuntu

Exemplo de `.env.example` **para um cliente de estudo novo**. Os nomes `DB_PORTA` e `DB_NOME` seguem o projeto. `DB_PAPEL`, `DB_SENHA` e `DB_SSLMODE` neste exemplo pertencem ao cliente abaixo. Forneça a senha ao processo por um mecanismo local de segredos. Os exemplos Python não carregam arquivos `.env` automaticamente.

```dotenv
DB_HOST=127.0.0.1
DB_PORTA=5432
DB_NOME=sinergia
DB_PAPEL=rh_consulta
DB_SENHA=
DB_SSLMODE=prefer
DB_SSLROOTCERT=
A0_URL=http://127.0.0.1:8000
```

Exemplo com **psycopg**. Conectar por argumentos evita problemas de escape em senha com caracteres especiais.

```python
import os
import psycopg

tls = {"sslmode": os.environ.get("DB_SSLMODE", "prefer")}
if os.environ.get("DB_SSLROOTCERT"):
    tls["sslrootcert"] = os.environ["DB_SSLROOTCERT"]

with psycopg.connect(
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORTA"]),
    dbname=os.environ["DB_NOME"],
    user=os.environ["DB_PAPEL"],
    password=os.environ["DB_SENHA"],
    connect_timeout=5,
    options="-c default_transaction_read_only=on",
    **tls,
) as con:
    with con.cursor() as cursor:
        cursor.execute("SELECT current_user, current_database()")
        print(cursor.fetchone())
```

Exemplo com **SQLAlchemy Core**. Use `URL.create` com os valores brutos. Não imprima a URL da conexão.

```python
import os
from sqlalchemy import URL, create_engine, text

query = {"sslmode": os.environ.get("DB_SSLMODE", "prefer")}
if os.environ.get("DB_SSLROOTCERT"):
    query["sslrootcert"] = os.environ["DB_SSLROOTCERT"]

url = URL.create(
    "postgresql+psycopg",
    username=os.environ["DB_PAPEL"],
    password=os.environ["DB_SENHA"],
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORTA"]),
    database=os.environ["DB_NOME"],
    query=query,
)
engine = create_engine(
    url,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 5, "options": "-c default_transaction_read_only=on"},
)
try:
    with engine.connect() as con:
        print(con.execute(text("SELECT current_user, current_database()")).one())
finally:
    engine.dispose()
```

Exemplo com **httpx**. Em HTTPS, se a rede usar uma CA privada, disponibilize-a ao cliente e ajuste a confiança local. O exemplo mantém a validação de certificado habilitada.

```python
import os
import httpx

with httpx.Client(base_url=os.environ["A0_URL"], timeout=5.0) as client:
    response = client.get("/saude")
    response.raise_for_status()
    print("A0:", response.status_code)
```

No código do núcleo, `criar_engine` usa o papel solicitado e recorre à configuração compartilhada. Ao reutilizar esse helper, passe sempre o papel do serviço, pois a omissão seleciona a conta administrativa. Para um agente real independente, prefira credencial própria do papel que ele precisa. O papel `rh_consulta` serve para este exercício de leitura agregada.

Fontes: `pacotes/sinergia_comum/bd.py` (`url`, `url_psycopg` e `criar_engine`, linhas 17–34), `pacotes/sinergia_comum/config.py` (`Config` e `carregar`, linhas 18 e 57 em diante).

## 3. Contêiner na rede do SinergIA 2

Defina `DB_HOST=db` e `A0_URL=http://a0:8000`. O exemplo de diagnóstico reutiliza um contêiner já na rede e requer acesso ao Docker. O `psql` pede a senha interativamente.

```bash
docker compose exec a0 psql -X -W -h db -p 5432 -U rh_consulta -d sinergia \
  -c 'SELECT current_user, current_database();'
docker compose exec -T a0 curl -fsS --max-time 5 http://a0:8000/saude
```

## 4. Agente em outro projeto Compose

Declare a bridge externa. Este trecho é um modelo para o Compose do futuro agente, com imagem e porta ilustrativas. O processo precisa escutar em `0.0.0.0:8111` no contêiner. O alias `a1-real` pertence à rede compartilhada. O cadastro do agente deve anunciar o alias e a porta que o A0 pode alcançar.

```yaml
services:
  a1-real:
    image: exemplo/a1-real:dev
    env_file: .env
    environment:
      DB_HOST: db
      DB_PORTA: "5432"
      A0_URL: http://a0:8000
      HOST_PUBLICO: a1-real
      PORTA: "8111"
    networks:
      sinergia:
        aliases: [a1-real]

networks:
  sinergia:
    name: sinergia2-rede
    external: true
```

No exemplo de configuração do agente, `DB_PAPEL=a1_recepcao` e a credencial é fornecida ao processo. Para A2 e A3, use os papéis correspondentes. `A0_URL`, `HOST_PUBLICO` e `PORTA` são nomes usados pelo simulador e podem ser adotados no futuro agente. Nenhuma publicação de porta é necessária para A0 e agente trocarem HTTP na bridge. Evite ativar duas instâncias que disputem a mesma identidade no A0. O procedimento de troca será detalhado na Fase 4.

## 5. Agente em outro computador na LAN

Há dois sentidos HTTP. O agente precisa chegar ao A0 para registro, sinal e resultado. O A0 precisa chegar ao endereço anunciado pelo agente para `POST /tarefas`. Use DNS interno ou IP estável e configure HTTPS e CA confiável em ambos os sentidos. Selecione o modo **Rede** no cadastro do agente, configure esquema, host, porta e a CA conforme necessário. Se usar proxy reverso, valide o endereço a partir do contêiner A0 e do agente, além do navegador.

**Anexos merecem um teste separado.** O A0 monta links temporários usando `A0_URL_INTERNA`. Um link começando com `http://a0:8000` funciona na bridge local, mas esse nome em geral não resolve na outra máquina. Uma configuração futura precisa oferecer uma base alcançável pelos agentes que recebem arquivos, preservando a assinatura e a validade de 15 minutos. Evite registrar o parâmetro de token dos links no proxy.

Fontes: `servicos/a0/api/agentes.py` (`link_arquivo` e `baixar_arquivo`, 59–74), `servicos/a0/agentes/cadastro.py` (`editar`, linha 111, e `url_base`, linha 135), `servicos/a0/agentes/cliente.py` (`despachar`, 76–90).

### Se o agente também precisar de acesso SQL

1. **Compose.** Planeje uma publicação no IP privado específico do Ubuntu, por exemplo `192.168.1.20:5432:5432`. Avalie a necessidade de manter também a publicação de loopback para clientes locais.
2. **PostgreSQL.** O PostgreSQL observado já escuta dentro do contêiner em `*`, com TLS desligado. Planeje certificados e chave com as permissões esperadas pelo PostgreSQL e habilite TLS. O IP privado usado no mapeamento pertence ao host Ubuntu. Dentro do banco em contêiner, `listen_addresses` se refere às interfaces do próprio contêiner.
3. **Autenticação.** Em `pg_hba.conf`, restrinja por banco, papel e endereço de origem efetivamente observado pelo PostgreSQL. A primeira regra aplicável decide. Como exemplo de linha planejada para um A1 com origem `192.168.1.42`: `hostssl sinergia a1_recepcao 192.168.1.42/32 scram-sha-256`. Revise as regras amplas existentes e valide a origem real em instalações com NAT ou proxy.
4. **Firewall.** Restrinja a porta do PostgreSQL aos hosts autorizados e verifique como a publicação do Docker interage com as regras de encaminhamento do host. Faça a verificação de um host autorizado e de outro fora do conjunto permitido.
5. **Cliente.** Use CA confiável e `sslmode=verify-full`, com o nome DNS correspondente ao certificado. No cliente `psql`, `\conninfo` mostra os parâmetros da sessão, incluindo SSL quando negociado. Em SQL, `SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid();` permite confirmar TLS na sessão atual.

Configure uma senha por papel antes de conceder acesso remoto. O setup de demonstração usa `SENHA_PAPEIS` compartilhada, e reinicializar os papéis pelo `db-init` pode reaplicar essa política. A política de credenciais precisa considerar a inicialização e todas as aplicações que usam esses papéis. Nenhum agente real deve usar superusuário.

Fontes: `docker-compose.yml:14–29`, `servicos/db_init/papeis.py` (`criar_papeis`), [matriz e catálogo do banco](DICIONARIO_BANCO.md).

## 6. Raspberry Pi ou servidor remoto

Use a topologia LAN por uma rede privada roteada ou VPN. O A0 precisa alcançar o serviço do agente e o agente precisa alcançar o A0, inclusive para anexos. Em servidor externo, teste DNS, certificado e URL em cada sentido antes de trocar a identidade aprovada. Caso haja SQL, limite o acesso aos endereços privados autorizados.

Para estudo remoto a partir de uma máquina com acesso SSH ao Ubuntu, a publicação em loopback pode ser alcançada por encaminhamento local, sem mudança no Compose. Substitua os nomes de exemplo pelo usuário e nome autorizados. A primeira sessão mantém o túnel aberto:

```bash
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:15432:127.0.0.1:5432 usuario@host-ubuntu
```

Em outra sessão, use o cliente com `DB_HOST=127.0.0.1` e `DB_PORTA=15432`. O túnel chega ao PostgreSQL pelo Ubuntu, e a autenticação do papel continua obrigatória. Esse túnel cobre SQL. Ele não cria a comunicação HTTP bidirecional do agente.

O build atual dos simuladores aponta para o binário Linux x64 do Tailwind. Para Raspberry Pi em ARM, empacote o agente separadamente e confirme o suporte ARM da imagem base e das dependências Python.

Fontes: `docker/app.Dockerfile:3–9`, `docker/agente_sim.Dockerfile:2–10`, [arquitetura geral](ARQUITETURA_GERAL.md).
