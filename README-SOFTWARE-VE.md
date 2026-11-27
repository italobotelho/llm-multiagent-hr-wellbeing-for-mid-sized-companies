# SinergIA 2 — Arquitetura de software por agente

O SinergIA 2 reúne quatro identidades lógicas. **A0** orquestra os fluxos, **A1-Sinergia** recebe e avalia atestados, **A2-Sinergia** orienta com base em fontes e **A3** simula acompanhamento e alertas. Os diagramas mostram onde cada decisão é tomada, quando um LLM participa e quais componentes sustentam a operação.

Para consultar redes Docker, portas e protocolos de transporte, veja a [arquitetura de comunicação](README-COMUNICACAO-V1.md).

## A0 — Orquestrador

O A0 recebe uma interação, identifica a intenção, consulta o catálogo de ações e decide o encaminhamento. O grafo do LangGraph conduz a conversa. O A0 aplica estados e eventos após a resposta dos agentes e pode abrir uma revisão humana ou iniciar outro despacho.

```mermaid
flowchart LR
    subgraph App["Aplicações e infraestrutura do A0"]
        Portal["Portal do colaborador e chat"]
        Login["Login, sessão, perfis e CSRF"]
        Admin["Administração: agentes, testes e tráfego"]
        RH["RH: fila, anexos, decisões e chat"]
        Agenda["APScheduler e tarefas agendadas"]
        API["FastAPI: rotas web e API dos agentes"]
        DB[("PostgreSQL: casos, conversas, tráfego e checkpoints")]
        Entrega["Notificações no painel e por SMTP"]
    end
    subgraph Core["Lógica do orquestrador"]
        Classif["Classificação por regras e assunto"]
        Grafo["LangGraph: encaminhamento e conversa"]
        Eventos["Máquina de estados e reações a eventos"]
        LLM["Cliente LLM: classificação e exceções"]
    end
    Groq["Groq, se configurado"]
    Agentes["A1, A2 e A3 por sinergia/1"]
    Portal --> Login --> API
    Admin --> API
    RH --> API
    API --> Classif --> Grafo
    Classif -. casos sem regra suficiente .-> LLM
    Eventos -. justificativas de exceção .-> LLM
    LLM -.-> Groq
    Grafo <-->|"TAREFA e RESULTADO"| Agentes
    Grafo --> Eventos
    Agenda --> Eventos
    API --> DB
    Grafo --> DB
    Eventos --> DB
    Eventos --> Entrega
```

- **Decisão e LLM.** Anexos, botões e regras de intenção podem definir o destino diretamente. Conforme a configuração, o LLM auxilia na classificação de assuntos ou da intenção no chat do RH, na formulação de cumprimentos e na redação de justificativas de exceção. O catálogo e a máquina de estados determinam as ações e transições permitidas.
- **Aplicação de apoio.** Login, permissões, tela administrativa, fila do RH, auditoria, entrega e armazenamento de anexos são serviços do portal. O clique do RH representa uma decisão humana. O A0 encaminha essa decisão ao A1 e consolida o resultado no caso. Uma tarefa do painel marcada como teste aparece no tráfego sem ser aplicada a um caso.
- **Dados e saídas.** PostgreSQL sustenta casos, conversas, checkpoints e configurações. O volume de arquivos guarda os originais. APScheduler dispara rotinas, e o subsistema de entrega publica notificações e envia e-mail quando aplicável.

Referências [roteamento](servicos/a0/roteamento/classificar.py) · [grafo de conversa](servicos/a0/grafo/conversa.py) · [cliente LLM](servicos/a0/llm.py) · [processador de casos](servicos/a0/casos/processador.py) · [programação de tarefas](servicos/a0/agendador/jobs.py).

## A1-Sinergia — Recepção de atestados

O A1 conversa sobre o envio, avalia o documento, registra a confirmação ou o formulário e aplica a decisão do RH e a baixa física. Na integração, o A0 guarda o original e o A1 grava o registro de atestado que corresponde ao caso.

