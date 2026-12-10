# Protocolo `sinergia/1`

Modelos Pydantic em `pacotes/sinergia_contratos` (A0 e agentes usam os mesmos). JSON Schema em
`docs/contratos/` (`make contratos`). Campos extras são recusados.

## Envelope

| Campo | TAREFA | RESULTADO | Observação |
|---|---|---|---|
| `protocolo` | ✔ | ✔ | sempre `"sinergia/1"` |
| `id_mensagem` | ✔ | ✔ | UUID; TAREFA repetida devolve o mesmo resultado |
| `tipo` | `TAREFA` | `RESULTADO` | |
| `acao` | ✔ | ✔ | do catálogo (abaixo) |
| `origem` / `destino` | `A0` → agente da ação | agente da ação → `A0` | validado |
| `correlacao` | ✔ | ✔ | `{id_caso, thread_id, id_tarefa}` copiado da TAREFA |
| `contexto` | ✔ | — | `{id_colaborador, perfil, canal (portal/email/painel), data_hora}` |
| `registro_inicial` | casos | — | o que o A0 preencheu ao abrir o caso (inclui `nome`) |
| `payload` | ✔ | ✔ | dados da ação |
| `em_resposta_a` | — | ✔ | `id_mensagem` da TAREFA |
| `status` | — | ✔ | `OK`, `PRECISA_HUMANO`, `ERRO` (este exige `erro`) |
| `estado_proposto` | — | ✔ | um dos 9 estados do caso ou nulo; o A0 valida |
| `saidas` | — | ✔ | o que o A0 entrega a pessoas (`tipo, para{perfil,id_colaborador}, nivel_detalhe, titulo, texto, fontes, canais_sugeridos, agendar_para, sensivel`) |
| `eventos` | — | ✔ | `{tipo, dados}`; tipos do catálogo |
| `decisao` | — | ✔ | `{motivo, usou_llm, confianca, modelo}` |
| `erro` | — | com ERRO | `{codigo, mensagem, reprocessavel}` |

## Rotas

| Quem expõe | Rota | Uso |
|---|---|---|
| Agente | `POST /tarefas` | 200 + RESULTADO (síncrono) ou 202 `{aceita, id_mensagem}` (assíncrono). 401 sem token; 422 envelope inválido (com `detalhes`) |
| Agente | `GET /saude` | `{ok, agente, versao, modo, tarefas_pendentes}` (no `A2-sinergia`, inclui `pronto` e retorna HTTP `503` até concluir o pré-carregamento de *embeddings* no startup) |
| Agente | `GET /cartao` | `{agente, nome, versao, protocolo, transporte, acoes[]}` |
| A0 | `POST /agentes/registrar` | `{codigo_registro, cartao, endereco{esquema,host,porta}}` → `{id_agente, situacao, token}` |
| A0 | `POST /agentes/{agente}/sinal` | sinal de vida (Bearer); responde `{situacao}` |
| A0 | `POST /agentes/resultados` | RESULTADO assíncrono (Bearer); idempotente por `id_mensagem` |
| A0 | `GET /arquivos/{id}?token=…` | download do anexo por link temporário (15 min) |

Autenticação: `Authorization: Bearer <token do agente>` nos dois sentidos. O agente simulado aceita chamada sem token
só antes de ser aprovado e só com o cabeçalho `X-Sinergia-Teste: 1` (botão "Testar" do painel).

Tempos: síncrono 60 s (configurável por agente); assíncrono `tempo_limite_assincrono_min` (padrão 120); o A0 repete
só em erro de rede, até 2 vezes, com o mesmo `id_mensagem`. Arquivos vão como `arquivo {url, mime, sha256}`, nunca
em base64. Datas ISO 8601 com fuso.

## Catálogo de ações

Ver `pacotes/sinergia_contratos/catalogo.py` (ou `docs/contratos/catalogo.json`) e a seção 8.3 da especificação.
Inclui todas as ações ativas e planejadas: `a1.*`, `a2.responder`, `a2.orientar_epi` (F6), `a2.acompanhar_afastamento` (F7, restrita a `marco="retorno"`), `a2.gerar_lembretes`, `a2.recomendar_beneficios` e `a3.*`.
Uma TAREFA de exemplo por ação em `testes/tarefas_exemplo/`.

## Eventos

`atestado.registrado`, `atestado.em_validacao_rh`, `atestado.decisao_rh`, `atestado.invalido`,
`atestado.baixa_registrada`, `solicitacao_epi.aberta`, `prazo_legal`, `alerta.sem_resposta`, `mensagem_rh.nova`.
O que o A0 faz com cada um está em `servicos/a0/casos/eventos.py` (tabela de dados).
