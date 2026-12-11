# Manual Mestre de Operação em Sala — SinergIA 2 (`~50` Participantes)

Este documento integra a **preparação do servidor Linux na LAN** ([GUIA_SERVIDOR_COLEGA.md](GUIA_SERVIDOR_COLEGA.md)) e a **operação com os participantes** ([ROTEIRO_TURMA.md](ROTEIRO_TURMA.md), fichas impressas e apresentação de 3 slides).

---

## Fase 1 — T-1 Dia / Antes de Sair de Casa

1. **Conferir código e chave Groq real:**
   - Garantir branch `main` atualizada com `GROQ_API_KEY` repassada a `a0`, `a1-sinergia` (`A1_MODO_LLM=groq`) e `a2-sinergia` (`RAG_EXIGIR_APROVACAO=1`, `RAG_REESCRITA=0`), além de `/amostras-teste` nativo no A0.
2. **Gerar e imprimir as 25 folhas principais + 5 folhas reserva:**
   ```powershell
   uv run --with reportlab --with qrcode --with pillow python scripts/gerar_fichas_turma.py `
     --wifi-nome "<NOME_WIFI_SALA>" --wifi-senha "<SENHA_WIFI_SALA>"
   ```
   - `scratch/kit_sala/fichas_50_usuarios_25_folhas.pdf` → imprimir em **25 folhas A4** e cortar ao meio na linha tracejada (**50 fichas**, `#01` a `#50`).
   - `scratch/kit_sala/fichas_reserva_5_folhas.pdf` → **5 folhas A4** extras (`#51` a `#60`).
   - *(Como o IP final do servidor Linux só é conhecido na sala, o campo `Portal:` vem preenchível e o Slide 2 exibe o IP/QR na hora; o QR oficial do Google Forms já vem impresso nas 50 fichas.)*
3. **Testar previamente `scripts/gerar_slides_turma.py`** para conferir que `reportlab` + `qrcode` geram os 3 slides 16:9 em < 2 segundos.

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
8. Conferir portas (`ss -ltnp`): **apenas `:8000` fora de `127.0.0.1`**. Abrir `ufw` para TCP `8000` e testar `curl -fsS http://<IP_REAL>:8000/saude` e `http://<IP_REAL>:8000/amostras-teste` em 1 celular na rede Wi-Fi.
9. **Regenerar os 3 slides em 2 segundos já com o IP e Wi-Fi reais da sala:**
   ```bash
   uv run --with reportlab --with qrcode --with pillow python scripts/gerar_slides_turma.py \
     --url-portal "http://<IP_REAL>:8000" \
     --wifi-nome "<NOME_WIFI_SALA>" \
     --wifi-senha "<SENHA_WIFI_SALA>"
   ```

---

## Fase 3 — Execução em Sala (`T = 0` a `T + 25 min`)

1. **`T = 0` (2 min):** projetar o **Slide 1** (arquitetura em estrela, objetivo do teste realista e regra LGPD: *nada de dados/documentos reais*).
2. **`T = 2 min`:** distribuir as fichas cortadas em ordem (`#01`..`#50`) e projetar o **Slide 2** (Wi-Fi, URL/QR do Portal e roteiro dos 6 passos).
3. **Liberação em 3 ondas cadenciadas** (preserva a cota gratuita de `8.000 TPM` da Groq):
   - **`T = 3 min` — Onda A:** fichas `#01` a `#17` entram e fazem o login + Etapas 1–3;
   - **`T + 5 min` — Onda B:** fichas `#18` a `#34`;
   - **`T + 10 min` — Onda C:** fichas `#35` a `#50` *(usar `#51`–`#60` apenas se houver excedente)*.
4. **`T + 8 min` em diante:** manter o **Slide 3** projetado com o **QR Code dos atestados sintéticos (`/amostras-teste`)** e o **QR Code do Google Forms oficial (`Teste de Usabilidade – SinergIA`)**, orientando o preenchimento da Página 1 (`A0 + A1 + A2 (Fluxo Integrado)`, `Roteiro Completo (Etapas 1 a 5)`, `11/12/2026`, `Participante: 10XXX`).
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
