# Arquitetura

```mermaid
flowchart LR
  subgraph Pessoas
    F[Funcionário]
    RH[RH]
    G[Gestor · TST · Auditor]
    AD[Admin]
  end
  subgraph Nucleo["Núcleo (docker-compose.yml)"]
    A0[a0 :8000<br/>FastAPI + HTMX + LangGraph + agendador]
    DB[(db :5432<br/>PostgreSQL 16)]
    MP[mailpit :8025]
  end
  subgraph Agentes["Agentes integrados e simulador (agentes_sim/)"]
    A1[a1-sinergia :8101 expose]
    A2[a2-sinergia :8102 expose]
    A3[agente-a3 :8103 simulado]
  end
  subgraph LocalA2["Armazenamento local A2"]
    IDX[(Índice 384d + SQLite)]
  end
  F & RH & G & AD -- navegador --> A0
  A0 -- SQL --> DB
  A1 -- a1_recepcao --> DB
  A2 -- a2_bem_estar --> DB
  A2 -- local --> IDX
  A0 -- SMTP --> MP
  A0 -- "POST /tarefas" --> A1 & A2 & A3
  A1 & A2 & A3 -- "cadastro, sinal, POST /agentes/resultados" --> A0
  A0 & A1 & A2 -. LLM opcional .-> GROQ{{Groq}}
```

## Contêineres

| Projeto | Serviço | Imagem | Porta | Função |
|---|---|---|---|---|
| `sinergia2` | `db` | postgres:16 | `127.0.0.1:5432` | banco `sinergia` |
| | `db-init` | sinergia2-app | — | papéis, migrações, permissões, dados fictícios (roda e sai) |
| | `a0` | sinergia2-app | `8000` (publicada) | API, frontend, grafo (11 nós), agendador (7 jobs), entrega |
| | `mailpit` | axllent/mailpit | `8025`, `1025` (publicadas) | e-mail de teste |
| | `adminer` | adminer | `8080` (publicada) | ver o banco |
| `sinergia2-agentes` | `a1-sinergia` | `sinergia2-a1` | `8101` (`expose`) | recepção e validação de atestados (`A1_MODO_LLM=mock`, `POLITICA_CID=nao_extrair`) |
| | `a2-sinergia` | `sinergia2-a2` | `8102` (`expose`) | orientação via RAG (190 Q&As, pré-carregamento MiniLM no startup, `/saude` 503 até pronto, `DATABASE_URL` via `a2_bem_estar`, `RAG_EXIGIR_APROVACAO=1`, F6/F7 expostas em `/cartao`) |
| | `agente-a3` | `sinergia2-agente-sim` | `8103` (publicada) | simulador JSON determinístico de acompanhamento e chat RH |
| | Perfis opcionais | `console-a1` / `console-a2` / `retorno-a1` / `retorno-a2` | `127.0.0.1:8101` / `8112` (`network_mode: host` Linux) / `8101` / `8102` | consoles locais de depuração e simuladores de retorno |
| `sinergia2-obs` *(opcional)* | `langfuse-*`, `prometheus`, `grafana`, `cadvisor` | `observabilidade/docker-compose.yml` | `127.0.0.1:3000`, `3001`, `9090` | traces OTel/Langfuse, métricas `/metrics` (`:9464`) e dashboards |

Rede `sinergia2-rede` criada pelo núcleo; os agentes (e opcionalmente `langfuse-web` e `prometheus`) entram como rede externa. Volumes: `pg_dados`, `arquivos`, `backups`, `agentes_sim_dados`, `a1_cadastro`, `a2_*`. Todos com `TZ=America/Sao_Paulo` e healthcheck.

## Princípios

