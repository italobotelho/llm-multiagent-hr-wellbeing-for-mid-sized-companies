# Guia de desenvolvimento e manutenção

O SinergIA 2 usa um projeto Python 3.12 com extras `app` e `agente`, lock compartilhado e dois projetos Docker Compose. O [índice de estudo](README.md) liga arquitetura, código, banco e roteiros. Trabalhe em um laboratório sempre que a mudança ou a sua verificação escrever dados.

## 1. Preparar o ambiente e uma branch

Na raiz do repositório, confira o estado antes de editar. O nome de branch abaixo é ilustrativo. Quando houver alterações locais, decida com o autor quais pertencem à mesma tarefa antes de trocar de branch.

```bash
git status --short --branch
git log -5 --oneline
git switch -c estudo/minha-alteracao
uv sync --locked --all-extras
uv run --locked python --version
```

Selecione a função no [mapa](MAPA_FUNCOES.md), leia o chamador e identifique o dado que entra e o efeito que sai. Para uma alteração em classificação, por exemplo, percorra `classificar`, `no_classificar` e `preparar_a2` antes de editar. Rode primeiro os testes do módulo. Confira o diff e adicione apenas os arquivos pertinentes ao commit:

```bash
git diff --check
git diff
git status --short
```

Use `git add caminho/do/arquivo` e uma mensagem de commit que diga o comportamento alterado. Consulte `git show COMMIT` e `git diff COMMIT_ANTES..COMMIT_DEPOIS` para revisar outra versão. Para explorar uma revisão sem trocar os arquivos do diretório atual, use `git worktree add --detach ../sinergia2-revisao COMMIT`. Cada worktree precisa de configuração local e ambiente isolado.

Fontes: `pyproject.toml:1–56`, `servicos/a0/roteamento/classificar.py` (`classificar`, 37–62), `servicos/a0/grafo/conversa.py` (`no_classificar`, 97–118, e `preparar_a2`, 217–222).

## 2. Selecionar o teste certo

| Alvo | O que cobre | Ambiente |
|---|---|---|
| `make lint` | Ruff. | Ambiente local. |
| `make teste-unit` | Contratos, roteamento, regras, entregas e cliente LLM simulado. | Ambiente local. |
| `make teste-agentes` | Contrato e simuladores com FastAPI TestClient e armazenamento temporário. | Ambiente local. |
| `make teste-banco`, `make teste-dados` | Esquema, permissões e dados fictícios. | PostgreSQL descartável. |
| `make teste-integracao`, `make teste-e2e` | HTTP real, sessão, estados, registro, jobs, callbacks e fluxos de interface. | Núcleo, Mailpit e agentes em laboratório. Alguns testes mudam configuração e dados. |
| `make teste` | Agrega lint e grupos anteriores. | Use laboratório por incluir testes de escrita. |

Exemplo de teste selecionado e execução com saída detalhada:

```bash
uv run --locked --all-extras pytest -q testes/unitarios/test_regras.py
uv run --locked --all-extras pytest -vv -x -k 'roteamento or transicao' testes/unitarios
uv run --locked ruff check .
```

Os testes HTTP têm endereços locais fixos nas fixtures. Para usar a suíte como está, execute em uma VM ou host de teste onde suas portas padrão estejam livres. No mesmo host do sistema ativo, uma alternativa é alterar apenas uma cópia temporária das fixtures ou redirecionar suas constantes em um runner de laboratório. Confirme que o teste aponta também para **o PostgreSQL e o Mailpit do laboratório**. Trocar só a URL do A0 deixa outras operações apontando para as portas antigas.

Fontes: `Makefile` (alvos `teste-*`), `testes/integracao/conftest.py` (`Sessao`, `no_ar`, `agentes_aprovados`), `testes/e2e/conftest.py` (`emails`, `texto_email`), [roteiros rastreados](ROTEIROS_RASTREADOS.md).

### Ambiente separado no mesmo Ubuntu

1. Crie um diretório de laboratório fora do checkout ativo com cópias dos Compose. Preserve os caminhos absolutos de build ou reutilize imagens já construídas. Use um nome de projeto exclusivo para cada Compose. Se fizer rebuild de laboratório, use tags próprias, para não alterar a referência de imagem usada em uma futura recriação do sistema ativo.
2. Troque o nome explícito `sinergia2-rede` no núcleo e na rede externa dos simuladores. Preserve os nomes dos serviços dentro dessa nova bridge, como `db`, `a0` e `agente-a1`, para que links internos continuem resolvendo.
3. Use portas de host exclusivas e restritas a loopback. Por exemplo, escolha `15432`, `18000`, `18025`, `11025`, `18080` e `18101`–`18103`. Os números internos continuam como nos Compose originais. Confira as portas com `docker compose -p NOME -f ARQUIVO port SERVICO PORTA_INTERNA`.
4. Use credenciais fictícias próprias, volumes novos, SMTP no Mailpit do laboratório e LLM em modo falso. Ajuste URLs públicas para as portas de host e URLs internas para a bridge. Fixe ou remova `SINERGIA_DATA_REFERENCIA` conforme o teste. A data do relógio afeta expiração, e o PostgreSQL também compara valores com seu próprio relógio.
5. Inspecione os nomes dos serviços, redes e volumes com `docker compose config --services`, `--networks` e `--volumes`, selecionando o arquivo e o projeto do laboratório. Depois confira `ps`, `/saude` e os cartões. Aprove os agentes nesse A0.
6. Ao terminar, pare somente os recursos identificados do laboratório. Se tiver autorização para descartar também os dados dele, confira o nome do projeto e os volumes antes de executar a remoção.

