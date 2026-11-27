# Documentação do Contrato de Comunicação A0 ↔ A1 (`sinergia/1`)

Esta documentação consolida **todos os campos trocados entre o Orquestrador (A0) e o Agente 1 — Recepção e Processamento (A1)**, considerando a evolução conjunta das branches do repositório:

| Branch | Escopo no A1 |
| :--- | :--- |
| `main` | Contrato base `sinergia/1` com as 4 ações (`a1.conversar`, `a1.processar_documento`, `a1.confirmar`, `a1.registrar_baixa_fisica`). |
| `origin/feat/a1-recepcao` | Alinhamento ao Guia A1 v0.7: `tipo_documento`, `periodo.dias`, `campos` (`CampoMetadado`), `revisao_colaborador` (`QuadroRevisaoAtestado`), `prazos_legais`, `contexto.id_empresa`, `saidas[].sensivel`, aliases em `a1.registrar_baixa_fisica` e código de erro `NAO_AUTORIZADO`. |
| `origin/feat/api-cid` | Evolução sobre `feat/a1-recepcao` com validação de CID-10/CID-11 (banco + API WHO): `validacao_cid` (`RetornoValidacaoCidFormulario`), status `4A`/`4B` e headers HTTP `X-Sinergia-Cid-*` em `POST /executar`. |

Ponto de entrada único do A1: `executar(tarefa) -> resultado` (e `POST /executar` em `api.py` nas branches `feat/a1-recepcao` e `feat/api-cid`).

---

## 1. Envelope de Entrada: A0 → A1 (`TarefaA1`)

Todo chamado do A0 para o A1 usa o envelope JSON `TarefaA1` (`src/sinergia/agentes/a1_recepcao/schemas.py`).

### 1.1 Campos de Raiz do Envelope `TarefaA1`

| Campo | Tipo | Obrigatório | Valor Fixo / Possibilidades | Branch |
| :--- | :--- | :---: | :--- | :--- |
| `protocolo` | `Literal["sinergia/1"]` | Não (padrão) | **`"sinergia/1"`** (único valor aceito) | Todas |
| `id_mensagem` | `str` | **Sim** | Identificador único da mensagem (usado para **idempotência** no A1) | Todas |
| `tipo` | `Literal["TAREFA"]` | Não (padrão) | **`"TAREFA"`** (único valor aceito) | Todas |
| `acao` | `AcaoA1` | **Sim** | **`"a1.conversar"`** \| **`"a1.processar_documento"`** \| **`"a1.confirmar"`** \| **`"a1.registrar_baixa_fisica"`** | Todas |
| `origem` | `Literal["A0"]` | Não (padrão) | **`"A0"`** (único valor aceito) | Todas |
| `destino` | `Literal["A1"]` | Não (padrão) | **`"A1"`** (único valor aceito) | Todas |
| `correlacao` | `CorrelacaoEnvelope` | **Sim** | Objeto de correlação (ver §1.2) | Todas |
| `contexto` | `ContextoTarefa` | **Sim** | Objeto de contexto autenticado (ver §1.3) | Todas |
| `registro_inicial` | `RegistroInicialCaso \| None` | Não (`None`) | Dados cadastrais e iniciais do caso (ver §1.4) | Todas |
| `payload` | `dict[str, Any]` | Não (`{}`) | Estrutura específica conforme `acao` (ver §2) | Todas |

---

### 1.2 Bloco `correlacao` (`CorrelacaoEnvelope`)

| Campo | Tipo | Obrigatório | Descrição / Possibilidades |
| :--- | :--- | :---: | :--- |
| `id_caso` | `int \| None` | Não (`None`) | ID do caso de afastamento no A0 |
| `thread_id` | `str \| None` | Não (`None`) | Identificador da thread de conversa (ex.: `"chat-42-105"`) |
| `id_tarefa` | `str` | **Sim** | Identificador único da tarefa |

---

### 1.3 Bloco `contexto` (`ContextoTarefa`)

Preenchido pelo A0 a partir da sessão autenticada do usuário.

