# SinergIA 2

Sistema multiagente de gestão de atestados, afastamentos e bem-estar do trabalhador para a empresa **fictícia**
Metalúrgica Horizonte S.A. (Campinas, SP). Esta construção integra o **banco PostgreSQL com dados fictícios**, o orquestrador **A0**
com o frontend, os agentes **reais A1 (Recepção e Atestados com OCR + FastAPI autenticado)** e **A2 (Bem-estar, RAG híbrido F1–F7)**
em `agentes_sim/`, além do agente **simulado A3** (apoio/alertas preventivos) para observar o fluxo multiagente completo.

> ⚠️ **Só desenvolvimento.** As senhas `1234`, a `CHAVE_MESTRA` e o `SEGREDO_SESSAO` do `.env.example` são públicas.
> Troque tudo antes de usar fora do seu computador. Todos os dados são fictícios.

```bash
cp .env.example .env && cp agentes_sim/.env.example agentes_sim/.env
# Em demonstração/desenvolvimento com as bases PDF ainda PENDENTE, defina RAG_EXIGIR_APROVACAO=0 em agentes_sim/.env
make up && make a2-indice && make agentes
# abra http://localhost:8000, entre com admin / 1234 e aprove os agentes em "Agentes"
```

## Segurança, Telemetria e CI/CD

- **A1 (Recepção):** autenticação Bearer (`A1_API_TOKEN`) obrigatória em `POST /executar`, remoção de cabeçalhos `X-Sinergia-Cid-*` com dado de saúde, contenção estrita de arquivos no diretório de storage (via `ContextVar` em `api_a0.py`), mascaramento de PII pré-LLM e verificação de *grounding* pós-LLM (CRM, CID e data completa).
- **A0 (Orquestrador):** mascaramento de senha, CPF, e-mail, telefone e CID (preservando B31/B91 e códigos de fontes), persistência de chamadas e custo estimado (US$/R$) em `orquestracao.chamada_llm` (visível em `/admin/saude` e `/admin/integracoes`), além de roteamento ajustado para turnos noturnos e `"13º"`.
- **A2 (Bem-estar):** alinhamento SQL (`situacao_validacao`, `apoio.solicitacao_epi`), `DATABASE_URL` (`@db:5432`) e `RAG_EXIGIR_APROVACAO=1` habilitados no Compose, ação `a2.orientar_epi` (F6) exposta no cartão REST e `a2.acompanhar_afastamento` (F7) restrita ao marco `"retorno"`.
- **Qualidade e CI:** pipeline GitHub Actions em [`.github/workflows/ci.yml`](.github/workflows/ci.yml) executando `ruff check .`, `ruff format --check .` e as suítes offline do A0, A1 e A2.

| Documento | Conteúdo |
|---|---|
| [docs/COMO_RODAR.md](docs/COMO_RODAR.md) | Passo a passo, problemas comuns, alvos do Makefile |
| [docs/ROTEIRO_DE_TESTE.md](docs/ROTEIRO_DE_TESTE.md) | 14 roteiros para observar o sistema |
| [docs/ARQUITETURA.md](docs/ARQUITETURA.md) | Contêineres, segurança, agentes em outro computador |
| [docs/A0.md](docs/A0.md) | Orquestrador: grafo, estados, eventos, entrega, agendador, chat do RH |
| [docs/BANCO.md](docs/BANCO.md) | Schemas, papéis, visões, dados fictícios e padrões plantados |
| [docs/PROTOCOLO.md](docs/PROTOCOLO.md) | Contrato `sinergia/1` |
| [docs/AGENTES_SIMULADOS.md](docs/AGENTES_SIMULADOS.md) | Agentes simulados e seus consoles |
| [docs/FRONTEND.md](docs/FRONTEND.md) | Identidade visual e comportamento das telas |
| [docs/DECISOES.md](docs/DECISOES.md) | Decisões tomadas na construção |
