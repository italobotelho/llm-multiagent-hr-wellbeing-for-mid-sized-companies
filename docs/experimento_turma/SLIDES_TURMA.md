# Roteiro da Apresentação da Turma — SinergIA 2 (`3 Slides · 16:9`)

> Este roteiro corresponde exatamente às **3 páginas** geradas em PDF por `scripts/gerar_slides_turma.py` (`scratch/kit_sala/slides_experimento_3pags.pdf`), que pode ser regenerado em ~2 segundos na sala assim que você tiver o IP real do servidor Linux (`--url-portal`).

---

## Slide 1 — Contexto e Objetivo: O que é o SinergIA 2 e o que vamos testar

- **Arquitetura em estrela (`sinergia/1`):**
  - **Portal único A0 (Orquestrador):** autentica colaboradores, protege PII, classifica demandas e consolida respostas no Chat.
  - **Agente A1 (Recepção/OCR):** extrai campos de atestados, valida divergências e encaminha ao RH quando necessário.
  - **Agente A2 (Bem-Estar / RAG normativo):** responde férias, 13º, pausas NR-17 e EPIs **citando fontes oficiais**.
  - **Agente A3 (Apoio preventivo) + Observabilidade:** rastreio em tempo real no Langfuse, Prometheus e Grafana.
- **Objetivo do experimento presencial:**
  - Avaliar **experiência real de uso**, **clareza e explicabilidade** das respostas, latência/custo e robustez em cenário humano guiado (não é teste de estresse destrutivo).
- **Regra de ouro (LGPD):**
  - Utilize **somente a matrícula fictícia** da sua ficha impressa e os **atestados sintéticos de teste** fornecidos no Slide 3. Nunca envie CPF, doença ou foto de documento real.

---

## Slide 2 — Como Participar: Wi-Fi, Acesso, 3 Ondas e Passo a Passo

- **Conectividade e Acesso (caixa em destaque com QR Code):**
  - **Wi-Fi:** nome e senha da sala (`--wifi-nome` / `--wifi-senha`);
  - **Portal Web:** `http://<IP_REAL>:8000` (+ QR Code direto);
  - **Credenciais:** login `10XXX` e senha inicial `1234` conforme sua **ficha impressa**.
- **Cadenciamento em 3 Ondas (para respeitar a cota gratuita de API LLM):**
  - **Onda A (`T = 0`):** Fichas `#01` a `#17`
  - **Onda B (`T + 5 min`):** Fichas `#18` a `#34`
  - **Onda C (`T + 10 min`):** Fichas `#35` a `#50`
- **Resumo das 6 etapas (~10–15 min):**
  1. Entrar e aceitar termo LGPD;
  2. Pergunta normativa simples (conferir fonte);
  3. Pergunta composta `A1 + A2` (conferir 2 blocos);
  4. Enviar atestado sintético no Chat (Slide 3);
  5. Testar pedido de colega/fora de escopo (recusa segura);
  6. Responder formulário Google Forms (Slide 3).

---

## Slide 3 — Onde Baixar os Atestados de Teste + Avaliação Final (Etapa 6)

- **Onde estão os 2 atestados sintéticos (Etapa 4):**
  - **URL direta na rede da sala (sem login):** `http://<IP_REAL>:8000/amostras-teste` (+ QR Code)
  - Arquivos disponíveis na página:
    1. **`atestado_turma_legivel.png`** (ou `.pdf`) — use primeiro para testar leitura OCR e confirmação.
    2. **`atestado_turma_ilegivel_divergente.png`** (opcional) — testa encaminhamento seguro para conferência humana.
  - **Alerta:** *Não use foto do seu próprio celular ou documento real!*
- **Avaliação Final — Formulário Google Forms (Etapa 6):**
  - **Link e QR Code:** `"Teste de Usabilidade – SinergIA"`
  - **O que preencher na Página 1:**
    - `Agente testado:` **`A0 + A1 + A2 (Fluxo Integrado)`**
    - `Tarefa realizada:` **`Roteiro Completo (Etapas 1 a 5)`**
    - `Data:` **`11/12/2026`**
    - `Participante (opcional):` **sua matrícula `10XXX`** *(não informe nome real nem e-mail pessoal)*
