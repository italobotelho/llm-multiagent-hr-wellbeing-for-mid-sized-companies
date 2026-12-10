"""Testes dos dados fictícios (seção 7.4): contagens, coerência e padrões plantados."""

import pytest
from dados_ficticios import semear
from dados_ficticios.gerador import CASOS_A0, PADROES
from dados_ficticios.util import cpf_valido
from psycopg import errors
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from ..banco.conftest import _banco_no_ar, engine  # noqa: F401  (fixture de sessão)


def um(sql: str, **p):
    with engine().connect() as con:
        return con.execute(text(sql), p).scalar()


def todos(sql: str, **p):
    with engine().connect() as con:
        return con.execute(text(sql), p).all()


# ------------------------------------------------------------------ contagens
@pytest.mark.parametrize(
    "sql,esperado",
    [
        ("SELECT count(*) FROM cadastro.empresa", 1),
        ("SELECT count(*) FROM cadastro.area", 5),
        ("SELECT count(*) FROM cadastro.setor", 14),
        ("SELECT count(*) FROM cadastro.setor WHERE id_gestor IS NOT NULL", 14),
        ("SELECT count(*) FROM cadastro.cargo", 25),
        ("SELECT count(*) FROM cadastro.colaborador", 400),
        ("SELECT count(*) FROM cadastro.colaborador WHERE situacao = 'ATIVO'", 380),
        ("SELECT count(*) FROM cadastro.colaborador WHERE situacao = 'DESLIGADO'", 20),
        ("SELECT count(*) FROM cadastro.epi", 20),
        ("SELECT count(*) FROM cadastro.beneficio", 15),
        ("SELECT count(*) FROM cadastro.profissional_saude", 40),
        ("SELECT count(*) FROM cadastro.clinica", 15),
        # histórico do A0 gerado pelo seed (os testes de integração criam mais casos depois)
        ("SELECT count(*) FROM orquestracao.caso WHERE id_caso <= 30", 30),
        ("SELECT count(*) FROM orquestracao.caso WHERE id_caso <= 30 AND estado = 'EM_VALIDACAO_RH'", 5),
        ("SELECT count(*) FROM orquestracao.caso WHERE id_caso <= 30 AND estado = 'ESCALADO'", 3),
        ("SELECT count(*) FROM orquestracao.conversa_humana WHERE id_conversa_humana <= 10", 10),
        ("SELECT count(*) FROM configuracao.assunto WHERE fixo", 4),
        ("SELECT count(*) FROM configuracao.agente", 3),
    ],
)
def test_contagens(sql, esperado):
    assert um(sql) == esperado


def test_volumes_aproximados():
    assert 1500 <= um("SELECT count(*) FROM afastamento.atestado") <= 3500
    assert um("SELECT count(*) FROM cadastro.registro_ponto") > 30000
    assert 150 <= um(
        "SELECT count(*) FROM orquestracao.entrega WHERE id_saida_origem LIKE 'seed%' OR id_entrega <= 200"
    )
    assert um("SELECT count(*) FROM orquestracao.conversa_humana WHERE NOT lida_rh") >= 3
    assert um("SELECT count(DISTINCT tipo) FROM afastamento.atestado") == 4


def test_absenteismo_medio_perto_de_3_e_meio():
    media = um("SELECT avg(absenteismo_pct) FROM relatorio.vw_absenteismo_mensal WHERE nivel = 'EMPRESA'")
    assert 2.5 <= float(media) <= 4.5
    pico = um("""SELECT avg(absenteismo_pct) FROM relatorio.vw_absenteismo_mensal
                 WHERE nivel = 'EMPRESA' AND extract(month FROM competencia) IN (5, 6, 7)""")
    assert float(pico) > float(media)


# ------------------------------------------------------------------ coerência
def test_cpf_unico_e_valido():
    cpfs = [r[0] for r in todos("SELECT cpf FROM cadastro.colaborador")]
    assert len(cpfs) == len(set(cpfs))
    assert all(cpf_valido(c) for c in cpfs)