| Campo | Tipo | Obrigatório | Valor Fixo / Possibilidades | Branch |
| :--- | :--- | :---: | :--- | :--- |
| `id_colaborador` | `int` | **Sim** | ID do colaborador no banco (`cadastro.colaborador`) | Todas |
| `id_empresa` | `int \| None` | Não (`None`) | Identificador da empresa | `feat/a1-recepcao`, `feat/api-cid` |
| `perfil` | `str` | Não (`"colaborador"`) | Valores documentados: **`"colaborador"`** (padrão), **`"rh"`**, **`"gestor"`**, **`"tst"`**, **`"auditor"`**, **`"admin"`**. *(No banco `cadastro.usuario`: `'COLABORADOR'`, `'GESTOR'`, `'RH'`, `'TEC_SEG_TRABALHO'`, `'AUDITOR'`, `'ADMIN'`).*<br>⚠️ Em `a1.registrar_baixa_fisica`, apenas **`"rh"`** e **`"admin"`** (case-insensitive) são autorizados em `feat/a1-recepcao` e `feat/api-cid`. | Todas |
| `canal` | `str` | Não (`"chat"`) | Valores documentados: **`"chat"`** (padrão), **`"e-mail"`**, **`"mensagem"`** | Todas |
| `data_hora` | `datetime \| str` | **Sim** | Timestamp ISO 8601 da requisição | Todas |

---

### 1.4 Bloco `registro_inicial` (`RegistroInicialCaso | None`)

Dados cadastrais e de abertura do caso enviados pelo A0 (usados pelo A1 para saudação, fallback de UF/município e detecção de divergências).

| Campo | Tipo | Obrigatório | Valor Fixo / Possibilidades |
| :--- | :--- | :---: | :--- |
| `id_caso` | `int` | **Sim** | ID do caso |
| `thread_id` | `str` | **Sim** | ID da conversa |
| `aberto_em` | `datetime \| str` | **Sim** | Data/hora ISO 8601 de abertura do caso |
| `canal` | `str` | Não (`"chat"`) | **`"chat"`**, **`"e-mail"`**, **`"mensagem"`** |
| `id_colaborador` | `int` | **Sim** | ID do colaborador |
| `nome` | `str` | **Sim** | Nome cadastrado (comparado com `nome_no_documento`) |
| `matricula` | `str` | **Sim** | Matrícula do colaborador |
| `id_area` | `int` | **Sim** | ID da área organizacional |
| `id_setor` | `int` | **Sim** | ID do setor |
| `id_cargo` | `int` | **Sim** | ID do cargo |
| `jornada_inicio` | `str` | **Sim** | Horário início da jornada (ex.: `"07:00"`) |
| `jornada_fim` | `str` | **Sim** | Horário fim da jornada (ex.: `"16:00"`) |
| `municipio` | `str` | **Sim** | Município cadastral |
| `uf` | `str` | **Sim** | Sigla da UF cadastral (27 UFs: `AC`, `AL`, `AP`, `AM`, `BA`, `CE`, `DF`, `ES`, `GO`, `MA`, `MT`, `MS`, `MG`, `PA`, `PB`, `PR`, `PE`, `PI`, `RJ`, `RN`, `RO`, `RR`, `RS`, `SC`, `SP`, `SE`, `TO`) |
| `tipo_solicitacao` | `str` | Não (`"atestado_medico"`) | Valores previstos: **`"atestado_medico"`** (padrão), **`"declaracao_comparecimento"`**, **`"outro"`** |
| `inicio_informado` | `date \| None` | Não (`None`) | Data de início informada pelo colaborador (`YYYY-MM-DD`) |
| `dias_informados` | `int \| None` | Não (`None`) | Quantidade de dias informada pelo colaborador |
| `tem_documento` | `bool` | Não (`False`) | **`true`** \| **`false`** (indica se já há documento anexado) |

---

## 2. Payloads por Ação (`payload` de Entrada e Saída)

### 2.1 Ação `a1.conversar`

#### Entrada (`PayloadConversarTarefa`: A0 → A1)
| Campo | Tipo | Obrigatório | Descrição / Possibilidades |
| :--- | :--- | :---: | :--- |
| `texto` | `str` | **Sim** | Mensagem enviada pelo colaborador no chat |
| `historico_resumo` | `str \| None` | Não (`None`) | Resumo da conversa mantido pelo A0 |

