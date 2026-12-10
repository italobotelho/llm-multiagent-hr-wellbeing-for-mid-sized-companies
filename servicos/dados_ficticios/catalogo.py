"""Listas fixas da empresa fictícia Metalúrgica Horizonte S.A.

Quem usa: dados_ficticios.gerador. Nenhum nome de marca ou pessoa real.
"""

EMPRESA = {
    "razao_social": "Metalúrgica Horizonte S.A.",
    "nome_fantasia": "Metalúrgica Horizonte",
    "cnpj": "12345678000190",
}

MUNICIPIOS = [  # (nome, uf, código IBGE)
    ("Campinas", "SP", "3509502"),
    ("Hortolândia", "SP", "3519071"),
    ("Sumaré", "SP", "3552403"),
    ("Valinhos", "SP", "3556206"),
    ("Paulínia", "SP", "3536505"),
    ("Indaiatuba", "SP", "3520509"),
    ("Americana", "SP", "3501608"),
    ("Jundiaí", "SP", "3525904"),
]
# peso de cada município no endereço dos colaboradores
PESO_MUNICIPIO = [55, 12, 12, 6, 5, 5, 3, 2]

# área -> setores
AREAS = {
    "Produção": ["Usinagem", "Estamparia", "Soldagem", "Montagem e Pintura", "Fundição"],
    "Manutenção": ["Manutenção Mecânica", "Manutenção Elétrica"],
    "Qualidade e Engenharia": ["Controle de Qualidade", "Engenharia de Processos"],
    "Logística": ["Almoxarifado", "Expedição"],
    "Administrativo": ["Recursos Humanos", "Financeiro", "SESMT"],
}

# Quantas pessoas (aproximadamente) por setor — soma 400.
TAMANHO_SETOR = {
    "Usinagem": 48,
    "Estamparia": 40,
    "Soldagem": 38,
    "Montagem e Pintura": 46,
    "Fundição": 36,
    "Manutenção Mecânica": 26,
    "Manutenção Elétrica": 18,
    "Controle de Qualidade": 22,
    "Engenharia de Processos": 14,
    "Almoxarifado": 18,
    "Expedição": 24,
    "Recursos Humanos": 12,
    "Financeiro": 10,
    "SESMT": 8,
}

# cargo: (grau de risco NR-4, CBO fictício)
CARGOS = {
    "Operador de Torno CNC": (3, "7212-15"),
    "Operador de Fresadora": (3, "7212-10"),
    "Prensista": (4, "7224-15"),
    "Ferramenteiro": (3, "7210-05"),
    "Soldador": (4, "7243-15"),
    "Auxiliar de Soldagem": (3, "7243-05"),
    "Montador": (3, "7250-10"),
    "Pintor Industrial": (3, "7233-10"),
    "Fundidor": (4, "7221-10"),
    "Operador de Forno": (4, "7221-05"),
    "Mecânico de Manutenção": (3, "9113-05"),
    "Eletricista Industrial": (4, "9511-05"),
    "Técnico em Eletrônica": (3, "3132-15"),
    "Inspetor de Qualidade": (2, "3912-05"),
    "Técnico de Laboratório": (2, "3011-05"),
    "Engenheiro de Processos": (2, "2149-05"),
    "Projetista": (1, "3180-10"),
    "Almoxarife": (2, "4141-05"),
    "Operador de Empilhadeira": (3, "7822-20"),
    "Conferente": (2, "4141-10"),
    "Analista de RH": (1, "2524-05"),
    "Assistente Administrativo": (1, "4110-10"),
    "Analista Financeiro": (1, "2522-10"),
    "Técnico de Segurança do Trabalho": (2, "3516-05"),
    "Supervisor de Produção": (2, "3911-25"),
}