def test_toda_matricula_tem_usuario():
    assert (
        um("""SELECT count(*) FROM cadastro.colaborador c
                 LEFT JOIN cadastro.usuario u ON u.login = c.matricula::text AND u.id_colaborador = c.id_colaborador
                 WHERE u.id_usuario IS NULL""")
        == 0
    )
    assert um("SELECT count(*) FROM cadastro.colaborador WHERE matricula <> 10000 + id_colaborador") == 0


def test_usuarios_especiais():
    linhas = dict(todos("SELECT login, perfil FROM cadastro.usuario WHERE id_colaborador IS NULL"))
    for login, perfil in [
        ("admin", "ADMIN"),
        ("rh", "RH"),
        ("gestor", "GESTOR"),
        ("tst", "TST"),
        ("auditor", "AUDITOR"),
    ]:
        assert linhas[login] == perfil
    assert (
        um("""SELECT s.nome FROM cadastro.usuario_setor us JOIN cadastro.usuario u USING (id_usuario)
                 JOIN cadastro.setor s USING (id_setor) WHERE u.login = 'gestor'""")
        == "Montagem e Pintura"
    )
    assert um("SELECT count(*) FROM cadastro.usuario WHERE perfil = 'GESTOR'") == 14


def test_senha_padrao_funciona():
    from argon2 import PasswordHasher

    h = um("SELECT senha_hash FROM cadastro.usuario WHERE login = '10002'")
    assert PasswordHasher().verify(h, "1234")


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT count(*) FROM afastamento.atestado WHERE fim < inicio OR dias <> fim - inicio + 1",
        "SELECT count(*) FROM cadastro.ferias WHERE fim < inicio",
        "SELECT count(*) FROM cadastro.periodo_aquisitivo WHERE fim <= inicio OR limite_concessivo <= fim",
        "SELECT count(*) FROM cadastro.exame_colaborador WHERE data_vencimento < data_realizacao",
        "SELECT count(*) FROM cadastro.colaborador WHERE data_desligamento < data_admissao",
        "SELECT count(*) FROM cadastro.colaborador WHERE data_admissao < data_nascimento + interval '18 years'",
        "SELECT count(*) FROM cadastro.colaborador WHERE age(public.hoje_sistema(), data_nascimento) NOT BETWEEN interval '18 years' AND interval '65 years'",
        "SELECT count(*) FROM apoio.entrega_epi WHERE data_troca_prevista <= data_entrega",
        "SELECT count(*) FROM cadastro.registro_ponto WHERE NOT (entrada < saida_almoco AND saida_almoco < volta_almoco)",
        "SELECT count(*) FROM orquestracao.caso_transicao t JOIN orquestracao.caso c USING (id_caso) WHERE t.ocorrido_em < c.aberto_em",
        """SELECT count(*) FROM cadastro.registro_ponto p JOIN cadastro.colaborador c USING (id_colaborador)
       WHERE p.data < c.data_admissao OR p.data > COALESCE(c.data_desligamento, p.data)""",
        """SELECT count(*) FROM (SELECT a.id_colaborador FROM cadastro.ferias a JOIN cadastro.ferias b
       ON a.id_colaborador = b.id_colaborador AND a.id_ferias < b.id_ferias AND a.inicio <= b.fim AND b.inicio <= a.fim) x""",
    ],
)
def test_datas_coerentes(sql):
    assert um(sql) == 0


def test_caso_bate_com_o_ultimo_estado_da_linha_do_tempo():
    assert (
        um("""SELECT count(*) FROM orquestracao.caso c JOIN LATERAL (
                   SELECT para FROM orquestracao.caso_transicao t WHERE t.id_caso = c.id_caso AND t.aceita
                   ORDER BY ocorrido_em DESC, id_transicao DESC LIMIT 1) u ON true WHERE u.para <> c.estado""")
        == 0
    )


