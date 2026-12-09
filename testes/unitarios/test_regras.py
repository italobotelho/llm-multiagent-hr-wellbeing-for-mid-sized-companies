"""Regras do A0 como dados: máquina de estados, tabela evento → ações, roteamento, proteção, cifra."""

import pytest
from a0.casos import estados, eventos
from a0.roteamento import assuntos, classificar
from sinergia_comum import cifra
from sinergia_comum.protecao import remover_dados_sensiveis

PERMITIDAS = [
    ("NOVO", "RECEBIDO", "A1"),
    ("RECEBIDO", "NOVO", "A1"),
    ("RECEBIDO", "VALIDADO", "A1"),
    ("RECEBIDO", "EM_VALIDACAO_RH", "A1"),
    ("NOVO", "VALIDADO", "A1"),
    ("NOVO", "EM_VALIDACAO_RH", "A1"),
    ("EM_VALIDACAO_RH", "VALIDADO", "A1"),
    ("EM_VALIDACAO_RH", "NOVO", "A1"),
    ("EM_VALIDACAO_RH", "ENCERRADO", "A1"),
    ("VALIDADO", "SEM_PENDENCIAS", "A3"),
    ("VALIDADO", "DIVERGENCIA", "A3"),
    ("DIVERGENCIA", "ESCALADO", "A0"),
    ("SEM_PENDENCIAS", "EM_ACOMPANHAMENTO", "A0"),
    ("ESCALADO", "EM_ACOMPANHAMENTO", "RH"),
    ("EM_ACOMPANHAMENTO", "ESCALADO", "A0"),
    ("EM_ACOMPANHAMENTO", "ENCERRADO", "AGENDADOR"),
    ("RECEBIDO", "ESCALADO", "AGENDADOR"),
]


@pytest.mark.parametrize("de,para,quem", PERMITIDAS)
def test_transicao_permitida(de, para, quem):
    assert estados.permitida(de, para, quem)


def test_tabela_tem_exatamente_as_transicoes_da_especificacao():
    assert {(d, p) for d, p, _ in PERMITIDAS} | {(None, "NOVO")} == set(estados.TRANSICOES)


@pytest.mark.parametrize(
    "de,para,quem",
    [
        ("NOVO", "ENCERRADO", "A1"),
        ("NOVO", "VALIDADO", "A3"),
        ("VALIDADO", "SEM_PENDENCIAS", "A1"),
        ("ENCERRADO", "NOVO", "A1"),
        ("DIVERGENCIA", "ESCALADO", "A3"),
        ("ESCALADO", "EM_ACOMPANHAMENTO", "A0"),
    ],
)
def test_transicao_proibida(de, para, quem):
    assert not estados.permitida(de, para, quem)


def _ctx(estado="VALIDADO", **dados):
    caso = {
        "id_caso": 7,
        "id_colaborador": 2,
        "origem": "FORMULARIO",
        "estado": estado,
        "id_atestado": 99,
        "situacao_validacao": "VALIDADO_AUTOMATICO",
        "dados_atestado": {"inicio": "2026-11-20", "fim": "2026-11-21"},
        "motivo_decisao_rh": "falta assinatura",
    }
    return {"caso": caso, "resultado": {"id_mensagem": "r1"}, "tarefa": {}}


def _nomes(tipo, ctx, **dados):
    return [(r.tipo, r.nome) for r, _ in eventos.reacoes({"tipo": tipo, "dados": dados}, ctx)]


def test_evento_registrado_validado_chama_a3_duas_vezes():
    assert _nomes("atestado.registrado", _ctx("VALIDADO")) == [
        ("agente", "a3.abrir_acompanhamento"),
        ("agente", "a3.verificar_caso"),
    ]


def test_evento_registrado_em_validacao_so_abre_acompanhamento():
    assert _nomes("atestado.registrado", _ctx("EM_VALIDACAO_RH")) == [("agente", "a3.abrir_acompanhamento")]


def test_evento_em_validacao_rh():
    assert _nomes("atestado.em_validacao_rh", _ctx("EM_VALIDACAO_RH")) == [
        ("interna", "notificar_fila_rh"),
        ("agente", "a3.avisar_evento"),
    ]
    _, p = eventos.reacoes({"tipo": "atestado.em_validacao_rh", "dados": {}}, _ctx("EM_VALIDACAO_RH"))[1]
    assert p["tipo"] == "em_analise" and p["id_atestado"] == 99


