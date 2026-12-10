"""Triggers de só inserção, grupo mínimo das visões, controle de migrações."""

import pytest
from db_init import migrar
from psycopg import errors
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from .conftest import engine


@pytest.mark.parametrize(
    "tabela,coluna",
    [
        ("orquestracao.log_acesso", "evento"),
        ("configuracao.historico", "acao"),
        ("apoio.alerta_historico", "quem"),
    ],
)
def test_trigger_so_insercao_recusa_update_e_delete_ate_do_superusuario(tabela, coluna):
    with engine().connect() as con:
        tx = con.begin()
        try:
            if tabela == "orquestracao.log_acesso":
                con.execute(text("INSERT INTO orquestracao.log_acesso (evento) VALUES ('teste')"))
            elif tabela == "configuracao.historico":
                con.execute(
                    text("INSERT INTO configuracao.historico (quem, objeto, acao) VALUES ('t', 't', 'teste')")
                )
            else:
                pytest.skip("precisa de alerta para inserir histórico (coberto no teste de dados)")
            for sql in (f"UPDATE {tabela} SET {coluna} = {coluna}", f"DELETE FROM {tabela}"):
                sp = con.begin_nested()
                with pytest.raises(DBAPIError) as exc:
                    con.execute(text(sql))
                assert isinstance(exc.value.orig, errors.InsufficientPrivilege)
                assert "só inserção" in str(exc.value.orig)
                sp.rollback()
        finally:
            tx.rollback()


def test_caso_transicao_so_insercao():
    with engine().connect() as con:
        tx = con.begin()
        try:
            gatilhos = (
                con.execute(
                    text(
                        "SELECT tgname FROM pg_trigger WHERE tgrelid = 'orquestracao.caso_transicao'::regclass AND NOT tgisinternal"
                    )
                )
                .scalars()
                .all()
            )
            assert "caso_transicao_so_insercao" in gatilhos
        finally:
            tx.rollback()


def test_grupo_minimo_mascara_setor_pequeno():
    """Cria um setor com 3 pessoas (dentro de uma transação desfeita) e confere "menos de 5"."""
    with engine().connect() as con:
        tx = con.begin()
        try:
            mun = con.execute(
                text(
                    "INSERT INTO cadastro.municipio (nome, uf) VALUES ('Município Teste', 'SP') RETURNING id_municipio"
                )
            ).scalar()
            emp = con.execute(
                text("""INSERT INTO cadastro.empresa (razao_social, nome_fantasia, cnpj, id_municipio)
                VALUES ('Teste', 'Teste', '00000000000999', :m) RETURNING id_empresa"""),
                {"m": mun},
            ).scalar()
            area = con.execute(
                text(
                    "INSERT INTO cadastro.area (id_empresa, nome) VALUES (:e, 'Área Teste') RETURNING id_area"
                ),
                {"e": emp},
            ).scalar()
            setor = con.execute(
                text(
                    "INSERT INTO cadastro.setor (id_area, nome) VALUES (:a, 'Setor Teste') RETURNING id_setor"
                ),
                {"a": area},
            ).scalar()
            cargo = con.execute(
                text(
                    "INSERT INTO cadastro.cargo (nome, grau_risco) VALUES ('Cargo Teste', 1) RETURNING id_cargo"
                )
            ).scalar()
            for i in range(3):
                con.execute(
                    text("""INSERT INTO cadastro.colaborador (matricula, nome, cpf, data_nascimento, sexo, id_setor, id_cargo,
                    data_admissao, jornada_inicio, jornada_fim) VALUES (:m, 'Pessoa Teste', :cpf, '1990-01-01', 'F', :s, :c,
                    '2020-01-01', '08:00', '17:00')"""),
                    {"m": 990000 + i, "cpf": f"9999999990{i}", "s": setor, "c": cargo},
                )
            linha = con.execute(
                text(
                    "SELECT ativos, ativos_exib FROM relatorio.vw_situacao_colaborador WHERE nivel = 'SETOR' AND id_setor = :s"
                ),
                {"s": setor},
            ).one()
            assert linha.ativos is None
            assert linha.ativos_exib == "menos de 5"
            # Com o parâmetro em 2, o mesmo grupo aparece.
            con.execute(
                text("""INSERT INTO cadastro.parametro_sistema (chave, valor, tipo, grupo, descricao)
                VALUES ('grupo_minimo_agregado', '2', 'INTEIRO', 'privacidade', 't')
                ON CONFLICT (chave) DO UPDATE SET valor = '2'""")
            )
            linha = con.execute(
                text(
                    "SELECT ativos, ativos_exib FROM relatorio.vw_situacao_colaborador WHERE nivel = 'SETOR' AND id_setor = :s"
                ),
                {"s": setor},
            ).one()
            assert linha.ativos == 3 and linha.ativos_exib == "3"
        finally:
            tx.rollback()


def test_nenhuma_visao_expoe_cpf_ou_senha():
    with engine().connect() as con:
        colunas = con.execute(
            text(
                "SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = 'relatorio'"
            )
        ).all()
    assert colunas, "schema relatorio sem visões"
    proibidas = {"cpf", "senha_hash", "senha", "caminho", "nome", "email", "telefone", "cid"}
    assert not [c for c in colunas if c.column_name in proibidas]


def test_migracao_alterada_e_erro():
    with engine().connect() as con:
        tx = con.begin()
        try:
            con.execute(
                text(
                    "UPDATE public.migracao_aplicada SET sha256 = repeat('0', 64) WHERE arquivo = '0001_schemas.sql'"
                )
            )
            with pytest.raises(migrar.MigracaoAlterada):
                migrar.aplicar(con)
        finally:
            tx.rollback()


def test_todas_as_migracoes_aplicadas():
    with engine().connect() as con:
        aplicadas = set(con.execute(text("SELECT arquivo FROM public.migracao_aplicada")).scalars())
    arquivos = {p.name for p in migrar.PASTA.glob("[0-9][0-9][0-9][0-9]_*.sql")}
    assert arquivos <= aplicadas


def test_toda_tabela_tem_comentario():
    with engine().connect() as con:
        sem = (
            con.execute(
                text("""
            SELECT n.nspname || '.' || c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE c.relkind IN ('r', 'v') AND n.nspname IN ('cadastro','afastamento','bem_estar','apoio','orquestracao','configuracao','relatorio')
              AND obj_description(c.oid) IS NULL""")
            )
            .scalars()
            .all()
        )
    assert sem == []