def test_fila_do_rh_tem_divergencias_diferentes():
    tipos = [
        r[0]
        for r in todos("""SELECT DISTINCT d ->> 'tipo' FROM orquestracao.caso,
                                    jsonb_array_elements(divergencias) d WHERE estado = 'EM_VALIDACAO_RH' AND id_caso <= 30""")
    ]
    assert len(tipos) == 5
    esperados = {d for _, e, _, d in CASOS_A0 if e == "EM_VALIDACAO_RH"}
    assert set(tipos) == esperados


def test_nenhum_cid_no_banco():
    assert (
        um(
            "SELECT count(*) FROM information_schema.columns WHERE (column_name = 'cid' OR column_name ILIKE 'cid\\_%' OR column_name ILIKE '%\\_cid') "
            "AND table_schema IN ('cadastro','afastamento','orquestracao','relatorio')"
        )
        == 0
    )


# ------------------------------------------------------------------ padrões plantados (7.3)
def test_a3_1_ponto_durante_afastamento():
    linhas = todos("""SELECT DISTINCT a.id_colaborador FROM afastamento.atestado a
                      JOIN cadastro.registro_ponto p ON p.id_colaborador = a.id_colaborador AND p.data BETWEEN a.inicio AND a.fim
                      WHERE a.situacao_validacao <> 'REJEITADO'""")
    assert sorted(r[0] for r in linhas) == PADROES["A3.1_ponto_no_afastamento"]


def test_a3_2_quatro_atestados_mesmo_setor_em_7_dias():
    assert (
        um("""SELECT max(n) FROM (SELECT c.id_setor, count(*) n FROM afastamento.atestado a
                 JOIN cadastro.colaborador c USING (id_colaborador)
                 WHERE a.inicio > public.hoje_sistema() - 7 GROUP BY 1) x""")
        >= 4
    )


def test_a3_3_concessivo_vencendo_sem_ferias():
    ids = [
        r[0]
        for r in todos("""SELECT p.id_colaborador FROM cadastro.periodo_aquisitivo p JOIN cadastro.colaborador c USING (id_colaborador)
              WHERE c.situacao = 'ATIVO' AND p.limite_concessivo BETWEEN public.hoje_sistema() AND public.hoje_sistema() + 60
                AND p.fim < public.hoje_sistema() AND NOT EXISTS (SELECT 1 FROM cadastro.ferias f WHERE f.id_periodo = p.id_periodo)""")
    ]
    assert set(PADROES["A3.3_concessivo_vencendo"]) <= set(ids)


def test_a3_3_setor_com_mais_de_30_por_cento_de_ferias_no_mes_seguinte():
    pct = um(
        """SELECT pct_em_ferias FROM relatorio.vw_ferias_proximas
                WHERE nivel = 'SETOR' AND setor = :s AND mes = (date_trunc('month', public.hoje_sistema()) + interval '1 month')::date""",
        s=PADROES["A3.3_setor_ferias"],
    )
    assert pct is not None and float(pct) > 30


def test_a3_4_epi():
    assert (
        um("""SELECT count(DISTINCT c.id_colaborador) FROM cadastro.colaborador c
                 JOIN cadastro.cargo_epi ce ON ce.id_cargo = c.id_cargo
                 WHERE c.situacao = 'ATIVO' AND COALESCE((SELECT max(data_troca_prevista) FROM apoio.entrega_epi e
                       WHERE e.id_colaborador = c.id_colaborador AND e.id_epi = ce.id_epi), '1900-01-01') < public.hoje_sistema()""")
        == 10
    )
    assert (
        um(
            "SELECT count(*) FROM cadastro.epi WHERE validade_ca BETWEEN public.hoje_sistema() AND public.hoje_sistema() + 30"
        )
        == 3
    )
    assert (
        um(
            "SELECT count(*) FROM apoio.solicitacao_epi WHERE status = 'ABERTA' AND aberta_em < now() - interval '24 hours'"
        )
        == 3
    )