- **O A0 é o único que fala com pessoas e agentes**; os agentes escrevem as mensagens, o A0 entrega (painel/e-mail).
- **Regras primeiro, LLM só para critério** (classificar assunto, pergunta do RH, exceções).
- **Regras como dados**: máquina de estados (`casos/estados.py`) e evento → ações (`casos/eventos.py`).
- **Cada serviço com o seu papel de banco** (matriz em `BANCO.md`): `a1_recepcao` (A1) e `a2_bem_estar` (A2); o simulador `agente-a3` não acessa o banco.
- **Limitação conhecida de despacho (A0 → A2):** `a2.orientar_epi` (F6) e `a2.acompanhar_afastamento` (F7, restrita a `marco="retorno"`) estão expostas na API REST do `A2-sinergia`, mas o agendador/eventos do A0 ainda não cria tarefas automáticas para elas por padrão.
- **Contrato único** `sinergia/1` (`PROTOCOLO.md`), validado nos dois lados.

## Segurança e LGPD

- Só dados fictícios; nenhuma tela do portal A0 mostra CID (`POLITICA_CID=nao_extrair` no Compose padrão); o formulário nunca pede doença.
- CPF, senha, e-mail, telefone e CID (preservando B31/B91) são trocados por marcadores antes do LLM e antes de gravar mensagens (`protecao.py`, pós-filtro em `decidir_excecao` e pré-LLM em A1/A2); `POST /executar` do A1 exige Bearer (`A1_API_TOKEN`) e não expõe headers de CID; `ocr.py` aplica contenção estrita de storage via `ContextVar`.
- Telemetria de observabilidade (`sinergia_observabilidade/privacidade.py`) usa máscara por lista de permissões e pseudonimização de `thread_id`.
- Grupo mínimo de 5 nos agregados (visões de `relatorio`); gestor só vê os seus setores e nunca o documento.
- Abrir anexo de atestado e a ficha do colaborador fica em `log_acesso`.
- Senhas Argon2id; sessão no servidor (cookie HttpOnly, SameSite=Lax, Secure em HTTPS); CSRF em todo POST;
  bloqueio após 5 falhas; mesma mensagem para senha errada e usuário inexistente.
- Chaves de API e tokens dos agentes cifrados com Fernet (`CHAVE_MESTRA`); a interface só mostra a versão mascarada.
- Cabeçalhos: CSP (`script-src 'self'`, sem `unsafe-eval`), `X-Frame-Options: DENY`, `Referrer-Policy`, `nosniff`.
  Anexos servidos com CSP `sandbox`.

## Quando um agente for para outro computador

O A0 já tem os campos e o suporte: esquema `https`, verificação de certificado configurável e caminho para a CA
interna (painel Agentes → Conexão). Para levar um agente para outra máquina:

1. **HTTPS na rede interna.** Coloque um Caddy na frente do agente com certificado interno:
   ```
   agente-a1.horizonte.local {
       tls internal          # ou os arquivos gerados com mkcert
       reverse_proxy 127.0.0.1:8101
   }
   ```
   Copie a CA (`caddy trust` / `mkcert -CAROOT`) para o A0 e informe o caminho em "Caminho do certificado".
   Faça o mesmo no A0 se os agentes forem falar com ele por HTTPS (`A0_URL=https://...`).
2. **Token por agente.** Gere um **código de registro** só para aquele agente (painel Agentes), coloque em
   `CODIGO_REGISTRO` do `.env` dele, suba e **aprove**. O token é único por agente e guardado cifrado.
3. **Firewall.** Na máquina do agente, aceite a porta dele só a partir do IP do A0.
4. **Banco (agentes reais).** O PostgreSQL aceita os IPs dos agentes só com SSL (`hostssl` no `pg_hba.conf`) e cada
   agente usa o próprio papel (`a1_recepcao`…) com **senha forte** (troque `SENHA_PAPEIS`).
5. **Relógio sincronizado (NTP)** em todas as máquinas: prazos, expiração de links e sinais de vida dependem da hora.
6. No painel, mude o modo para **Rede**, ajuste host/porta e clique **Testar conexão**.
