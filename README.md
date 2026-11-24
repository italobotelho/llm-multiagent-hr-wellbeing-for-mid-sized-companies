# SinergIA 2

Sistema multiagente de gestão de atestados, afastamentos e bem-estar do trabalhador para a empresa **fictícia**
Metalúrgica Horizonte S.A. (Campinas, SP). Esta construção tem o **banco com dados fictícios**, o orquestrador **A0**
com o frontend e três agentes **simulados** (A1 atestados, A2 orientação, A3 apoio) para observar o sistema funcionando.

> ⚠️ **Só desenvolvimento.** As senhas `1234`, a `CHAVE_MESTRA` e o `SEGREDO_SESSAO` do `.env.example` são públicas.
> Troque tudo antes de usar fora do seu computador. Todos os dados são fictícios.

```bash
cp .env.example .env && cp agentes_sim/.env.example agentes_sim/.env
make up && make agentes
# abra http://localhost:8000, entre com admin / 1234 e aprove os agentes em "Agentes"
```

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