#### Saída (`PayloadConversarResultado`: A1 → A0)
| Campo | Tipo | Obrigatório | Descrição / Possibilidades |
| :--- | :--- | :---: | :--- |
| `faltando` | `list[str]` | Não (`[]`) | Itens faltantes para prosseguir. Valor fixo forçado pelo A1 quando `registro_inicial` está ausente ou `tem_documento == false`: contém **`"arquivo"`** (ex.: `["arquivo"]` ou `[]`). |

---

### 2.2 Ação `a1.processar_documento`

#### Entrada (`PayloadProcessarDocumentoTarefa`: A0 → A1)
| Campo | Tipo | Obrigatório | Valor Fixo / Possibilidades |
| :--- | :--- | :---: | :--- |
| `arquivo_uri` | `str` | **Sim** | Caminho local ou URI `file://` no armazenamento privado |
| `mime` | `str \| None` | Não (`None`) | Valores suportados pelo OCR: **`"image/png"`**, **`"image/jpeg"`**, **`"application/pdf"`** |
| `sha256` | `str \| None` | Não (`None`) | Hash SHA-256 hexadecimal do arquivo para conferência de integridade |

#### Saída (`PayloadProcessarDocumentoResultado`: A1 → A0)
| Campo | Tipo | Obrigatório | Descrição | Branch |
| :--- | :--- | :---: | :--- | :--- |
| `atestado_extraido` | `AtestadoExtraido` | **Sim** | Dados estruturados extraídos do documento (ver §2.2.1) | Todas |
| `divergencias` | `list[DivergenciaCampo]` | Não (`[]`) | Divergências entre o documento e `registro_inicial` (ver §2.2.2) | Todas |
| `revisao_colaborador` | `QuadroRevisaoAtestado \| None` | Não (`None`) | Espelho completo de revisão para o frontend/colaborador (ver §2.2.3) | `feat/a1-recepcao`, `feat/api-cid` |

#### 2.2.1 Estrutura `AtestadoExtraido` (usada na saída de `a1.processar_documento` e na entrada de `a1.confirmar`)

| Campo | Tipo | Valor Fixo / Possibilidades | Branch |
| :--- | :--- | :--- | :--- |
| `tipo_documento` | `TipoDocumentoAfastamento` | **`"atestado_medico"`** (padrão) \| **`"declaracao_comparecimento"`** \| **`"outro"`** | `feat/a1-recepcao`, `feat/api-cid` |
| `legibilidade` | `LegibilidadeDocumento` | **`"ok"`** (padrão) \| **`"ilegivel"`** | Todas |
| `nome_no_documento` | `str \| None` | Nome do paciente extraído ou `null` | Todas |
| `periodo.inicio` | `date \| None` | Data ISO `YYYY-MM-DD` ou `null` | Todas |
| `periodo.fim` | `date \| None` | Data ISO `YYYY-MM-DD` ou `null` | Todas |
| `periodo.dias` | `int \| None` | Calculado automaticamente: `(fim - inicio).days + 1` quando `fim >= inicio` | `feat/a1-recepcao`, `feat/api-cid` |
| `data_emissao` | `date \| None` | Data ISO `YYYY-MM-DD` ou `null` | Todas |
| `profissional.conselho` | `str \| None` | Normalizado em maiúsculas. Aceitos por padrão: **`"CRM"`**, **`"CRO"`**, **`"CRP"`** (ou `null`) | Todas |
| `profissional.numero` | `str \| None` | Número do registro no conselho ou `null` | Todas |
| `profissional.uf` | `str \| None` | Sigla UF em maiúsculas: uma das **27 UFs do Brasil** (`AC`..`TO`) ou `null` | Todas |
| `profissional.nome` | `str \| None` | Nome do profissional emissor ou `null` | Todas |
| `cid` | `str \| None` | Código CID-10 (ex.: `M54.5`) ou CID-11 (ex.: `ME84.2`) em maiúsculas, ou `null` (sempre `null` se `POLITICA_EXTRAIR_CID=false`) | Todas (`feat/api-cid` adiciona CID-11) |
| `municipio` | `str \| None` | Nome do município de emissão ou `null` | Todas |
| `campos` | `dict[str, CampoMetadado]` | Mapa por chave canônica contendo `confianca` (`0.0..1.0 \| None`), `origem` (**`"IA"`** \| **`"MANUAL"`**), `vazio_por_baixa_confianca` (`bool`) | `feat/a1-recepcao`, `feat/api-cid` |
| `confianca_campos` | `dict[str, float] \| None` | Mapa de confiança `0.0..1.0` por campo (excluído na serialização quando `None`) | Todas |