# setor -> [(cargo, peso)]
CARGOS_SETOR = {
    "Usinagem": [
        ("Operador de Torno CNC", 5),
        ("Operador de Fresadora", 4),
        ("Ferramenteiro", 2),
        ("Supervisor de Produção", 1),
    ],
    "Estamparia": [("Prensista", 6), ("Ferramenteiro", 2), ("Supervisor de Produção", 1)],
    "Soldagem": [("Soldador", 6), ("Auxiliar de Soldagem", 3), ("Supervisor de Produção", 1)],
    "Montagem e Pintura": [("Montador", 6), ("Pintor Industrial", 3), ("Supervisor de Produção", 1)],
    "Fundição": [("Fundidor", 5), ("Operador de Forno", 3), ("Supervisor de Produção", 1)],
    "Manutenção Mecânica": [("Mecânico de Manutenção", 6), ("Técnico em Eletrônica", 1)],
    "Manutenção Elétrica": [("Eletricista Industrial", 5), ("Técnico em Eletrônica", 2)],
    "Controle de Qualidade": [("Inspetor de Qualidade", 5), ("Técnico de Laboratório", 2)],
    "Engenharia de Processos": [("Engenheiro de Processos", 3), ("Projetista", 2)],
    "Almoxarifado": [("Almoxarife", 4), ("Operador de Empilhadeira", 2), ("Conferente", 1)],
    "Expedição": [("Conferente", 3), ("Operador de Empilhadeira", 3)],
    "Recursos Humanos": [("Analista de RH", 3), ("Assistente Administrativo", 2)],
    "Financeiro": [("Analista Financeiro", 3), ("Assistente Administrativo", 1)],
    "SESMT": [("Técnico de Segurança do Trabalho", 3), ("Assistente Administrativo", 1)],
}

SETORES_ADMINISTRATIVOS = {"Recursos Humanos", "Financeiro", "SESMT", "Engenharia de Processos"}
JORNADAS = [("06:00", "15:00"), ("07:00", "16:00"), ("08:00", "17:00"), ("14:00", "23:00")]

# EPI: (nome, vida útil em dias, NR)
EPIS = [
    ("Capacete de segurança", 730, "NR-6"),
    ("Óculos de proteção", 180, "NR-6"),
    ("Protetor auricular tipo plug", 30, "NR-6"),
    ("Protetor auricular tipo concha", 365, "NR-6"),
    ("Luva de vaqueta", 60, "NR-6"),
    ("Luva nitrílica", 30, "NR-6"),
    ("Luva isolante classe 0", 180, "NR-10"),
    ("Botina de segurança com biqueira", 365, "NR-6"),
    ("Botina isolante", 365, "NR-10"),
    ("Máscara PFF2", 15, "NR-6"),
    ("Respirador semifacial", 180, "NR-6"),
    ("Máscara de solda", 730, "NR-6"),
    ("Avental de raspa", 180, "NR-6"),
    ("Perneira de raspa", 180, "NR-6"),
    ("Mangote de raspa", 180, "NR-6"),
    ("Cinto paraquedista", 730, "NR-35"),
    ("Talabarte duplo", 730, "NR-35"),
    ("Protetor facial", 365, "NR-12"),
    ("Creme protetor", 30, "NR-6"),
    ("Uniforme antichama", 365, "NR-10"),
]