@pytest.mark.parametrize(
    "decisao,tipo,verifica",
    [
        ("validar", "validado", True),
        ("rejeitar", "rejeitado", False),
        ("pedir_correcao", "correcao_pedida", False),
    ],
)
def test_evento_decisao_rh(decisao, tipo, verifica):
    estado = {"validar": "VALIDADO", "rejeitar": "ENCERRADO", "pedir_correcao": "NOVO"}[decisao]
    r = eventos.reacoes({"tipo": "atestado.decisao_rh", "dados": {"decisao": decisao}}, _ctx(estado))
    assert (
        r[0][0].nome == "a3.avisar_evento"
        and r[0][1]["tipo"] == tipo
        and r[0][1]["motivo"] == "falta assinatura"
    )
    assert ("a3.verificar_caso" in [x.nome for x, _ in r]) is verifica


@pytest.mark.parametrize(
    "evento,esperado",
    [
        ("atestado.invalido", [("interna", "manter_novo")]),
        ("atestado.baixa_registrada", [("interna", "registrar_baixa")]),
        ("solicitacao_epi.aberta", [("interna", "avisar_tst")]),
        ("prazo_legal", [("interna", "escalar_rh")]),
        ("alerta.sem_resposta", [("interna", "reescalar")]),
        ("mensagem_rh.nova", [("agente", "a3.avisar_evento")]),
    ],
)
def test_demais_linhas_da_tabela(evento, esperado):
    assert _nomes(evento, _ctx()) == esperado


def test_toda_reacao_interna_existe_e_todo_evento_do_catalogo_tem_linha():
    from a0.casos.processador import INTERNAS
    from sinergia_contratos import EVENTOS

    assert set(eventos.EVENTOS) == set(EVENTOS)
    assert {r.nome for lista in eventos.EVENTOS.values() for r in lista if r.tipo == "interna"} <= set(
        INTERNAS
    )


# ------------------------------------------------------------------ roteamento
ASSUNTOS = [
    {
        "id_assunto": 1,
        "nome": "Mensagem sensível",
        "palavras_chave": ["não aguento", "assédio"],
        "ativo": True,
        "intencao": "SENSIVEL",
        "descricao": "",
        "exemplos": [],
        "ordem": 1,
    },
    {
        "id_assunto": 2,
        "nome": "Atestado",
        "palavras_chave": ["atestado"],
        "ativo": True,
        "intencao": "ATESTADO",
        "descricao": "",
        "exemplos": [],
        "ordem": 2,
    },
    {
        "id_assunto": 3,
        "nome": "Férias e benefícios",
        "palavras_chave": ["férias", "plano de saúde"],
        "ativo": True,
        "intencao": "F2",
        "descricao": "",
        "exemplos": [],
        "ordem": 20,
    },
    {
        "id_assunto": 4,
        "nome": "Procedimentos",
        "palavras_chave": ["nr-"],
        "ativo": True,
        "intencao": "F3",
        "descricao": "",
        "exemplos": [],
        "ordem": 30,
    },
    {
        "id_assunto": 5,
        "nome": "Saúde ocupacional",
        "palavras_chave": ["aso"],
        "ativo": True,
        "intencao": "F4",
        "descricao": "",
        "exemplos": [],
        "ordem": 40,
    },
    {
        "id_assunto": 6,
        "nome": "Inativo",
        "palavras_chave": ["academia"],
        "ativo": False,
        "intencao": "F2",
        "descricao": "",
        "exemplos": [],
        "ordem": 50,
    },
]


@pytest.fixture
def cache(monkeypatch):
    import time

    for a in ASSUNTOS:
        a["_padroes"] = [(p, assuntos._padrao(p)) for p in a["palavras_chave"]]
    monkeypatch.setitem(assuntos._cache, "assuntos", ASSUNTOS)
    monkeypatch.setitem(assuntos._cache, "quando", time.monotonic())
    monkeypatch.setenv("SINERGIA_LLM_FALSO", "1")
    monkeypatch.setattr(
        "a0.llm.config",
        lambda: {
            "chave": "",
            "ativo": True,
            "modelo_rapido": "x",
            "modelo_principal": "y",
            "url_base": "",
            "tempo_limite_s": 1,
        },
    )