O laboratório dos roteiros usou imagens já instaladas, portas aleatórias de loopback e rede e volumes exclusivos. A máquina de desenvolvimento pode ter vários bancos e projetos Compose com nomes parecidos. Sempre confirme o destino antes dos testes de escrita.

## 3. Quando reiniciar ou reconstruir

| Mudança | Operação no ambiente autorizado |
|---|---|
| Markdown ou scripts executados no host | Rode o comando afetado no host. |
| Python, templates ou ativos copiados para a imagem | Rebuild e recriação do serviço consumidor. Os Compose atuais não montam a árvore do código como bind mount. |
| Variáveis do ambiente ou Compose | Recrie os serviços afetados para aplicar a definição. `restart` reutiliza o contêiner e sua configuração existente. |
| Entrada Tailwind ou classes usadas em templates | Recompile para o ambiente local ou reconstrua a imagem. O CSS final é gerado no build. |
| Dependências no `pyproject.toml` e `uv.lock` | Sincronize o host e reconstrua as imagens que usam o extra alterado. |
| Migração ou concessão PostgreSQL | Aplique no banco autorizado. Rebuild sozinho não migra o banco. |
| Assuntos, jobs e parâmetros editáveis no painel | Alguns recarregam cache ou agenda no próprio A0. Confira o comportamento pelo roteiro de teste correspondente. |

### A0

No Compose original, `db-init` tem a definição de build da imagem compartilhada. `a0` consome essa imagem.

```bash
docker compose build db-init
docker compose up -d --no-deps --force-recreate a0
docker compose ps a0
curl -fsS --max-time 5 http://127.0.0.1:8000/saude
```

Use esses comandos apenas no projeto autorizado. O primeiro constrói a imagem sem iniciar `db-init`. A recriação acima pressupõe dependências já saudáveis e esquema compatível. Se a mudança exigir migração, siga a seção abaixo antes de expor a nova versão.

### Agentes simulados

A1, A2 e A3 usam a mesma imagem. É possível reconstruir e recriar só um contêiner. Os outros continuam na imagem que já carregaram até serem recriados.

```bash
docker compose -f agentes_sim/docker-compose.yml build agente-a2
docker compose -f agentes_sim/docker-compose.yml up -d --no-deps --force-recreate agente-a2
docker compose -f agentes_sim/docker-compose.yml ps agente-a2
curl -fsS --max-time 5 http://127.0.0.1:8102/saude
```

Se o código compartilhado alterar o contrato, planeje compatibilidade entre o A0 e agentes que ainda usam imagens antigas. O volume SQLite mantém estado e token do simulador. Reconstruir e recriar são operações diferentes de limpar esse volume.

Fontes: `docker-compose.yml:31–57`, `agentes_sim/docker-compose.yml:5–32`, `docker/app.Dockerfile:20–27`, `docker/agente_sim.Dockerfile:17–30`.

## 4. Dependências, migrações e retorno a uma revisão

Para atualizar uma dependência por vez, confirme primeiro a versão em execução e leia as notas oficiais da biblioteca. Depois faça a atualização em uma branch:

```bash
uv run --locked python -c 'from importlib.metadata import version; print(version("fastapi"))'
uv lock --upgrade-package fastapi
uv sync --locked --all-extras
git diff -- pyproject.toml uv.lock
```

Dependências com requisitos incompatíveis podem exigir uma alteração declarada no `pyproject.toml`. Valide o lock, a suíte e as imagens afetadas. Quando o contrato Pydantic mudar intencionalmente, execute `make contratos` no checkout de desenvolvimento e revise os três arquivos gerados.

Para mudança de esquema, crie um arquivo novo em `db/migracoes/NNNN_nome.sql`. O migrador verifica o hash dos arquivos aplicados. As concessões ficam em `db/permissoes.sql`. Verifique permissões para objetos e sequências, execução com dados existentes e inicialização limpa. Em laboratório, o comando `docker compose run --rm --no-deps db-init python -m db_init.migrar` aplica migrações e permissões contra o banco já iniciado, sem rodar a carga fictícia completa. Esse comando também prepara papéis da instância. Antes de usá-lo fora do laboratório, confira a política de credenciais dos papéis.

