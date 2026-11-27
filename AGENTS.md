# Orientações para trabalhar no SinergIA 2

Este repositório contém um sistema existente e funcional com dados fictícios. Consulte [CLAUDE.md](CLAUDE.md) para convenções de domínio e organização. Use a implementação e o [índice de estudo](docs/estudo/README.md) para confirmar comportamento. Para o trabalho neste repositório, as regras abaixo prevalecem sobre passos genéricos de encerramento descritos no CLAUDE.md.

## Escopo e preservação do ambiente

- Comece com `git status --short --branch` e preserve alterações existentes. Apresente o plano e aguarde aprovação antes de implementar uma nova fase ou alterar funcionalidades.
- Consulte arquivos, catálogos e estado dos serviços primeiro. Para operações SQL de estudo, use sessão somente leitura e papel com privilégio mínimo.
- Nunca sobrescreva `.env` nem exponha credenciais, códigos, URLs assinadas ou dados pessoais em saídas e documentação. Use exemplos fictícios e projeções de metadados.
- Não execute `make reset`, remoção de volumes, restauração de dados, alteração de papéis ou mudanças na rede ativa sem autorização explícita. Confirme o projeto Compose, o banco e as portas de destino. Os testes que escrevem dados devem usar laboratório separado.
- Preserve o sistema ativo. Rebuild, reinício, publicação na LAN e instrumentação do A0 são operações distintas e precisam estar no escopo autorizado.
- Não faça commit, push ou publicação externa sem solicitação. Relate os arquivos alterados, as verificações executadas e as limitações de cada entrega.

## Referências locais

- [Guia de desenvolvimento](docs/estudo/GUIA_DESENVOLVIMENTO.md) para ambiente isolado, testes, depuração e migrações.
- [Segurança e backup](docs/estudo/SEGURANCA_BACKUP.md) para backup, propriedade, privilégios e recuperação.
- [Manual do A0](docs/estudo/MANUAL_ORQUESTRADOR_A0.md) e [mapa de funções](docs/estudo/MAPA_FUNCOES.md) para seguir o código.
- [Protocolo dos agentes](docs/estudo/PROTOCOLO_AGENTES.md) e [ferramentas de terminal](scripts/README.md) para compatibilidade e observação.