```mermaid
flowchart LR
    subgraph App["Aplicações e infraestrutura do A1"]
        API["API integrada: tarefas, cadastro e sinal ao A0"]
        Console["Painel Streamlit independente"]
        Autonoma["API autônoma: POST /executar"]
        Anexo["Download autorizado do original no A0"]
        DB[("PostgreSQL: afastamento, vínculo e resultados")]
        Mem[("Memória de teste do painel")]
        PortalRH["Fila e visualização do original no A0"]
    end
    subgraph Core["Lógica do A1-Sinergia"]
        OCR["OCR de imagem ou leitura de PDF"]
        Extrator["Conversa e extração estruturada"]
        LLM["MockLLM determinístico ou cliente Groq"]
        Regras["Validação de campos e divergências"]
        Registro["Confirmação, formulário, decisão do RH e baixa"]
    end
    PortalRH <-->|"via orquestração do A0"| API
    API --> Anexo --> OCR --> Extrator
    API --> Extrator
    Extrator -.-> LLM
    Extrator --> Regras --> Registro
    API --> Registro --> DB
    Console --> Extrator
    Console --> Mem
    Autonoma --> Extrator
```

- **Decisão e LLM.** A leitura de imagem ou PDF fornece o texto. A extração estrutura os campos do atestado. A configuração padrão do Compose usa interpretação determinística local. Groq é uma opção de configuração. Regras de domínio verificam datas, período, referências e divergências. A revisão humana é encaminhada pela resposta ao A0.
- **Integração e dados.** A API integrada recebe a tarefa do A0. Na avaliação de anexos, baixa uma cópia temporária e verifica o SHA-256. O adaptador de registro usa o esquema `afastamento` do SinergIA 2 e grava o resultado das operações de escrita na mesma transação do atestado. O RH usa o portal do A0 para abrir o original e decidir.
- **Operação independente.** O painel local em `localhost:8101` executa o agente em memória por padrão. A API autônoma `/executar`, quando iniciada separadamente, usa o serviço e os repositórios do pacote standalone, com seu esquema próprio para PostgreSQL. O painel local e o A0 têm sessões e persistências próprias.

Referências [código e guia do A1-Sinergia](agentes_sim/agente_sim/modelos/A1-sinergia/) · [migração de integração](db/migracoes/0008_a1_integracao.sql) · [rotas de RH do A0](servicos/a0/web/rh_fila.py).

## A2-Sinergia — Orientação com fontes

O A2 interpreta a pergunta e o contexto recebidos do A0, consulta sua base documental e compõe uma resposta com fontes. O console local é outra interface para o pacote do A2.

```mermaid
flowchart LR
    subgraph App["Aplicações e infraestrutura do A2"]
        API["FastAPI: integração com o A0"]
        Console["Console web local"]
        Cache[("SQLite: cadastro e respostas do adaptador")]
        Docs["PDFs e catálogo de fontes"]
        Indice[("Índice RAG local ou pgvector configurado")]
    end
    subgraph Core["Lógica do A2-Sinergia"]
        Entrada["Validação de entrada e regras de proteção"]
        RAG["Recuperação de trechos por relevância"]
        Resposta["Geração com Groq ou resposta extrativa"]
        Saida["Validação da saída e fontes citadas"]
    end
    A0["A0"] <-->|"sinergia/1"| API
    API --> Cache
    API --> Entrada
    Console --> Entrada
    Docs -->|"ingestão e embeddings"| Indice
    Entrada --> RAG
    RAG <-->|"consulta"| Indice
    RAG --> Resposta --> Saida
    Saida --> API
    Saida --> Console
```

- **Decisão e LLM.** A recuperação de informação e a geração de texto cumprem funções diferentes. O RAG consulta o índice e seleciona os trechos. Com Groq configurado, o LLM redige a resposta a partir do contexto recuperado. Sem a chave, o A2 pode responder de forma extrativa, usando os trechos. As validações de entrada e saída tratam escopo e conteúdo.
- **Aplicação de apoio.** A API cuida de cadastro, autenticação, contrato e armazenamento de respostas recentes. O console web tem sessão local. O índice, as bases e o cache de embeddings sustentam a recuperação.
- **Escopo da integração.** O cartão do A2 anuncia `a2.responder`. Lembretes e recomendações aparecem no catálogo compartilhado e permanecem pendentes no agente integrado. O pacote autônomo contém rotinas adicionais, conforme seus próprios pontos de entrada.

