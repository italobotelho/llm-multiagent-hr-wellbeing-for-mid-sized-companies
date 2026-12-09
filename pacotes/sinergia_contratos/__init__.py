"""sinergia_contratos — envelope `sinergia/1` (seção 8), catálogo de ações e eventos.

Usado pelo A0 e pelos agentes simulados (e, depois, pelos reais) para validar o que vai e volta.
"""

from .catalogo import ACOES, ESTADOS, EVENTOS, acoes_do_agente
from .envelope import (
    Contexto,
    Correlacao,
    Decisao,
    Erro,
    Evento,
    Para,
    Resultado,
    Saida,
    Tarefa,
    nova_tarefa,
    resultado_para,
)

__all__ = [
    "ACOES",
    "ESTADOS",
    "EVENTOS",
    "acoes_do_agente",
    "Contexto",
    "Correlacao",
    "Decisao",
    "Erro",
    "Evento",
    "Para",
    "Resultado",
    "Saida",
    "Tarefa",
    "nova_tarefa",
    "resultado_para",
]