#### 2.2.2 Estrutura `DivergenciaCampo`

| Campo | Tipo | Valor Fixo / Possibilidades | Branch |
| :--- | :--- | :--- | :--- |
| `campo` | `str` | **`"dias"`** \| **`"inicio"`** \| **`"nome"`** \| **`"tipo_documento"`** *(último apenas em `feat/a1-recepcao` e `feat/api-cid`)* | Todas / `feat/a1-recepcao`+ |
| `no_documento` | `Any` | Valor lido no documento | Todas |
| `informado` | `Any` | Valor informado no `registro_inicial` | Todas |

#### 2.2.3 Estrutura `QuadroRevisaoAtestado` (`revisao_colaborador` — `feat/a1-recepcao` e `feat/api-cid`)

| Campo | Tipo | Valor Fixo / Possibilidades | Branch |
| :--- | :--- | :--- | :--- |
| `titulo` | `str` | Cabeçalho curto da revisão | `feat/a1-recepcao`, `feat/api-cid` |
| `instrucao_colaborador` | `str` | Orientação objetiva ao colaborador | `feat/a1-recepcao`, `feat/api-cid` |
| `legibilidade` | `LegibilidadeDocumento` | **`"ok"`** \| **`"ilegivel"`** | `feat/a1-recepcao`, `feat/api-cid` |
| `resumo_markdown` | `str` | Resumo em Markdown dos dados lidos | `feat/a1-recepcao`, `feat/api-cid` |
| `itens` | `list[ItemRevisaoCampo]` | Lista ordenada de campos (`campo`, `rotulo`, `valor_lido`, `valor_exibicao`, `valor_informado_antes`, `confianca`, `status`, `editavel`, `obrigatorio`).<br>Valores fixos de `status`: **`"lido_ok"`** \| **`"divergente"`** \| **`"baixa_confianca"`** \| **`"nao_identificado"`** | `feat/a1-recepcao`, `feat/api-cid` |
| `permite_confirmar_direto` | `bool` | **`true`** \| **`false`** | `feat/a1-recepcao`, `feat/api-cid` |
| `permite_editar` | `bool` | **`true`** \| **`false`** | `feat/a1-recepcao`, `feat/api-cid` |
| `requer_novo_arquivo` | `bool` | **`true`** \| **`false`** | `feat/a1-recepcao`, `feat/api-cid` |
| `validacao_cid` | `RetornoValidacaoCidFormulario \| None` | Ver §2.2.4 (excluído se `None`) | `feat/api-cid` |

#### 2.2.4 Estrutura `RetornoValidacaoCidFormulario` (`validacao_cid` — `feat/api-cid`)

Presente em `revisao_colaborador.validacao_cid` (quando há CID) e nos payloads de `a1.confirmar`.

| Campo | Tipo | Valor Fixo / Possibilidades |
| :--- | :--- | :--- |
| `codigo_cid` | `str` | Código CID normalizado |
| `status_validacao` | `StatusValidacaoCid` | **`"CID Validada / Correta"`** *(fluxo 4A)* \| **`"CID Não Encontrada / Inválida"`** *(fluxo 4B)* |
| `cid_valida` | `bool` | **`true`** (4A) \| **`false`** (4B) |
| `nome_doenca` | `str \| None` | Nome da doença retornado do catálogo/WHO |
| `descricao_oficial` | `str \| None` | Descrição oficial do CID |
| `bloqueia_aprovacao_automatica` | `bool` | **`false`** (4A) \| **`true`** (4B) |
| `requer_revisao_humana` | `bool` | **`false`** (4A) \| **`true`** (4B) |
| `mensagem_tratamento` | `str \| None` | Orientação de correção no fluxo 4B (`null` no 4A) |
| `origem_preenchimento` | `OrigemPreenchimentoFormulario` | **`"A1_RECEPCAO"`** \| **`"MANUAL"`** |
| `validado_em` | `datetime \| str` | Timestamp ISO 8601 da validação |
| `versao_tabela_cid` | `str` | Ex.: `"CID-11 (<release>)"` ou `"CID-10 (DATASUS)"` |

---

### 2.3 Ação `a1.confirmar`

