# Slides do teste presencial — SinergIA 2

O arquivo [SLIDES_TURMA.pdf](SLIDES_TURMA.pdf) tem **dois slides em 16:9**. O primeiro apresenta o objetivo, o endereço do sistema (`http://<IP_SISTEMA>:8000`) e onde baixar o atestado sintético personalizado (`/amostras-teste`, via botão **"Gerar atestado de teste"** após o login). O segundo reúne os quatro passos resumidos (que cobrem as Etapas 1–5 do roteiro) e o único QR code, que leva ao Forms.

Quando tiver o IP do servidor na LAN, gere novamente o PDF:

```bash
uv run --locked --extra app python scripts/gerar_slides_turma.py --ip-sistema "<IP_DO_SISTEMA>"
```

O sistema A0 usa a porta `8000`. Na configuração LAN, apenas o A0 fica acessível na rede; os agentes A1, A2 e A3 permanecem internos, e cada participante gera seu próprio atestado fictício autenticado em `/amostras-teste`.

Por padrão, o gerador grava em `docs/experimento_turma/SLIDES_TURMA.pdf` e usa a data da geração no formulário. `--data-sessao`, `--link-formulario` e `--saida` permitem ajustar esses valores.

## Fala sugerida

### Slide 1 — Objetivo e endereço do sistema

“Hoje vamos percorrer o portal como uma pessoa usuária. Queremos saber se é fácil fazer uma pergunta, entender a resposta e conferir um atestado fictício. Usem o endereço do sistema no slide para entrar; após o login, baixem o documento de teste clicando em **Gerar atestado de teste** no menu lateral (`/amostras-teste`).”

### Slide 2 — Roteiro e avaliação

“Entrem com a ficha, façam uma pergunta simples e confiram a fonte. Depois enviem o atestado sintético em PDF, revisem os campos e façam uma pergunta composta. Por fim, observem a recusa a pedidos de dados de colegas e respondam ao formulário pelo QR.”

## Cuidados

- Use somente a matrícula fictícia da ficha e os documentos sintéticos. Não envie fotos, atestados, CPF, diagnósticos ou outros dados reais.
- No Forms, selecione `A0 + A1 + A2 (Fluxo Integrado)` e `Roteiro Completo (Etapas 1 a 5)`. Informe a matrícula fictícia apenas se quiser.

O roteiro detalhado e a operação da sala estão em [ROTEIRO_TURMA.md](ROTEIRO_TURMA.md) e [OPERACAO_SALA.md](OPERACAO_SALA.md).
