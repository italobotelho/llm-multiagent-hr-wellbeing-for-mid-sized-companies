# Agentes simulados

Um código só (`agentes_sim/agente_sim`) para os simuladores em `agentes_sim/docker-compose.yml`, na rede `sinergia2-rede`. Na configuração padrão atual, apenas o **`agente-a3`** (:8103) sobe como simulador; os simuladores **`agente-a1`** (:8101) e **`agente-a2`** (:8102) ficam sob os perfis opcionais `retorno-a1` e `retorno-a2` (pois os serviços padrão são `a1-sinergia` e `a2-sinergia`). **Não acessam o banco**: só recebem TAREFAs e devolvem RESULTADOs. Histórico local (últimas 500 tarefas) em SQLite no volume `agentes_sim_dados`.

## Ciclo de vida

1. Ao subir, cada um chama `POST {A0_URL}/agentes/registrar` com o código `CODIGO_REGISTRO`, o cartão (ações do
   catálogo) e o endereço (`HOST_PUBLICO`, `PORTA`). Guarda o token. Se o A0 estiver fora, tenta a cada 10 s.
2. Fica "Aguardando aprovação" até o admin aprovar no painel **Agentes** do A0.
3. Manda sinal de vida a cada 60 s (e logo que o modo muda). Se o A0 não reconhecer mais o token (401/404), cadastra
   de novo — e precisa de nova aprovação.

## Modos

- **Automático**: responde **200** com o RESULTADO do modelo padrão da ação, depois do atraso configurado (0–10 s).
- **Manual**: responde **202**; a tarefa fica *pendente* no console. Escolha um modelo, edite o JSON se quiser e
  clique **Enviar resultado** — o agente envia para `POST {A0_URL}/agentes/resultados`.

## Modelos de resposta

`agentes_sim/agente_sim/modelos/{A1,A2,A3}/<acao>__<variante>.json` + `modelos/comum/qualquer__erro_*.json`
(erro reprocessável e não reprocessável, valem para qualquer ação). `padroes.json` diz a variante padrão de cada ação.
Variáveis `{{nome}}`, `{{inicio}}`, `{{dias}}`, `{{id_atestado}}`, `{{prazo_br}}`, `{{pergunta}}`... saem da TAREFA;
um valor que é só `"{{dias}}"` vira número. Variantes "virtuais":

- `conforme_decisao` (A1, `a1.aplicar_decisao_rh`): segue a decisão do RH (validar/rejeitar/pedir correção).
- `conforme_intencao` (A2, `a2.responder`): `relato_epi` quando o A0 manda `subtipo=avaria`, senão `com_fonte`.

O texto de `a3.avisar_evento` muda com o `tipo` do evento (em análise, validado, rejeitado, correção, nova mensagem).
Para testar a fila do RH, deixe `a1.registrar_formulario` com padrão `div_profissional` no console do A1.

## Console (`http://localhost:8103` para A3; `:8101` / `:8102` nos perfis `retorno-a1` / `retorno-a2`)

Cabeçalho com situação do cadastro, último sinal, chave Automático/Manual, atraso e **Reenviar cadastro**. Lista de
tarefas (atualiza a cada 2 s); ao abrir: TAREFA colorida, miniatura do anexo (A1 baixa pelo link temporário e confere
o sha256), editor do RESULTADO e a resposta do A0. Seção para escolher a variante padrão de cada ação.

## API JSON (testes)

`GET /api/tarefas`, `GET /api/tarefas/{id}`, `POST /api/tarefas/{id}/enviar {variante?, corpo?}`,
`POST /api/config {modo?, atraso?, variantes?, limpar?}`, `GET /api/estado`.

## Teste rápido com curl

```bash
curl -s -X POST localhost:8101/tarefas -H 'X-Sinergia-Teste: 1' -H 'Content-Type: application/json' \
     -d @testes/tarefas_exemplo/a1.conversar.json
```
(funciona enquanto o agente não está aprovado; depois, só o A0 com o token).
