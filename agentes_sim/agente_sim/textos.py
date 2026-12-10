"""Textos fictícios usados para preencher os modelos (respostas do A2, avisos do A3)."""

RESPOSTAS_A2 = {
    "F1": (
        "Faça uma pausa de 5 minutos a cada 2 horas: alongue punhos, ombros e costas e beba água. "
        "Você pode ligar os lembretes de pausa em Meus dados.",
        "Programa de Ergonomia — PE-01 (fictício), item 3",
    ),
    "F2": (
        "Sim. As férias podem ser divididas em até 3 períodos, desde que um deles tenha pelo menos 14 dias corridos "
        "e os outros pelo menos 5 dias cada. Combine as datas com seu gestor com 30 dias de antecedência.",
        "Política de Férias da Metalúrgica Horizonte — POL-RH-07 (fictícia), seção 2; CLT art. 134 §1º",
    ),
    "F3": (
        "Os treinamentos obrigatórios do seu cargo aparecem na sua ficha. A reciclagem de NR-35 vale por 2 anos; "
        "o SESMT abre turmas todo mês.",
        "Matriz de Treinamentos MT-02 (fictícia)",
    ),
    "F4": (
        "O exame periódico é agendado pelo SESMT. Para cargos de risco 3 e 4 ele é anual; para os demais, a cada 2 anos.",
        "PCMSO da Metalúrgica Horizonte (fictício), seção 5",
    ),
    "F5": (
        "Troque o EPI sempre que estiver danificado ou no prazo indicado no almoxarifado. Nunca use EPI com defeito.",
        "Procedimento de EPI PI-EPI-03 (fictício)",
    ),
}
RESPOSTA_PADRAO = (
    "Encontrei esta orientação geral nos documentos da empresa: procure o RH para os detalhes do seu caso.",
    "Manual do Colaborador (fictício)",
)

# tipo do evento → (título, texto)
AVISOS_A3 = {
    "em_analise": (
        "Atestado nº {id_atestado} em análise",
        "{nome}, seu atestado nº {id_atestado} está em análise pelo RH. Você recebe um aviso quando terminar.",
    ),
    "validado": (
        "Atestado nº {id_atestado} validado",
        "{nome}, seu atestado nº {id_atestado} foi validado pelo RH. Melhoras!",
    ),
    "validar": (
        "Atestado nº {id_atestado} validado",
        "{nome}, seu atestado nº {id_atestado} foi validado pelo RH. Melhoras!",
    ),
    "rejeitado": (
        "Atestado nº {id_atestado} não aceito",
        "{nome}, seu atestado nº {id_atestado} não foi aceito. Motivo: {motivo}.",
    ),
    "rejeitar": (
        "Atestado nº {id_atestado} não aceito",
        "{nome}, seu atestado nº {id_atestado} não foi aceito. Motivo: {motivo}.",
    ),
    "correcao_pedida": (
        "Correção pedida no atestado nº {id_atestado}",
        "{nome}, o RH pediu uma correção no atestado nº {id_atestado}: {motivo}. Envie de novo pelo SinergIA.",
    ),
    "pedir_correcao": (
        "Correção pedida no atestado nº {id_atestado}",
        "{nome}, o RH pediu uma correção no atestado nº {id_atestado}: {motivo}. Envie de novo pelo SinergIA.",
    ),
    "nova_mensagem_rh": (
        "Nova mensagem do RH",
        '{nome}, você tem uma nova mensagem do RH sobre "{assunto}". Abra Mensagens no SinergIA.',
    ),
}
AVISO_PADRAO = ("Atualização do SinergIA", "{nome}, há uma atualização no seu caso.")
