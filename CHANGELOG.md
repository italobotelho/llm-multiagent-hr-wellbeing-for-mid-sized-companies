# Changelog

## Fase 2 — Dados fictícios (2026-11-24)
- Gerador `servicos/dados_ficticios` (SEED=42, datas relativas): empresa, 400 colaboradores, ponto, férias, atestados,
  SST, EPIs, benefícios, bem-estar, alertas, histórico do A0 (30 casos, tráfego, conversas, caixa do RH, entregas).
- Configuração inicial: assuntos (4 fixos + 6 editáveis), agentes, código de registro dev, integrações, modelos, jobs, parâmetros.
- Padrões plantados A3.1–A3.7 documentados em `docs/BANCO.md`.
- `python -m db_init.restaurar` (backup + recriação). `make teste-dados` (52 testes).

## Fase 1 — Banco (2026-11-24)
- Migrações 0001–0006: schemas, tabelas de todos os donos, triggers de só inserção, visões de `relatorio` com grupo mínimo.
- Papéis `a0_orquestrador`, `a1_recepcao`, `a2_bem_estar`, `a3_apoio`, `rh_consulta`, `carga_dados`, `manutencao` e `db/permissoes.sql`.
- `db-init` aplicando papéis, migrações (com hash), permissões e data de referência.
- `make teste-banco`: matriz de acesso, triggers, GRANT por coluna, grupo mínimo, controle de migrações.
- `docs/BANCO.md` com diagrama e matriz de acesso.

## Fase 0 — Preparação (2026-11-24)
- Repositório, `CLAUDE.md`, estrutura de pastas, `.env.example`, `Makefile`.
- Compose do núcleo (`db`, `db-init` provisório, `a0`, `mailpit`, `adminer`) na rede `sinergia2-rede`.
- Imagem `sinergia2-app` com Tailwind 4 compilado no build (CLI standalone, sem Node).
- Página de boas-vindas do A0 com o logotipo SinergIA e as cores da marca; `GET /saude`.
- Bibliotecas de frontend e fontes dentro do projeto; versões verificadas e fixadas; modelos da Groq atualizados.