# cargo -> EPIs obrigatórios
EPI_BASICO = ["Óculos de proteção", "Protetor auricular tipo plug", "Botina de segurança com biqueira"]
EPI_CARGO = {
    "Operador de Torno CNC": EPI_BASICO + ["Luva de vaqueta", "Protetor facial"],
    "Operador de Fresadora": EPI_BASICO + ["Luva de vaqueta", "Protetor facial"],
    "Prensista": EPI_BASICO + ["Luva de vaqueta", "Protetor auricular tipo concha"],
    "Ferramenteiro": EPI_BASICO + ["Luva de vaqueta"],
    "Soldador": EPI_BASICO
    + [
        "Máscara de solda",
        "Avental de raspa",
        "Perneira de raspa",
        "Mangote de raspa",
        "Respirador semifacial",
    ],
    "Auxiliar de Soldagem": EPI_BASICO + ["Avental de raspa", "Luva de vaqueta", "Máscara PFF2"],
    "Montador": EPI_BASICO + ["Luva de vaqueta", "Capacete de segurança"],
    "Pintor Industrial": EPI_BASICO + ["Respirador semifacial", "Luva nitrílica", "Creme protetor"],
    "Fundidor": EPI_BASICO
    + ["Uniforme antichama", "Protetor facial", "Avental de raspa", "Perneira de raspa"],
    "Operador de Forno": EPI_BASICO + ["Uniforme antichama", "Protetor facial", "Luva de vaqueta"],
    "Mecânico de Manutenção": EPI_BASICO
    + ["Luva de vaqueta", "Cinto paraquedista", "Talabarte duplo", "Capacete de segurança"],
    "Eletricista Industrial": [
        "Óculos de proteção",
        "Botina isolante",
        "Luva isolante classe 0",
        "Uniforme antichama",
        "Capacete de segurança",
        "Cinto paraquedista",
        "Talabarte duplo",
    ],
    "Técnico em Eletrônica": ["Óculos de proteção", "Botina isolante", "Luva isolante classe 0"],
    "Inspetor de Qualidade": [
        "Óculos de proteção",
        "Protetor auricular tipo plug",
        "Botina de segurança com biqueira",
    ],
    "Técnico de Laboratório": ["Óculos de proteção", "Luva nitrílica", "Máscara PFF2"],
    "Engenheiro de Processos": ["Óculos de proteção", "Protetor auricular tipo plug"],
    "Projetista": ["Óculos de proteção"],
    "Almoxarife": ["Botina de segurança com biqueira", "Luva de vaqueta"],
    "Operador de Empilhadeira": EPI_BASICO + ["Capacete de segurança"],
    "Conferente": ["Botina de segurança com biqueira", "Luva de vaqueta"],
    "Técnico de Segurança do Trabalho": [
        "Óculos de proteção",
        "Protetor auricular tipo plug",
        "Capacete de segurança",
        "Botina de segurança com biqueira",
    ],
    "Supervisor de Produção": EPI_BASICO + ["Capacete de segurança"],
}

# treinamento: (NR, carga horária, validade em meses ou None)
TREINAMENTOS = {
    "Integração de Segurança": (None, 4, None),
    "NR-6 Uso correto de EPI": ("NR-6", 2, 12),
    "NR-10 Segurança em Eletricidade (Básico)": ("NR-10", 40, 24),
    "NR-12 Segurança em Máquinas": ("NR-12", 8, 24),
    "NR-35 Trabalho em Altura": ("NR-35", 8, 24),
    "NR-33 Espaços Confinados": ("NR-33", 16, 12),
    "NR-11 Operação de Empilhadeira": ("NR-11", 16, 12),
    "NR-23 Brigada de Incêndio": ("NR-23", 8, 12),
    "NR-17 Ergonomia": ("NR-17", 4, 24),
    "Primeiros Socorros": (None, 8, 12),
}
TREIN_PRODUCAO = ["Integração de Segurança", "NR-6 Uso correto de EPI", "NR-12 Segurança em Máquinas"]
TREIN_CARGO = {
    "Eletricista Industrial": [
        "Integração de Segurança",
        "NR-6 Uso correto de EPI",
        "NR-10 Segurança em Eletricidade (Básico)",
        "NR-35 Trabalho em Altura",
    ],
    "Técnico em Eletrônica": [
        "Integração de Segurança",
        "NR-6 Uso correto de EPI",
        "NR-10 Segurança em Eletricidade (Básico)",
    ],
    "Mecânico de Manutenção": TREIN_PRODUCAO + ["NR-35 Trabalho em Altura", "NR-33 Espaços Confinados"],
    "Operador de Empilhadeira": [
        "Integração de Segurança",
        "NR-6 Uso correto de EPI",
        "NR-11 Operação de Empilhadeira",
    ],
    "Técnico de Segurança do Trabalho": [
        "Integração de Segurança",
        "NR-23 Brigada de Incêndio",
        "Primeiros Socorros",
        "NR-35 Trabalho em Altura",
    ],
    "Analista de RH": ["Integração de Segurança", "NR-17 Ergonomia"],
    "Assistente Administrativo": ["Integração de Segurança", "NR-17 Ergonomia"],
    "Analista Financeiro": ["Integração de Segurança", "NR-17 Ergonomia"],
    "Projetista": ["Integração de Segurança", "NR-17 Ergonomia"],
    "Engenheiro de Processos": ["Integração de Segurança", "NR-12 Segurança em Máquinas"],
}