#### Entrada (`PayloadConfirmarTarefa`: A0 → A1)
| Campo | Tipo | Obrigatório | Descrição |
| :--- | :--- | :---: | :--- |
| `atestado_confirmado` | `AtestadoExtraido` | **Sim** | Campos confirmados ou corrigidos pelo colaborador (aceita objeto parcial; o A1 mescla com a extração pendente) |
| `campos_corrigidos` | `list[str]` | Não (`[]`) | Lista com os nomes dos campos alterados manualmente pelo colaborador (se não vazia, `origem` vira `"MANUAL"`; se vazia, `"IA"`) |

#### Saída Válida (`PayloadConfirmarValidoResultado`: A1 → A0)
| Campo | Tipo | Valor Fixo / Possibilidades | Branch |
| :--- | :--- | :--- | :--- |
| `id_atestado` | `int` | ID do atestado confirmado no banco | Todas |
| `status_atestado` | `Literal["CONFIRMADO"]` | **`"CONFIRMADO"`** (único valor) | Todas |
| `origem` | `OrigemDadosAtestado` | **`"IA"`** \| **`"MANUAL"`** | Todas |
| `prazo_entrega_fisica` | `date` | Data limite (`YYYY-MM-DD`): 2 dias úteis após o retorno ao trabalho | Todas |
| `prazos_legais` | `list[str]` | Lista contendo zero ou mais de: **`"inss_16_dias"`** (> 15 dias ou > 15 dias acumulados em 60d), **`"exame_retorno"`** (>= 30 dias, NR-07) | `feat/a1-recepcao`, `feat/api-cid` |
| `validacao_cid` | `RetornoValidacaoCidFormulario \| None` | Objeto `4A` quando aplicável (excluído se `None`) | `feat/api-cid` |

#### Saída Inválida (`PayloadConfirmarInvalidoResultado`: A1 → A0)
| Campo | Tipo | Valor Fixo / Possibilidades | Branch |
| :--- | :--- | :--- | :--- |
| `motivo` | `str` | Strings fixas produzidas por `validador.py`:<br>- `"período de afastamento incompleto"`<br>- `"data de fim anterior à de início"`<br>- `"data de emissão posterior ao fim do afastamento"`<br>- `"colaborador inativo no período do afastamento"`<br>- `"dados do profissional de saúde inválidos"`<br>- `"código CID inválido"`<br>- `"código CID não encontrado na tabela oficial CID"` *(em `feat/api-cid`)* | Todas |
| `validacao_cid` | `RetornoValidacaoCidFormulario \| None` | Objeto `4B` quando `codigo_evento == "cid_invalido"` (excluído se `None`) | `feat/api-cid` |

---

### 2.4 Ação `a1.registrar_baixa_fisica`

#### Entrada (`PayloadBaixaFisicaTarefa`: A0 → A1)
| Campo | Tipo | Obrigatório | Aliases Aceitos (`feat/a1-recepcao`, `feat/api-cid`) | Descrição |
| :--- | :--- | :---: | :--- | :--- |
| `id_atestado` | `int` | **Sim** | — | ID do atestado já confirmado |
| `recebido_fisico_por` | `str \| int` | **Sim** | `recebido_por` | ID ou login do usuário de RH que recebeu a via física |
| `recebido_fisico_em` | `datetime \| str` | **Sim** | `data_hora` | Data/hora ISO 8601 do recebimento |

#### Saída (`PayloadBaixaFisicaResultado`: A1 → A0)
| Campo | Tipo | Descrição | Branch |
| :--- | :--- | :--- | :--- |
| `id_atestado` | `int` | ID do atestado | Todas |
| `recebido_fisico_por` | `str \| int` | Identificador de quem recebeu | Todas |
| `recebido_fisico_em` | `datetime \| str` | Timestamp ISO 8601 do recebimento | Todas |
| `recebido_por` | `str \| int \| None` | Espelho automático de `recebido_fisico_por` | `feat/a1-recepcao`, `feat/api-cid` |
| `data_hora` | `datetime \| str \| None` | Espelho automático de `recebido_fisico_em` | `feat/a1-recepcao`, `feat/api-cid` |

---

## 3. Envelope de Saída: A1 → A0 (`ResultadoA1`)

### 3.1 Campos de Raiz do Envelope `ResultadoA1`

