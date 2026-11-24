# Frontend

Páginas Jinja2 servidas pelo A0 + **HTMX 2** + **Tailwind CSS 4** (CLI standalone no build, sem Node) + **Chart.js 4**.
Tudo dentro do projeto (`servicos/a0/static`), sem CDN. Fontes Poppins (marca e títulos) e Inter (texto).

## Identidade

- Logotipo SVG próprio (dois círculos que se cruzam) + "Sinerg**IA**" com o "IA" no gradiente violeta → magenta → laranja.
  Aparece na barra lateral de todas as páginas, no login e no favicon; rodapé "SinergIA · Metalúrgica Horizonte".
- Tema em `static/css/entrada.css` (`@theme`): primária `#7C3AED`, destaque `#06B6D4`, sucesso/atenção/erro/informação,
  cores dos agentes (A0 violeta, A1 azul, A2 verde, A3 laranja). Componentes: `.cartao`, `.btn-*`, `.campo`, `.etiqueta`, `.tabela`, `.json`.
- Etiqueta de estado do caso com a mesma cor em todas as telas (`templates/componentes/estado.html`), sempre com texto.
- Ícones SVG no estilo Lucide desenhados no projeto (`templates/componentes/icones.html`).
- Modo escuro: botão "Tema" (lembrado no navegador); gráficos com cores próprias para o escuro.

## Comportamento (sem Alpine; ver D-4.1)

`static/js/sinergia.js`: toasts (cabeçalho `HX-Trigger: {"aviso": …}` ou cookie depois de redirecionar), CSRF nos
pedidos do HTMX, menu lateral no celular, tema, rolagem e limpeza do chat, nome do anexo, formulário em passos.
`static/js/painel.js`: gráficos (barras ≤ 24 px, linhas 2 px, tooltip, legenda só com 2+ séries, "Ver tabela").

## Atualização em tempo real

- Chat: um "sentinela" (`hx-trigger="every 2s, novas from:body"`) traz as mensagens novas e redesenha as que mudaram
  (aguardando → resposta recebida; campos conferidos).
- Tráfego entre agentes e consoles dos agentes: lista a cada 2 s.
- Cartões dos agentes: situação e sinal a cada 10 s.

## Acessibilidade

Contraste AA nos textos, foco visível (`focus-visible`), "pular para o conteúdo", `aria-live` no chat e nos toasts,
rótulos em todos os campos, nada só por cor (etiquetas têm texto), tabelas para cada gráfico. O portal do funcionário
foi pensado primeiro para o celular (cartões grandes, campos altos).

## Páginas por perfil

Ver `web/visual.py` (`MENU`). Funcionário: início, chat, registrar ausência, meus atestados, mensagens, meus dados.
RH: início, fila, casos, alertas, chat de dados, mensagens, médicos e clínicas, modelos, colaboradores, dashboard,
tráfego. Gestor/TST/auditor: dashboard e mensagens. Admin: usuários, assuntos, agentes, tráfego, integrações,
parâmetros, agendamentos, saúde, histórico, restaurar.