def test_a3_5_original_vencido_sem_baixa():
    ids = {
        r[0]
        for r in todos("""SELECT a.id_colaborador FROM afastamento.atestado a
              WHERE a.situacao_validacao NOT IN ('REJEITADO', 'EM_VALIDACAO_RH') AND a.prazo_entrega_original < public.hoje_sistema()
                AND NOT EXISTS (SELECT 1 FROM afastamento.baixa_fisica b WHERE b.id_atestado = a.id_atestado)""")
    }
    assert set(PADROES["A3.5_original_sem_baixa"]) <= ids
    assert len(ids) <= 8


def test_a3_6_afastamentos_longos():
    assert (
        um("""SELECT count(*) FROM afastamento.atestado WHERE public.hoje_sistema() BETWEEN inicio AND fim
                 AND public.hoje_sistema() - inicio + 1 > 16""")
        >= 1
    )
    assert (
        um("""SELECT count(*) FROM afastamento.atestado a WHERE a.dias >= 30 AND a.fim < public.hoje_sistema()
                 AND NOT EXISTS (SELECT 1 FROM cadastro.exame_colaborador e WHERE e.id_colaborador = a.id_colaborador
                                 AND e.tipo = 'RETORNO_TRABALHO' AND e.data_realizacao > a.fim)""")
        >= 1
    )


def test_a3_7_alertas_sem_resposta():
    assert (
        um("""SELECT count(*) FROM apoio.alerta al WHERE al.status = 'ABERTO' AND al.criado_em < now() - interval '48 hours'
                 AND NOT EXISTS (SELECT 1 FROM apoio.alerta_historico h WHERE h.id_alerta = al.id_alerta)""")
        == 2
    )


def test_alertas_abertos_de_todas_as_regras():
    codigos = {r[0] for r in todos("SELECT DISTINCT codigo FROM apoio.alerta WHERE status = 'ABERTO'")}
    assert codigos == {f"A3.{i}" for i in range(1, 8)}


def test_alerta_historico_so_insercao():
    with engine().connect() as con:
        tx = con.begin()
        try:
            with pytest.raises(DBAPIError) as exc:
                con.execute(text("UPDATE apoio.alerta_historico SET quem = quem"))
            assert isinstance(exc.value.orig, errors.InsufficientPrivilege)
        finally:
            tx.rollback()


def test_funcionario_do_roteiro_esta_limpo():
    assert um("SELECT count(*) FROM orquestracao.caso WHERE id_colaborador = 2 AND id_caso <= 30") == 0
    assert (
        um(
            "SELECT s.nome FROM cadastro.colaborador c JOIN cadastro.setor s USING (id_setor) WHERE id_colaborador = 2"
        )
        == "Montagem e Pintura"
    )
    assert um("SELECT preferencia_aviso FROM cadastro.colaborador WHERE id_colaborador = 2") == "PAINEL_EMAIL"
    assert (
        um("""SELECT count(*) FROM afastamento.atestado WHERE id_colaborador = 2 AND fim >= public.hoje_sistema() - 60
                 AND origem_registro = 'CARGA'""")
        == 0
    )


def test_configuracao_inicial():
    assert um("SELECT count(*) FROM configuracao.job WHERE chama_agente AND ativo") == 0
    assert um("SELECT valor FROM cadastro.parametro_sistema WHERE chave = 'grupo_minimo_agregado'") == "5"
    assert um("SELECT count(*) FROM configuracao.modelo_mensagem") >= 12
    assert um("SELECT count(*) FROM configuracao.codigo_registro WHERE reutilizavel") == 1


# ------------------------------------------------------------------ idempotência
def test_rodar_duas_vezes_nao_duplica():
    with engine().connect() as con:
        antes = semear.contagens(con)
    semear.executar()
    with engine().connect() as con:
        depois = semear.contagens(con)
    assert antes == depois