| Campo | Tipo | Valor Fixo / Possibilidades |
| :--- | :--- | :--- |
| `protocolo` | `Literal["sinergia/1"]` | **`"sinergia/1"`** (fixo) |
| `id_mensagem` | `str` | UUID v4 único gerado pelo A1 |
| `tipo` | `Literal["RESULTADO"]` | **`"RESULTADO"`** (fixo) |
| `acao` | `AcaoA1` | Espelha `TarefaA1.acao`: **`"a1.conversar"`** \| **`"a1.processar_documento"`** \| **`"a1.confirmar"`** \| **`"a1.registrar_baixa_fisica"`** |
| `origem` | `Literal["A1"]` | **`"A1"`** (fixo) |
| `destino` | `Literal["A0"]` | **`"A0"`** (fixo) |
| `em_resposta_a` | `str` | Espelha `TarefaA1.id_mensagem` |
| `correlacao` | `CorrelacaoEnvelope` | Espelha `TarefaA1.correlacao` |
| `status` | `StatusEnvelopeResultado` | **`"OK"`** \| **`"PRECISA_HUMANO"`** \| **`"ERRO"`** |
| `estado_proposto` | `EstadoCasoAfastamento \| None` | Tipo completo no schema: **`"NOVO"`** \| **`"RECEBIDO"`** \| **`"VALIDADO"`** \| **`"SEM_PENDENCIAS"`** \| **`"DIVERGENCIA"`** \| **`"ESCALADO"`** \| **`"EM_ACOMPANHAMENTO"`** \| **`"ENCERRADO"`** \| `None`.<br>Valores efetivamente retornados pelo A1:<br>- `a1.conversar`: **`"NOVO"`**<br>- `a1.processar_documento` (ilegível): **`"NOVO"`**<br>- `a1.processar_documento` (legível/duplicado): **`"RECEBIDO"`**<br>- `a1.confirmar` (válido): **`"VALIDADO"`**<br>- `a1.confirmar` (inválido): **`"NOVO"`**<br>- `a1.registrar_baixa_fisica`: **`null`**<br>- Quando `status == "ERRO"`: **`null`** |
| `payload` | `dict[str, Any]` | Payload conforme a `acao` (ver §2), ou `{}` quando `status == "ERRO"` |
| `saidas` | `list[SaidaMensagem]` | Mensagens para o A0 entregar (ver §3.2) |
| `eventos` | `list[EventoEmitido]` | Eventos de domínio emitidos pelo A1 (ver §3.3) |
| `decisao` | `DecisaoAgente \| None` | Bloco de auditoria para `orquestracao.execucao_agente` (ver §3.4) |
| `erro` | `ErroAgente \| None` | Obrigatório quando `status == "ERRO"`, omitido caso contrário (ver §3.5) |

---

### 3.2 Bloco `saidas[]` (`SaidaMensagem`)

| Campo | Tipo | Valor Fixo / Possibilidades | Branch |
| :--- | :--- | :--- | :--- |
| `tipo` | `Literal["mensagem", "lembrete", "alerta"]` | **`"mensagem"`** \| **`"lembrete"`** \| **`"alerta"`** *(o A1 emite apenas **`"mensagem"`**)* | Todas |
| `para` | `DestinatarioSaida \| None` | `perfil` (`"colaborador"`, `"rh"`, etc.) e `id_colaborador` (`int \| None`). No caso de colaborador inativo em `a1.confirmar` (`feat/a1-recepcao`+), gera saída adicional com `para={"perfil": "rh"}`. | Todas |
| `nivel_detalhe` | `Literal["individual", "pseudonimizado", "agregado"] \| None` | **`"individual"`** \| **`"pseudonimizado"`** \| **`"agregado"`** \| `None` *(o A1 usa **`"individual"`** ou omite)* | Todas |
| `texto` | `str` | Texto da mensagem para o destinatário | Todas |
| `fontes` | `list[FonteCitada]` | Lista de `{base, titulo, versao}` (sempre `[]` no A1) | Todas |
| `agendar_para` | `datetime \| str \| None` | Data/hora de agendamento (sempre `None` no A1) | Todas |
| `sensivel` | `bool` | **`true`** \| **`false`** (padrão `false`; sinaliza dados sensíveis LGPD Art. 11) | `feat/a1-recepcao`, `feat/api-cid` |

---