def test_normalizar():
    assert assuntos.normalizar("  Não AGUENTO,   mais!! ") == "nao aguento mais"


@pytest.mark.parametrize(
    "texto,assunto",
    [
        ("Posso dividir minhas FÉRIAS?", 3),
        ("quero mandar o atestado", 2),
        ("não aguento mais o atestado", 1),
        ("qual o treinamento de NR-35?", 4),
        ("preciso do meu ASO", 5),
    ],
)
def test_palavra_chave(cache, texto, assunto):
    r = classificar.classificar(texto)
    assert r.como == "palavra" and r.assunto["id_assunto"] == assunto


def test_palavra_inteira_e_assunto_inativo(cache):
    assert classificar.classificar("é o caso de hoje").como == "menu"  # "aso" dentro de "caso" não conta
    assert classificar.classificar("tem convênio com academia?").como == "menu"  # assunto inativo e LLM falso


def test_anexo_e_botao(cache):
    assert classificar.classificar("", anexo=True).assunto["intencao"] == "ATESTADO"
    assert classificar.classificar("", id_assunto_botao=4).como == "botao"


def test_llm_indisponivel_cai_no_menu_com_aviso(cache, monkeypatch):
    from a0 import llm

    def falha(*a, **k):
        raise llm.LLMIndisponivel("cota esgotada")

    monkeypatch.setattr(llm, "classificar_assunto", falha)
    assert classificar.classificar("frase sem palavra").como == "llm_indisponivel"


def test_llm_escolhe_assunto(cache, monkeypatch):
    from a0 import llm

    monkeypatch.setattr(
        llm,
        "classificar_assunto",
        lambda t, a: (llm.ClassificacaoAssunto(id_assunto=3, confianca=0.9, motivo="benefício"), "m"),
    )
    r = classificar.classificar("tem convênio com academia?")
    assert r.como == "llm" and r.assunto["id_assunto"] == 3 and r.usou_llm
    monkeypatch.setattr(
        llm,
        "classificar_assunto",
        lambda t, a: (llm.ClassificacaoAssunto(id_assunto=3, confianca=0.2, motivo="?"), "m"),
    )
    assert classificar.classificar("tem convênio com academia?").como == "menu"


# ------------------------------------------------------------------ proteção e cifra
@pytest.mark.parametrize(
    "entrada,esperado",
    [
        ("meu cpf 123.456.789-09 ok", "meu cpf [CPF removido] ok"),
        ("CPF 12345678909", "CPF [CPF removido]"),
        ("minha senha é abc123", "minha senha: [removida]"),
        ("password: xyz", "password: [removida]"),
        ("telefone 19 99999-1234", "telefone [telefone removido]"),
        (
            "contato (11) 98765-4321 ou carla@empresa.com.br",
            "contato [telefone removido] ou [e-mail removido]",
        ),
        (
            "atestado CID-10: F41.1 e M54.5, benefício B91",
            "atestado [CID removido] e [CID removido], benefício B91",
        ),
        (
            "diagnostico f32.1 e F321 ou F41, protocolo 20261209 e ref EPI-Q046",
            "diagnostico [CID removido] e [CID removido] ou [CID removido], protocolo 20261209 e ref EPI-Q046",
        ),
    ],
)
def test_remove_cpf_e_senha(entrada, esperado):
    assert remover_dados_sensiveis(entrada) == esperado


def test_cifra_ida_e_volta_e_mascara():
    c = cifra.cifrar("gsk_segredo_muito_grande")
    assert c != "gsk_segredo_muito_grande" and cifra.decifrar(c) == "gsk_segredo_muito_grande"
    assert cifra.mascarar("gsk_segredo_muito_grande") == "gsk_…ande"


def test_tokens_assinados():
    from a0 import seguranca

    t = seguranca.gerar("arquivo", 5, 60)
    assert (
        seguranca.conferir("arquivo", 5, t)
        and not seguranca.conferir("arquivo", 6, t)
        and not seguranca.conferir("lida", 5, t)
    )
    assert not seguranca.conferir("arquivo", 5, seguranca.gerar("arquivo", 5, -10))
