# SinergIA 2

Sistema multiagente de gestão de atestados, afastamentos e bem-estar do trabalhador para a empresa **fictícia**
Metalúrgica Horizonte S.A. Esta construção tem o banco com dados fictícios, o orquestrador **A0** com o frontend e
três agentes **simulados** (A1, A2, A3).

> ⚠️ **Só desenvolvimento.** As senhas `1234`, a `CHAVE_MESTRA` e o `SEGREDO_SESSAO` do `.env.example` são públicas.
> Troque tudo antes de usar fora do seu computador. Todos os dados são fictícios.

Começo rápido (detalhes em [docs/COMO_RODAR.md](docs/COMO_RODAR.md)):

```bash
cp .env.example .env && cp agentes_sim/.env.example agentes_sim/.env
make up && make agentes
# abra http://localhost:8000 e entre com admin / 1234
```