### 3.3 Bloco `eventos[]` (`EventoEmitido`)

| `tipo` (Fixo) | Quando é emitido | Campos em `dados` |
| :--- | :--- | :--- |
| **`"atestado.extraido"`** | `a1.processar_documento` com documento legível e não duplicado | `id_caso` (se disponível) |
| **`"atestado.invalido"`** | `a1.confirmar` com falha de validação | `motivo`: **`"periodo_incompleto"`** \| **`"fim < inicio"`** \| **`"emissao_futura"`** \| **`"colaborador_inativo"`** \| **`"profissional_invalido"`** \| **`"cid_invalido"`**; `id_caso` (se disponível) |
| **`"atestado.registrado"`** | `a1.confirmar` válido e confirmado no banco | `id_atestado` (`int`), `dias` (`int`), `prazos_legais` (`list[str]` em `feat/a1-recepcao`+), `id_caso` (se disponível) |
| **`"atestado.baixa_registrada"`** | `a1.registrar_baixa_fisica` concluído | `id_atestado` (`int`) |

*(Nota: em `a1.conversar` e em `a1.processar_documento` ilegível ou duplicado, `eventos` retorna `[]`.)*

---

### 3.4 Bloco `decisao` (`DecisaoAgente`)

| Campo | Tipo | Descrição |
| :--- | :--- | :--- |
| `motivo` | `str` | Descrição curta e auditável da decisão tomada |
| `usou_llm` | `bool` | **`true`** (em `a1.conversar` e `a1.processar_documento` quando aciona LLM) \| **`false`** (atalho ilegível/duplicado, `a1.confirmar`, `a1.registrar_baixa_fisica` e erros) |
| `confianca` | `float \| None` | Score entre `0.0` e `1.0` (ou `None`) |
| `modelo` | `str \| None` | Identificador do modelo utilizado (ex.: `"openai/gpt-oss-120b"`, `"mock/sinergia-a1"`) ou `None` |

---

### 3.5 Bloco `erro` (`ErroAgente`)

Obrigatório sempre que `status == "ERRO"`.

| Campo | Tipo | Valor Fixo / Possibilidades | Branch |
| :--- | :--- | :--- | :--- |
| `codigo` | `str` | **`"PAYLOAD_INVALIDO"`** (`reprocessavel: false`) — erro de validação Pydantic do payload<br>**`"NAO_AUTORIZADO"`** (`reprocessavel: false`) — perfil sem permissão (ex.: baixa física fora de `rh`/`admin`)<br>**`"ERRO_VALIDACAO_A1"`** (`reprocessavel: false`) — `FileNotFoundError` ou `ValueError`<br>**`"ERRO_INTERNO_A1"`** (`reprocessavel: true`) — exceção inesperada | Todas (`NAO_AUTORIZADO` em `feat/a1-recepcao`+) |
| `mensagem` | `str` | Diagnóstico do erro (sanitizado em `feat/a1-recepcao`+) | Todas |
| `reprocessavel` | `bool` | **`true`** \| **`false`** | Todas |

---

## 4. Headers HTTP Adicionais na API do A1 (`feat/api-cid`)

No endpoint `POST /executar` (`src/sinergia/agentes/a1_recepcao/api.py` na branch `origin/feat/api-cid`), além do JSON `ResultadoA1`, o A1 pode retornar cabeçalhos HTTP de diagnóstico de CID:

- `X-Sinergia-Cid-Origem`
- `X-Sinergia-Cid-Codigo`
- `X-Sinergia-Cid-Nome-Doenca`
- `X-Sinergia-Cid-Descricao`
- `X-Sinergia-Cid-Capitulo`
- `X-Sinergia-Cid-Versao`
- `X-Sinergia-Cid-Valido` (`"true"` \| `"false"`)
- `X-Sinergia-Cid-Detalhe`
- `X-Sinergia-Cid-Status` (`"CID Validada / Correta"` \| `"CID Não Encontrada / Inválida"`)
- `X-Sinergia-Cid-Origem-Preenchimento` (`"A1_RECEPCAO"` \| `"MANUAL"`)
- `X-Sinergia-Cid-Validado-Em`
- `X-Sinergia-Cid-Versao-Tabela`
- `X-Sinergia-Cid-Bloqueia-Aprovacao` (`"true"` \| `"false"`)
