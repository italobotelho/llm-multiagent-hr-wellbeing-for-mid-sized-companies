# SinergIA 2

Sistema multiagente de gestão de atestados, afastamentos e bem-estar do trabalhador (instância de demonstração na empresa **fictícia**
Metalúrgica Horizonte S.A., Campinas, SP). Esta construção reúne o **banco PostgreSQL com dados fictícios**, o orquestrador **A0**
com o portal web único, a composição integrada dos agentes reais **A1-Sinergia** (recepção de atestados com OCR + FastAPI autenticado)
e **A2-Sinergia** (bem-estar e orientação via RAG híbrido sobre pausas, benefícios, saúde e EPIs via `a2.responder`, além de F6/F7 restrita ao retorno; F1 agendado e F2 recomendação/Rede Neural 1 ficam **fora do escopo do MVP, próxima fase**), o simulador determinístico **A3** (`agente-a3`) e a camada opcional
de **observabilidade** (Langfuse + OpenTelemetry + Prometheus + Grafana). Os simuladores de A1 e A2 permanecem apenas nos perfis opcionais `retorno-a1` e `retorno-a2`.

> ⚠️ **Só desenvolvimento.** As senhas `1234`, a `CHAVE_MESTRA` e o `SEGREDO_SESSAO` do `.env.example` são públicas.
> Troque tudo antes de usar fora do seu computador. Todos os dados são fictícios.

```bash
cp .env.example .env && cp agentes_sim/.env.example agentes_sim/.env
make up && make a2-indice && make agentes
# Homologação formal das bases RAG do A2 (mantendo RAG_EXIGIR_APROVACAO=1;
# em produção exige revisor humano identificado; veja docs/COMO_RODAR.md):
# uv run python scripts/homologar_bases_a2.py --responsavel "Nome (RH)" --confirmar
# abra http://localhost:8000, entre com admin / 1234 e aprove os agentes em "Agentes"
```

## Segurança, Telemetria, Observabilidade e CI/CD

- **A1 (Recepção):** autenticação Bearer (`A1_API_TOKEN`) obrigatória em `POST /executar`, remoção de cabeçalhos `X-Sinergia-Cid-*` com dado de saúde, contenção estrita de arquivos no diretório de storage (via `ContextVar` em `api_a0.py`), mascaramento de PII pré-LLM e verificação de *grounding* pós-LLM (CRM, CID e data completa).
- **A0 (Orquestrador):** mascaramento de senha, CPF, e-mail, telefone e CID (preservando B31/B91 e códigos de fontes), persistência de chamadas e custo estimado (US$/R$) em `orquestracao.chamada_llm` (visível em `/admin/saude` e `/admin/integracoes`), roteamento ajustado para turnos noturnos e `"13º"`, roteamento composto `A1 + A2` sem sobreposição nem replay pós-`interrupt()`, geração autenticada de amostras sintéticas em `/amostras-teste` e pool `PostgresSaver` (`2..20`) com sessão via `run_in_threadpool`.
- **LLM, Concorrência e LAN:** fallback em cascata (`gpt-oss-120b ↔ gpt-oss-20b → qwen/qwen3.8-27b`) com cooldown `45s` em HTTP 429 e `max_retries=0` nos clientes A0/A1/A2; travas finas no A2 mantendo chamadas Groq concorrentes e `RAG_REESCRITA=0`; overrides [`docker-compose.lan.yml`](docker-compose.lan.yml) e [`agentes_sim/docker-compose.lan.yml`](agentes_sim/docker-compose.lan.yml) restringindo portas auxiliares em `127.0.0.1` + [`scripts/trocar_senhas_privilegiadas.py`](scripts/trocar_senhas_privilegiadas.py).
- **A2 (Bem-estar):** alinhamento SQL (`situacao_validacao`, `apoio.solicitacao_epi`), `DATABASE_URL` (`@db:5432`), `RAG_EXIGIR_APROVACAO=1` (com [`scripts/homologar_bases_a2.py`](scripts/homologar_bases_a2.py), exigindo revisor humano identificado em produção), pré-carregamento de *embeddings* MiniLM no `lifespan` de startup antes de abrir o servidor HTTP (sem `self.trava` em I/O e com serialização por `id_mensagem`), ações `a2.orientar_epi` (F6) e `a2.acompanhar_afastamento` (F7 restrita ao marco `"retorno"`) expostas na API REST.
- **Observabilidade (opcional):** `pacotes/sinergia_observabilidade` + pilha `observabilidade/` (`make obs-up` / `make obs-ligar`), com métricas Prometheus (`:9464` interno), dashboards Grafana e traces distribuídas no Langfuse com máscara por lista de permissões (`tools-agent-ops.md`).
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
| [docs/MATRIZ_REQUISITOS_ENTREGAVEIS.md](docs/MATRIZ_REQUISITOS_ENTREGAVEIS.md) | Matriz de requisitos mínimos dos entregáveis e lacunas |
| [docs/documentacao_v4.1/main.tex](docs/documentacao_v4.1/main.tex) | Documentação técnica consolidada canônica (v4.1–v4.2.3) |
| [docs/experimento_turma/OPERACAO_SALA.md](docs/experimento_turma/OPERACAO_SALA.md) | Manual de operação em sala, [guia Linux](docs/experimento_turma/GUIA_SERVIDOR_COLEGA.md), roteiro, fichas e consolidador |
| [tools-agent-ops.md](tools-agent-ops.md) | Guia técnico da pilha de observabilidade (Langfuse, Prometheus, Grafana) |
| [manual-de-uso/README.md](manual-de-uso/README.md) | Manual operacional de monitoramento e Langfuse |
| [README-COMUNICACAO-V1.md](README-COMUNICACAO-V1.md) | Topologia Docker, portas (`expose` vs `ports`) e comunicação |
| [README-SOFTWARE-VE.md](README-SOFTWARE-VE.md) | Arquitetura de software detalhada por agente |
