# SinergIA — Agente 1 (Recepção de Atestados + API CID)

Repositório standalone do **Agente 1 (`a1_recepcao`)**, responsável pela recepção, OCR, extração estruturada por LLM, validação documental, fluxo de entrega física e validação de códigos **CID-10 / CID-11** com integração à **WHO ICD API** (container local `whoicd/icd-api` + fallback externo `id.who.int`).

## Estrutura do Projeto

- `src/sinergia/agentes/a1_recepcao/` — Código-fonte do Agente 1:
  - `api.py` — API FastAPI
  - `servico.py` — Orquestração das 4 ações (`a1.conversar`, `a1.processar_documento`, `a1.confirmar`, `a1.registrar_baixa_fisica`)
  - `ocr.py` / `extrator_llm.py` / `validador.py` — Pipeline de leitura e validação de atestados
  - `cliente_cid_who.py` — Cliente WHO ICD-11 / CID-10 (container local + API externa)
  - `repositorio.py` — Repositórios em memória e PostgreSQL
  - `seed_cid10.py` / `seed_cid11.py` — Scripts de geração/carga de seeds CID
  - `painel/` — Painel de homologação e diagnóstico em Streamlit
  - `cli_demo.py` — Simulador interativo via terminal
- `tests/a1_recepcao/` — Suíte de testes unitários, de conformidade, WHO ICD API e painel Streamlit
- `db/schema/` e `db/seeds/` — DDL inicial, migrações do A1 (`003`, `004`) e seeds (UFs, CID-10, CID-11)
- `.storage/atestados/` — Amostras sintéticas e gabarito oficial para testes e homologação
- `docs/` — Plano de desenvolvimento do A1, contrato `A0 <-> A1`, relatórios e diagramas

## Pré-requisitos e Setup

1. Crie e ative um ambiente virtual Python (`>=3.12`) e instale as dependências:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

2. Configure as variáveis de ambiente a partir do template:

```powershell
Copy-Item .env.example .env
```

Preencha `GROQ_API_KEY` (e, caso utilize a WHO ICD API externa, `WHO_ICD_CLIENT_ID` e `WHO_ICD_CLIENT_SECRET`).

## Banco de Dados e WHO ICD API Local

1. Suba o PostgreSQL e o container local da WHO ICD API:

```powershell
docker compose up -d
```

2. Aplique os schemas e seeds na ordem:
   - `db/schema/001_schema_inicial.sql`
   - `db/schema/003_alinhar_afastamento_guia_v07.sql`
   - `db/schema/004_adicionar_nome_doenca_cid.sql`
   - `db/seeds/001_seed_a1.sql`
   - `db/seeds/002_seed_ufs_brasil.sql`
   - `db/seeds/003_seed_cid11_pt.sql`
   - `db/seeds/004_seed_cid10_pt.sql`

## Execução

- **API FastAPI:**
  ```powershell
  uvicorn sinergia.agentes.a1_recepcao.api:app --reload
  ```
- **Painel Streamlit:**
  ```powershell
  streamlit run src/sinergia/agentes/a1_recepcao/painel/app.py
  ```
- **Simulador CLI:**
  ```powershell
  python -m sinergia.agentes.a1_recepcao.cli_demo
  ```
- **Testes:**
  ```powershell
  pytest tests/a1_recepcao
  ```

## Painel local no navegador

Na raiz do SinergIA 2, execute `make a1-console` e abra <http://localhost:8101>.
O painel Streamlit usa o agente em memória por padrão, com os modos de conversa
e processamento de documentos em uma sessão de teste independente.

## Integração com o SinergIA 2

A interface `sinergia.agentes.a1_recepcao.api_a0:app` se cadastra no A0 como
`A1`, envia sinal de vida e expõe `/saude`, `/cartao` e `/tarefas`. No painel
administrativo, aprove o cadastro e use os testes existentes. O teste de
processamento usa um PDF sintético. Os testes de ações de gravação passam
pelo contrato do agente sem inserir atestados ou alterar casos do portal.

O A0 mantém o original no seu armazenamento e fornece ao A1 um link
temporário. O A1 baixa uma cópia da origem autorizada, verifica o tamanho e o
SHA-256 e remove a cópia ao terminar. No formulário, o A1 compara o que o
colaborador informou com o que leu no documento. No chat, a confirmação usa
os dados extraídos e as correções do colaborador. O A1 encaminha as
divergências ao RH pelo fluxo de casos do A0.

O papel `a1_recepcao` grava em `afastamento`. A migração
`0008_a1_integracao.sql` vincula o registro ao caso do A0 e permite devolver o
mesmo resultado quando uma tarefa de gravação é reenviada com o mesmo
identificador. A migração `0009` vincula os casos legados quando número, titular, tipo,
período e situação coincidem. Casos sem correspondência precisam ser
revisados no fluxo anterior antes da troca.

Por padrão, o Compose principal usa o OCR com interpretação determinística
local (`A1_MODO_LLM=mock`). A API autônoma `api:app` segue disponível em
`/executar` e utiliza o esquema standalone descrito acima.

### Laboratório com o A0

Use uma rede exclusiva, com o núcleo do SinergIA 2 inicializado, a migração
`0008` e a `0009` aplicadas e sem outro serviço cadastrado como A1. Defina `A1_LAB_REDE`,
`A1_LAB_A0_URL`, `A1_LAB_CODIGO_REGISTRO`, `A1_LAB_DATABASE_DSN` e
`A1_LAB_DATABASE_PASSWORD` na configuração do laboratório. A URL precisa
coincidir com a origem usada pelo A0 para os links de anexos. O DSN aponta
para o banco do núcleo com o papel `a1_recepcao`. Na raiz do SinergIA 2:

```sh
docker compose -p sinergia2-a1-lab -f agentes_sim/compose.a1-laboratorio.yml up --build -d
```

Para testar o adaptador HTTP a partir da raiz, em um ambiente Python com as
dependências do A1 e do SinergIA 2 instaladas:

```sh
A1_DIR=agentes_sim/agente_sim/modelos/A1-sinergia
PYTHONPATH="pacotes:$A1_DIR/src" python -m pytest "$A1_DIR/tests/a1_recepcao/test_api_a0.py"
```
