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
  subgraph Agentes["Agentes em agentes_sim/"]
    A1[a1-sinergia :8101<br/>Real: OCR + LLM]
    A2[a2-sinergia :8102<br/>Real: RAG híbrido F1-F7]
    A3[agente-a3 :8103<br/>Simulado]
  end
  F & RH & G & AD -- navegador --> A0
  A0 -- SQL --> DB
  A0 -- SMTP --> MP
  A0 -- "POST /tarefas" --> A1 & A2 & A3
  A1 & A2 & A3 -- "cadastro, sinal, POST /agentes/resultados" --> A0
  A0 -. LLM opcional .-> GROQ{{Groq}}
```

## Contêineres

| Projeto | Serviço | Imagem | Porta | Função |
|---|---|---|---|---|
| `sinergia2` | `db` | postgres:16 | 127.0.0.1:5432 | banco `sinergia` |
| | `db-init` | sinergia2-app | — | papéis, migrações, permissões, dados fictícios (roda e sai) |
| | `a0` | sinergia2-app | 8000 | API, frontend, grafo, agendador, entrega |
| | `mailpit` | axllent/mailpit | 8025, 1025 | e-mail de teste |
| | `adminer` | adminer | 8080 | ver o banco |
| `sinergia2-agentes` | `a1-sinergia`, `a2-sinergia`, `agente-a3` | a1/a2/agente-sim | 8101–8103 (expose/ports) | A1/A2 reais e A3 simulado |

Rede `sinergia2-rede` criada pelo núcleo; os agentes entram como rede externa. Volumes: `pg_dados`, `arquivos`,
`backups`, `agentes_sim_dados`. Todos com `TZ=America/Sao_Paulo` e healthcheck.

## Princípios

- **O A0 é o único que fala com pessoas e agentes**; os agentes escrevem as mensagens, o A0 entrega (painel/e-mail).
- **Regras primeiro, LLM só para critério** (classificar assunto, pergunta do RH, exceções).
- **Regras como dados**: máquina de estados (`casos/estados.py`) e evento → ações (`casos/eventos.py`).
- **Cada serviço com o seu papel de banco** (matriz em `BANCO.md`): `a1_recepcao` (A1) e `a2_bem_estar` (A2); o simulador `agente-a3` não acessa o banco.
- **Contrato único** `sinergia/1` (`PROTOCOLO.md`), validado nos dois lados.

## Segurança e LGPD

- Só dados fictícios; nenhuma tela mostra CID (a coluna nem existe); o formulário nunca pede doença.
- CPF, senha, e-mail, telefone e CID (preservando B31/B91) são trocados por marcadores antes do LLM e antes de gravar mensagens (com pós-filtro também em `decidir_excecao`).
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