Para voltar a uma revisão de código, primeiro verifique se seu esquema, contrato e checkpoints são compatíveis. Em ambiente compartilhado, `git revert COMMIT` cria um commit que desfaz a mudança preservando o histórico. Um checkout separado permite reconstruir a versão anterior para teste. Voltar uma imagem não reverte uma migração. Para mudança de dados ou esquema incompatível, escolha uma migração corretiva ou recuperação validada de backup em destino separado. Consulte [segurança e backup](SEGURANCA_BACKUP.md).

Fontes: `servicos/db_init/migrar.py` (`aplicar`, 40–60 e entrada do módulo, 63–72), `pacotes/sinergia_contratos/exportar.py` (`main`, 12–18).

## 5. Depuração e VS Code

Comece pelo sintoma e pelos identificadores. `GET /saude` confirma o acesso do A0 ao banco. Veja `docker compose logs --tail=100 a0` no projeto autorizado e use os [monitores](GUIA_MONITORAMENTO.md) para seguir a tarefa ou o caso. Consulte também o console do agente e o Mailpit quando o problema envolver callback ou SMTP. Evite copiar logs brutos com conteúdo pessoal ou tokens.

### Breakpoints no host

Abra a raiz pelo VS Code, instale a extensão Python/Python Debugger e selecione `.venv/bin/python` em **Python: Select Interpreter**. Você pode depurar um teste selecionado pelo painel de testes ou copiar este exemplo para um `.vscode/launch.json` local:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "SinergIA 2 — regra local",
      "type": "debugpy",
      "request": "launch",
      "module": "pytest",
      "cwd": "${workspaceFolder}",
      "args": ["-q", "testes/unitarios/test_regras.py"],
      "console": "integratedTerminal",
      "justMyCode": true
    }
  ]
}
```

Para depurar o A0 no host, use `module: "uvicorn"` e argumentos `["a0.principal:app", "--host", "127.0.0.1", "--port", "18000"]`, com configuração do laboratório. O processo no host não resolve necessariamente `db` ou `agente-a1`. Informe um banco de teste alcançável e endereços que o processo consiga usar. O A0 depende de templates e do CSS compilado, caso seja preciso observar a interface visual.

### Breakpoints dentro de contêiner

Use uma imagem derivada **só no laboratório**, com o `debugpy` instalado no mesmo ambiente Python que roda o aplicativo. As imagens do projeto e o lock não incluem `debugpy`. O processo do A0 pode ser iniciado no serviço de laboratório com:

```text
python -m debugpy --listen 0.0.0.0:5678 -m uvicorn a0.principal:app --host 0.0.0.0 --port 8000
```

Publique a depuração no host de laboratório como `127.0.0.1:5678:5678` e use rede Docker privada. O listener do debugger permite inspecionar e executar código no processo. Em host remoto, mantenha loopback e use túnel privado autorizado. Para o simulador, substitua o módulo Uvicorn por `agente_sim.servidor:app`, use a porta interna da identidade e publique um porto de depuração exclusivo. Evite `--reload` para o primeiro ensaio. `--wait-for-client` é útil para depurar a inicialização, mas pode atrasar o healthcheck.

Exemplo para anexar ao contêiner A0, cujo código foi copiado para `/app`. As fontes precisam corresponder à imagem.

```json
{
  "name": "SinergIA 2 — A0 em contêiner de laboratório",
  "type": "debugpy",
  "request": "attach",
  "connect": {"host": "127.0.0.1", "port": 5678},
  "pathMappings": [
    {"localRoot": "${workspaceFolder}", "remoteRoot": "/app"}
  ],
  "justMyCode": true
}
```

Use um breakpoint em `servicos/a0/web/funcionario.py` (`registrar_ausencia`, linha 154) e outro em `servicos/a0/casos/processador.py` (`aplicar`, linha 113) para o roteiro 1. Para callback, use `servicos/a0/agentes/resultados.py` (`receber`, linha 26). No simulador, o ponto de entrada é `agentes_sim/agente_sim/servidor.py` (`receber_tarefa`, linha 163). Pausas podem acionar timeout e repetição do A0 e atrasar jobs. Ajuste o timeout ou pause jobs somente no laboratório.

Na Fase 7, o debugpy instalado pela extensão do VS Code executou a suíte local de regras, e um simulador em contêiner descartável iniciou sob debugpy e respondeu a `/saude`. O anexo pela interface gráfica e os breakpoints mapeados ainda precisam ser ensaiados no editor.

Referências: [Depuração Python no VS Code](https://code.visualstudio.com/docs/python/debugging), [configuração de mapeamento para contêiner](https://code.visualstudio.com/docs/containers/debug-common).