Referências [código do A2](agentes_sim/agente_sim/modelos/A2-sinergia/src/agente_a2/) · [guia do A2 e da ingestão](agentes_sim/agente_sim/modelos/A2-sinergia/README.md) · [catálogo compartilhado](pacotes/sinergia_contratos/catalogo.py).

## A3 — Acompanhamento e alertas simulados

O A3 representa acompanhamento, verificação de casos, alertas e consultas do RH. A implementação ativa usa o servidor do simulador e modelos JSON de resposta.

```mermaid
flowchart LR
    subgraph App["Aplicações e infraestrutura do A3"]
        API["FastAPI: tarefas, cadastro e callback"]
        Console["Console do simulador: modo e variantes"]
        Store[("Armazém local de tarefas do simulador")]
        A0["A0: chat RH, agendador, casos e entregas"]
    end
    subgraph Core["Lógica ativa do A3 simulado"]
        Var["Escolha de variante por ação e parâmetros"]
        Modelo["Modelos JSON de acompanhamento e alertas"]
        Resultado["Montagem e validação do RESULTADO"]
        SemLLM["Execução determinística sem LLM"]
    end
    A0 <-->|"sinergia/1"| API
    Console --> API
    API --> Store
    API --> Var
    Var --> Modelo --> Resultado
    SemLLM --- Var
    Resultado --> API
```

- **Decisão.** O simulador escolhe uma variante predefinida ou configurada pelo operador e monta uma resposta de acordo com o contrato. Em modo automático, pode responder na hora. Em modo manual, aceita a tarefa e envia o resultado posteriormente. O A3 ativo não chama um LLM nem consulta diretamente o PostgreSQL do núcleo.
- **Aplicação de apoio.** A API controla a troca de mensagens, e o console exibe o tráfego e permite selecionar variantes. O armazém local registra as tarefas do simulador. No portal, o A0 classifica consultas do chat do RH, agenda rotinas, aplica resultados e encaminha notificações.
- **Contrato e estágio de implementação.** A verificação de ponto e a consulta de dados descrevem o propósito das ações. Na execução atual, os resultados vêm das variantes do simulador.

Referências [servidor do simulador](agentes_sim/agente_sim/servidor.py) · [seleção e montagem de resultados](agentes_sim/agente_sim/modelos.py) · [modelos do A3](agentes_sim/agente_sim/modelos/A3/) · [chat do RH no A0](servicos/a0/chat_rh/servico.py).

## Componentes compartilhados

| Componente | Responsabilidade |
| --- | --- |
| `sinergia_contratos` | Define o envelope `sinergia/1`, catálogo, ações, correlação, resultados e eventos. |
| Autenticação do portal | Identifica a pessoa e autoriza acesso conforme o perfil. Os agentes integrados usam o protocolo de cadastro e token do A0. |
| PostgreSQL | Guarda dados operacionais sob os papéis de cada serviço. A1 grava atestados. A0 mantém os casos, estados, mensagens e trilhas de auditoria do portal. |
| Operação humana | Administração aprova e testa integrações. RH abre documentos, revisa divergências, decide e acompanha casos no portal. |
| Infraestrutura | Docker Compose executa os serviços. Servidores web, volumes, banco e SMTP viabilizam o funcionamento de cada aplicação. |

**Exemplo de fluxo.** Uma imagem chega pelo portal. O A0 autentica a pessoa, armazena o original e chama o A1. O A1 avalia o documento e o fluxo segue para confirmação ou revisão humana. O RH abre o original e decide no A0. O A1 aplica a decisão ao registro. Conforme o resultado e o evento, o A0 aciona o A3.

Referências [envelope e validação](pacotes/sinergia_contratos/envelope.py) · [permissões do banco](db/permissoes.sql) · [protocolo dos agentes](docs/estudo/PROTOCOLO_AGENTES.md).
