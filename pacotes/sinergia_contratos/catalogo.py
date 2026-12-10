"""Catálogo de ações (seção 8.3), eventos (8.4) e estados do caso (10.5)."""

from __future__ import annotations

ESTADOS = [
    "NOVO",
    "RECEBIDO",
    "VALIDADO",
    "EM_VALIDACAO_RH",
    "SEM_PENDENCIAS",
    "DIVERGENCIA",
    "ESCALADO",
    "EM_ACOMPANHAMENTO",
    "ENCERRADO",
]

# ação: (agente, descrição, exemplo de payload)
ACOES: dict[str, tuple[str, str, dict]] = {
    "a1.conversar": (
        "A1",
        "Conversa sobre atestado sem anexo: pede o que falta",
        {"texto": "Preciso enviar meu atestado", "historico_resumo": ""},
    ),
    "a1.processar_documento": (
        "A1",
        "Lê o documento anexado no chat e devolve os campos para conferência",
        {"arquivo": {"url": "http://a0:8000/arquivos/1?token=...", "mime": "image/jpeg", "sha256": "..."}},
    ),
    "a1.confirmar": (
        "A1",
        "Registra o atestado conferido (ou corrigido) pelo funcionário no chat",
        {"atestado_confirmado": {"inicio": "2026-11-20", "dias": 2}, "campos_corrigidos": []},
    ),
    "a1.registrar_formulario": (
        "A1",
        "Registra o atestado digitado no formulário",
        {
            "formulario": {
                "tipo": "ATESTADO_MEDICO",
                "inicio": "2026-11-20",
                "dias": 2,
                "data_emissao": "2026-11-20",
                "profissional": {"nome": "Dra. Ana", "conselho": "CRM", "numero": "12345", "uf": "SP"},
                "clinica": "Clínica Exemplo",
            },
            "arquivo": None,
        },
    ),
    "a1.aplicar_decisao_rh": (
        "A1",
        "Aplica a decisão do RH na fila de validação",
        {"id_atestado": 1, "decisao": "validar", "motivo": None, "adicionar_a_lista": False},
    ),
    "a1.registrar_baixa_fisica": (
        "A1",
        "Registra o recebimento do original em papel",
        {"id_atestado": 1, "recebido_por": "rh", "data_hora": "2026-11-24T10:00:00-03:00"},
    ),
    "a2.responder": (
        "A2",
        "Responde pergunta de um assunto do A2 (F1–F5) com fontes",
        {
            "pergunta": "Posso dividir minhas férias?",
            "intencao": "F2",
            "perfil": "COLABORADOR",
            "historico_resumo": "",
        },
    ),
    "a2.orientar_epi": (
        "A2",
        "F6: aviso de troca/CA de EPI a partir de alerta.epi do A3",
        {"id_alerta": 901, "id_colaborador": 57, "id_epi": 12, "situacao": "vida_util_15d"},
    ),
    "a2.acompanhar_afastamento": (
        "A2",
        "F7: acolhimento e orientações exclusivas no retorno ao trabalho",
        {"id_caso": 99, "marco": "retorno", "dias": 30, "prazos_legais": ["exame_retorno"]},
    ),
    "a2.gerar_lembretes": (
        "A2",
        "Gera lembretes de pausa para a janela (fora do escopo do MVP, próxima fase)",
        {"janela": {"de": "...", "ate": "..."}},
    ),
    "a2.recomendar_beneficios": (
        "A2",
        "Recomendação mensal de benefícios (fora do escopo do MVP, próxima fase)",
        {"competencia": "2026-11-01"},
    ),
    "a3.abrir_acompanhamento": (
        "A3",
        "Abre o acompanhamento do atestado registrado (e-mail de confirmação e prazos)",
        {
            "id_caso": 1,
            "id_atestado": 1,
            "periodo": {"inicio": "...", "fim": "..."},
            "origem": "FORMULARIO",
            "situacao_validacao": "VALIDADO_AUTOMATICO",
        },
    ),
    "a3.avisar_evento": (
        "A3",
        "Avisa o funcionário de validação, rejeição, correção ou nova mensagem do RH",
        {"tipo": "validado", "id_caso": 1, "id_atestado": 1, "motivo": None},
    ),
    "a3.verificar_caso": (
        "A3",
        "Confere o ponto no período do atestado validado",
        {"id_caso": 1, "id_colaborador": 2, "periodo": {"inicio": "...", "fim": "..."}},
    ),
    "a3.rotina_diaria": (
        "A3",
        "Rotina diária: avisos antes do prazo e alertas depois",
        {"data_referencia": "2026-11-24"},
    ),
    "a3.consultar_dados": (
        "A3",
        "Pergunta de dados do chat do RH (SQL nas visões de relatório)",
        {"pergunta": "Qual o absenteísmo do mês?", "perfil": "RH"},
    ),
    "a3.consultar_alertas": ("A3", "Lista alertas para o chat do RH", {"perfil": "RH", "filtros": {}}),
}

EVENTOS = [
    "atestado.registrado",
    "atestado.em_validacao_rh",
    "atestado.decisao_rh",
    "atestado.invalido",
    "atestado.baixa_registrada",
    "solicitacao_epi.aberta",
    "prazo_legal",
    "alerta.sem_resposta",
    "mensagem_rh.nova",
]


def acoes_do_agente(agente: str) -> list[dict]:
    """Ações para o cartão do agente (GET /cartao)."""
    return [{"acao": a, "descricao": d, "exemplo": ex} for a, (ag, d, ex) in ACOES.items() if ag == agente]
