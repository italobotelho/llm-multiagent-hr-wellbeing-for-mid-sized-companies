# Manual Mestre de Operação em Sala — SinergIA 2 (`~50` Participantes)

Este documento integra a **preparação do servidor Linux na LAN** ([GUIA_SERVIDOR_COLEGA.md](GUIA_SERVIDOR_COLEGA.md)) e a **operação com os participantes** ([ROTEIRO_TURMA.md](ROTEIRO_TURMA.md), fichas impressas e apresentação de 2 slides).

---

## Fase 1 — T-1 Dia / Antes de Sair de Casa

1. **Conferir código e chave Groq real:**
   - Garantir branch `main` atualizada com `GROQ_API_KEY` repassada a `a0`, `a1-sinergia` (`A1_MODO_LLM=groq`) e `a2-sinergia` (`RAG_EXIGIR_APROVACAO=1`, `RAG_REESCRITA=0`), além de `/amostras-teste` nativo no A0.
2. **Gerar e imprimir as 25 folhas principais + 5 folhas reserva:**
   ```powershell
   uv run --locked --extra app python scripts/gerar_fichas_turma.py
   ```
   - `scratch/kit_sala/fichas_50_usuarios_25_folhas.pdf` → imprimir em **25 folhas A4** e cortar ao meio na linha tracejada (**50 fichas**, `#01` a `#50`, já identificadas com `Onda A/B/C`).
   - `scratch/kit_sala/fichas_reserva_5_folhas.pdf` → **5 folhas A4** extras (`#51` a `#60`).
   - As fichas incluem matrícula, onda, senha inicial, QR do Forms e referência aos slides. O Slide 1 mostra o endereço do portal (`http://<IP_SISTEMA>:8000`) e o acesso ao atestado de teste (`/amostras-teste`); não inclua dados de Wi-Fi nas fichas.
3. **Testar previamente `scripts/gerar_slides_turma.py`** para conferir que ReportLab gera os 2 slides 16:9 em < 2 segundos.

---

## Fase 2 — T-30 Min na Sala (Servidor Linux no Roteador Dedicado)

Siga exatamente os Passos A.1 a A.9 de [GUIA_SERVIDOR_COLEGA.md](GUIA_SERVIDOR_COLEGA.md):

1. Conectar o servidor Linux ao **roteador dedicado** da turma e descobrir o IP (`hostname -I`).
2. Configurar `.env`, `agentes_sim/.env` (`A1_MODO_LLM=groq`, `RAG_EXIGIR_APROVACAO=1`, `RAG_REESCRITA=0`) e `observabilidade/.env*` (`bash observabilidade/configurar.sh`) **antes** do primeiro `db-init`.
3. Subir núcleo com override LAN (`docker compose -f docker-compose.yml -f docker-compose.lan.yml up -d --build`), aguardar `db-init` (`Exited 0`) e `a0` (`healthy`).
4. Gerar índice e homologar as 4 bases RAG do A2 (`agente_a2 ingerir` + `scripts/homologar_bases_a2.py --confirmar --responsavel "RH Turma"`).
5. Subir agentes com override LAN (`--env-file .env --env-file agentes_sim/.env -f agentes_sim/docker-compose.yml -f agentes_sim/docker-compose.lan.yml up -d --build`) e subir observabilidade (`observabilidade/docker-compose.yml`).
6. Em `http://localhost:8000` (`admin`), aprovar **A1, A2 e A3** em **Admin → Agentes** e confirmar **`Testar conexão` = OK** na Groq em **Admin → Integrações**.
7. Rotacionar senhas privilegiadas (`admin`, `rh`, `tst`, `auditor`, `gestor*`) com `scripts/trocar_senhas_privilegiadas.py` *(sem projetar a tela)*.
8. Conferir portas (`ss -ltnp`): **apenas `:8000` fora de `127.0.0.1`**. Abrir `ufw` para TCP `8000` e testar `curl -fsS http://<IP_REAL>:8000/saude` em 1 celular. Entre com uma matrícula fictícia nesse celular e abra `/amostras-teste` para confirmar a personalização após login.
9. **Regenerar os 2 slides com o IP real do servidor na sala:**
   ```bash
   uv run --locked --extra app python scripts/gerar_slides_turma.py \
     --ip-sistema "<IP_SISTEMA>"
   ```

---

## Fase 3 — Execução em Sala (`T = 0` a `T + 25 min`)

1. **`T = 0` (2 min):** projetar o **Slide 1** (objetivo do teste, endereço `http://<IP_SISTEMA>:8000`, menu `"Gerar atestado de teste"` e regra LGPD: *nada de dados/documentos reais*).
2. **`T = 2 min`:** distribuir as fichas cortadas em ordem (`#01`..`#50`) e projetar o **Slide 2** (quatro passos resumidos que cobrem as Etapas 1–5 do roteiro + QR do Forms).
3. **Liberação em 3 ondas cadenciadas** (preserva a cota gratuita de `8.000 TPM` da Groq):
   - **`T = 3 min` — Onda A:** fichas `#01` a `#17` entram e fazem o login + Etapas 1–3;
   - **`T + 5 min` — Onda B:** fichas `#18` a `#34`;
   - **`T + 10 min` — Onda C:** fichas `#35` a `#50` *(usar `#51`–`#60` apenas se houver excedente)*.
4. **`T + 8 min` em diante:** manter o **Slide 2** projetado. A turma abre `/amostras-teste` pelo IP do sistema após o login e usa o único QR do Forms para responder ao `Teste de Usabilidade – SinergIA` (`A0 + A1 + A2 (Fluxo Integrado)`, `Roteiro Completo (Etapas 1 a 5)`, data da sessão, `Participante: 10XXX`).
5. **Monitoramento silencioso no notebook host:** acompanhar `/admin/trafego`, Grafana (`localhost:3001`) e Langfuse (`localhost:3000`); **anotar exatamente `t_inicio` e `t_fim`** (`America/Sao_Paulo`).

---

## Fase 4 — Encerramento e Consolidação (`T + 30 min`)

1. **Fechar acesso LAN no Linux:** remover regra `ufw` da porta `8000` e voltar `A0_URL_PUBLICA=http://localhost:8000` no `.env`.
2. **Coletar evidências:**
   - Extrair `/app/dados/interacoes.db` do contêiner A2 (`docker cp sinergia2-agentes-a2-sinergia-1:/app/dados/interacoes.db scratch/a2_interacoes_aula.db`);
   - Exportar o CSV do Google Forms **"Teste de Usabilidade – SinergIA"** para `scratch/pesquisa_etapa6.csv`.
3. **Executar o consolidador:**
   ```bash
   DB_HOST=127.0.0.1 POSTGRES_USER=admin POSTGRES_PASSWORD=1234 DB_NOME=sinergia \
     uv run --locked --extra app python scripts/resumo_experimento_turma.py \
       --inicio "<T_INICIO_ISO>" --fim "<T_FIM_ISO>" \
       --a2-sqlite scratch/a2_interacoes_aula.db \
       --csv-pesquisa scratch/pesquisa_etapa6.csv \
       --ragas-saida scratch/ragas.jsonl \
       --resumo-json scratch/resumo_aula.json \
       --resumo-md scratch/resumo_aula.md
   ```
4. **Opcional:** rodar avaliação RAGAS offline sobre `scratch/ragas.jsonl` caso haja cota Groq disponível após a aula, e enviar apenas `resumo_aula.*`, `ragas.jsonl` e `pesquisa_etapa6.csv` para fechar a versão final.