# benefício: (categoria, descrição, custo mensal, elegibilidade, % de adesão)
BENEFICIOS = {
    "Plano de saúde": (
        "Saúde",
        "Plano de saúde coletivo com coparticipação, extensível a dependentes.",
        85.0,
        "Todos após 90 dias",
        0.86,
    ),
    "Plano odontológico": (
        "Saúde",
        "Cobertura odontológica básica para o titular e dependentes.",
        18.0,
        "Todos",
        0.55,
    ),
    "Vale-alimentação": ("Alimentação", "Crédito mensal para compras em supermercados.", 0.0, "Todos", 0.92),
    "Vale-refeição": (
        "Alimentação",
        "Crédito diário para refeições fora da fábrica (setores administrativos).",
        0.0,
        "Administrativo",
        0.15,
    ),
    "Vale-transporte": (
        "Mobilidade",
        "Transporte público entre casa e trabalho, com desconto de até 6% do salário.",
        0.0,
        "Todos",
        0.48,
    ),
    "Fretado": (
        "Mobilidade",
        "Ônibus fretado nas rotas de Campinas, Hortolândia e Sumaré.",
        0.0,
        "Turnos de produção",
        0.30,
    ),
    "Seguro de vida em grupo": ("Proteção", "Seguro de vida coletivo pago pela empresa.", 0.0, "Todos", 1.0),
    "Auxílio-creche": (
        "Família",
        "Reembolso de creche para filhos até 5 anos e 11 meses.",
        0.0,
        "Com dependentes",
        0.12,
    ),
    "Convênio farmácia": ("Saúde", "Desconto em medicamentos com desconto em folha.", 0.0, "Todos", 0.40),
    "Convênio com academias": (
        "Bem-estar",
        "Mensalidade reduzida em academias parceiras da região.",
        39.9,
        "Todos",
        0.18,
    ),
    "Programa de apoio psicológico": (
        "Bem-estar",
        "Atendimento psicológico gratuito e sigiloso por telefone ou vídeo.",
        0.0,
        "Todos",
        0.0,
    ),
    "Bolsa de estudos": (
        "Educação",
        "Até 50% da mensalidade de cursos técnicos e de graduação.",
        0.0,
        "Após 1 ano",
        0.06,
    ),
    "Previdência complementar": (
        "Futuro",
        "Plano de previdência com contrapartida da empresa até 4%.",
        0.0,
        "Todos",
        0.22,
    ),
    "Folga de aniversário": ("Bem-estar", "Um dia de folga no mês do aniversário.", 0.0, "Todos", 1.0),
    "Ginástica laboral": (
        "Bem-estar",
        "Sessões de 10 minutos no início de cada turno.",
        0.0,
        "Produção",
        0.0,
    ),
}

TIPOS_PAUSA = [
    ("Alongamento", "Alongue braços, punhos e costas por alguns minutos.", 5, 120),
    ("Hidratação", "Beba um copo de água.", 1, 90),
    ("Descanso visual", "Olhe para longe por 20 segundos (regra 20-20-20).", 1, 60),
    ("Pausa térmica", "Pausa em local fresco para quem trabalha perto de fornos.", 10, 60),
    ("Respiração", "Três minutos de respiração lenta.", 3, 180),
]

CLINICAS = [
    "Clínica Saúde Integrada Campinas",
    "Centro Médico Vila Industrial",
    "Policlínica Taquaral",
    "Clínica Odontológica Sorriso Pleno",
    "Pronto Atendimento Ouro Verde",
    "Clínica do Trabalhador Horizonte",
    "Hospital Dia Barão Geraldo",
    "Centro Odontológico Cambuí",
    "Clínica Bem Viver Sumaré",
    "UBS Jardim Florence (fictícia)",
    "Clínica Ortopédica Castelo",
    "Centro Clínico Hortolândia",
    "Clínica Pediátrica Primavera",
    "Instituto de Olhos Guanabara",
    "Clínica Respira Valinhos",
]
CLINICAS_FORA_DA_LISTA = ["Clínica Nova Esperança", "Consultório Dr. Silveira", "Clínica São Lucas do Norte"]

VACINAS = [
    ("Influenza", "Dose anual", 12),
    ("Hepatite B", "3ª dose", None),
    ("Dupla adulto (dT)", "Reforço", 120),
]
