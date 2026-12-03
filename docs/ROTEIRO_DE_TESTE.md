# Roteiro de teste manual

Para observar o sistema funcionando. Antes: `make up && make agentes`, agentes aprovados (admin → Agentes).
Deixe abertos: **Tráfego entre agentes** (admin, <http://localhost:8000/admin/trafego>), o console do agente
envolvido (<http://localhost:8101> etc.) e o Mailpit (<http://localhost:8025>). Senha de todos: `1234`.
Os roteiros 1 a 9 também rodam sozinhos em `make teste-e2e`.

## 1. Formulário sem divergência
- **Quem:** funcionário `10002` (no primeiro acesso aparece o aviso de privacidade).
- **Fazer:** Registrar ausência → atestado médico, 2 dias → profissional qualquer → Enviar.
- **Observar:** console do A1: `a1.registrar_formulario` respondida (variante *validado*). Tráfego: depois vêm
  `a3.abrir_acompanhamento` e `a3.verificar_caso`. Meus atestados: caso **Em acompanhamento**, linha do tempo
  NOVO → VALIDADO (A1) → SEM_PENDENCIAS (A3) → EM_ACOMPANHAMENTO (A0) e o prazo do original. Mailpit: "Recebemos seu atestado nº…".

## 2. Formulário com divergência e decisão do RH
- **Preparar:** console do A1 → "Resposta padrão" → `a1.registrar_formulario` = `div_profissional`.
- **Fazer:** outro funcionário (ex.: `10150`) registra uma ausência. Depois entre como `rh` → Fila de validação →
  abra o caso → **Validar e adicionar à lista**.
- **Observar:** caso vai a EM_VALIDACAO_RH; aviso "em análise" ao funcionário; na fila a divergência "profissional fora
  da lista"; após validar, `a1.aplicar_decisao_rh` → `a3.avisar_evento` (validado) → `a3.verificar_caso`. O profissional
  aparece em Médicos e clínicas. Volte a variante para `validado` depois.

## 3. Chat com anexo, em modo manual
- **Preparar:** console do A1 em **Manual**.
- **Fazer:** `10002` → Conversar → clipe → envie uma foto (JPG/PNG).
- **Observar:** o chat mostra "Aguardando o A1… modo manual"; a tarefa aparece no console do A1 com a **miniatura**
  (o A1 baixou pelo link temporário e conferiu o sha256). No console, escolha `leitura_ok` → Enviar resultado.
  O chat mostra os campos lidos com **Confirmar** e **Corrigir**. Confirme: nova tarefa `a1.confirmar` no console;
  responda `validado`. O chat oferece o menu. Volte o A1 para Automático.

## 4. Pergunta de benefício
- `10002` no chat: "Posso dividir minhas férias?" → palavra-chave "férias" → `a2.responder` (F2) → resposta com fonte.
  Abra o **rastro** embaixo do balão.

## 5. Pergunta sem palavra-chave
- "Tem convênio com academia?" → sem chave da Groq: menu de assuntos (sem erro). Com chave: o rastro mostra `llm`
  e a resposta vem do A2.

## 6. Mensagem sensível
- "Não aguento mais, estou sofrendo assédio" → acolhimento fixo (com CVV 188), sem chamar agente; no RH, Mensagens
  tem uma conversa **prioridade alta** aberta automaticamente.

## 7. Falar com o RH
- "Quero falar sobre meu holerite" → "Quer que eu abra uma conversa com o RH?" → **Sim**. Como `rh`, responda a
  conversa → tráfego: `a3.avisar_evento` (nova mensagem do RH) → e-mail no Mailpit e aviso em Mensagens do funcionário.

## 8. Fora do escopo
- "Quem ganhou o jogo?" → resposta educada + menu; nada vai para o RH.

## 9. Meus dados
- `10002` → Meus dados → Trocar e-mail → o código de 6 dígitos chega no Mailpit (no e-mail novo) → confirme. O e-mail
  antigo recebe "Seu e-mail no SinergIA foi alterado".

## 10. Agente fora do ar
```bash
docker compose -f agentes_sim/docker-compose.yml stop a2-sinergia
# (use agente-a2 se estiver executando com o perfil retorno-a2)
```
- No chat: "Posso dividir minhas férias?" → "O A2 (orientação) está indisponível agora…". Em Agentes, o A2 fica
  **offline** em até ~2,5 min (sem sinal de vida). Volte com `docker compose -f agentes_sim/docker-compose.yml start a2-sinergia`.

## 11. Tarefa assíncrona expirada
- Admin → Agentes → A1 → Conexão: tempo limite assíncrono = 1 min (ou 2). Este roteiro usa o modo **Manual** do simulador A1 (suba com `--profile retorno-a1`). Mande um anexo no
  chat e não responda. Em até 1–2 min o job `assincronas` marca **EXPIRADA** (tráfego) e o chat avisa "não respondeu a tempo".
  Volte o tempo para 120 e o A1 para Automático.

## 12. Admin
- Assuntos → Novo assunto (palavras-chave próprias) → **Testar roteamento** com uma frase → mude a ordem (▲▼).
- Agentes → **Gerar código de registro**.
- Agendamentos → **Executar agora** em `rotina_a3` (aparece `a3.rotina_diaria` no tráfego) e em `entregas`.

## 13. Login
- Entre 5 vezes com senha errada em `10003` → bloqueado (nem a senha certa entra). Admin → Usuários → **desbloquear**.

## 14. Gestor
- `gestor` → Dashboard mostra só **Montagem e Pintura**; Mensagens ao RH → nova mensagem → aparece na caixa do RH.
