"""agente_sim — agente simulado (A1, A2 ou A3, conforme a variável AGENTE).

Recebe TAREFAs do A0 em POST /tarefas e responde com modelos prontos (modo automático) ou espera
a pessoa escolher a resposta no console (modo manual). Não acessa o banco do SinergIA; guarda só
o próprio histórico num SQLite local (volume agentes_sim_dados).
"""
