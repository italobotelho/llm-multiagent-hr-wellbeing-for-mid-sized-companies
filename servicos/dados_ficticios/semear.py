"""Grava os dados fictícios no banco (chamado pelo db-init e pela restauração da demonstração).

- Idempotente: se já há dados (cadastro.empresa não vazia), só aplica a configuração inicial
  que estiver faltando e mostra as contagens.
- Conecta com o papel `carga_dados` (ou `manutencao`, na restauração).
- Usa COPY para as tabelas grandes e acerta as sequências das colunas identity no fim.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import timedelta

from argon2 import PasswordHasher
from psycopg.types.json import Jsonb
from sinergia_comum import tempo
from sinergia_comum.bd import criar_engine
from sinergia_comum.config import carregar
from sqlalchemy import Connection, text

from . import configuracao_inicial
from .gerador import Gerador

log = logging.getLogger("dados_ficticios")

ORDEM = [
    "cadastro.municipio",
    "cadastro.empresa",
    "cadastro.area",
    "cadastro.setor",
    "cadastro.cargo",
    "cadastro.colaborador",
    "cadastro.usuario",
    "cadastro.usuario_setor",
    "cadastro.periodo_aquisitivo",
    "cadastro.ferias",
    "cadastro.epi",
    "cadastro.cargo_epi",
    "cadastro.exame_colaborador",
    "cadastro.vacinacao_colaborador",
    "cadastro.treinamento",
    "cadastro.cargo_treinamento",
    "cadastro.colaborador_treinamento",
    "cadastro.beneficio",
    "cadastro.colaborador_beneficio",
    "cadastro.feriado",
    "cadastro.profissional_saude",
    "cadastro.clinica",
    "afastamento.atestado",
    "afastamento.atestado_arquivo",
    "afastamento.atestado_campo",
    "afastamento.atestado_divergencia",
    "afastamento.baixa_fisica",
    "bem_estar.tipo_pausa",
    "bem_estar.preferencia_pausa",
    "bem_estar.lembrete",
    "bem_estar.recomendacao_beneficio",
    "apoio.alerta",
    "apoio.alerta_historico",
    "apoio.aviso",
    "apoio.entrega_epi",
    "apoio.solicitacao_epi",
    "apoio.indicador_setor",
    "orquestracao.arquivo",
    "orquestracao.conversa",
    "orquestracao.caso",
    "orquestracao.caso_transicao",
    "orquestracao.mensagem",
    "orquestracao.tarefa_agente",
    "orquestracao.decisao",
    "orquestracao.entrega",
    "orquestracao.conversa_humana",
    "orquestracao.mensagem_humana",
    "orquestracao.log_acesso",
]
# Esquemas limpos na restauração (a configuração do painel é preservada).
ESQUEMAS_DADOS = ["cadastro", "afastamento", "bem_estar", "apoio", "orquestracao", "langgraph"]


def _cursor(con: Connection):
    return con.connection.driver_connection.cursor()


def _tipos(con: Connection, tabela: str) -> dict[str, str]:
    esquema, nome = tabela.split(".")
    linhas = con.execute(
        text(
            "SELECT column_name, data_type FROM information_schema.columns "
            "WHERE table_schema = :e AND table_name = :t"
        ),
        {"e": esquema, "t": nome},
    ).all()
    return dict(linhas)


def copiar(con: Connection, tabela: str, colunas: list[str], linhas) -> int:
    n = 0
    with _cursor(con) as cur, cur.copy(f"COPY {tabela} ({', '.join(colunas)}) FROM STDIN") as cp:
        for linha in linhas:
            cp.write_row(linha)
            n += 1
    return n


def gravar_tabela(con: Connection, tabela: str, linhas: list[dict]) -> int:
    if not linhas:
        return 0
    colunas = [c for c in linhas[0] if not c.startswith("_")]
    tipos = _tipos(con, tabela)
    json_cols = {c for c in colunas if tipos.get(c) == "jsonb"}

    def conv(lin):
        return tuple(Jsonb(lin[c]) if c in json_cols and lin[c] is not None else lin[c] for c in colunas)

    return copiar(con, tabela, colunas, (conv(lin) for lin in linhas))


def acertar_sequencias(con: Connection) -> None:
    ids = con.execute(
        text("""
        SELECT table_schema, table_name, column_name FROM information_schema.columns
        WHERE is_identity = 'YES' AND table_schema IN ('cadastro','afastamento','bem_estar','apoio','orquestracao','configuracao')
    """)
    ).all()
    for esq, tab, col in ids:
        con.execute(
            text(
                f"SELECT setval(pg_get_serial_sequence('{esq}.{tab}', '{col}'), "
                f"COALESCE((SELECT max({col}) FROM {esq}.{tab}), 0) + 1, false)"
            )
        )


def indicadores(g: Gerador) -> list[dict]:
    """apoio.indicador_setor: absenteísmo mensal por setor (mesma regra da visão vw_absenteismo_mensal)."""
    from .util import somar_meses

    R = g.R
    linhas = []
    setor_de = {c["id_colaborador"]: c["id_setor"] for c in g.colab.values()}
    perdidos = defaultdict(int)
    qtd = defaultdict(set)
    for a in g.t["afastamento.atestado"]:
        if a["situacao_validacao"] == "REJEITADO":
            continue
        d = a["inicio"]
        while d <= a["fim"]:
            if g.cal.util(d):
                chave = (setor_de[a["id_colaborador"]], d.replace(day=1))
                perdidos[chave] += 1
                qtd[chave].add(a["id_atestado"])
            d += timedelta(days=1)
    for k in range(17, -1, -1):
        comp = somar_meses(R.replace(day=1), -k)
        fim = somar_meses(comp, 1) - timedelta(days=1)
        uteis = sum(1 for i in range((fim - comp).days + 1) if g.cal.util(comp + timedelta(days=i)))
        for s in g.t["cadastro.setor"]:
            ids = s["id_setor"]
            quadro = sum(
                1
                for c in g.colab.values()
                if c["id_setor"] == ids
                and c["data_admissao"] <= fim
                and (c["data_desligamento"] is None or c["data_desligamento"] >= comp)
            )
            dias = perdidos[(ids, comp)]
            pct = round(100 * dias / (quadro * uteis), 2) if quadro and uteis else 0
            linhas.append(
                dict(
                    id_setor=ids,
                    competencia=comp,
                    absenteismo_pct=pct,
                    atestados=len(qtd[(ids, comp)]),
                    dias_perdidos=dias,
                )
            )
    return linhas


def contagens(con: Connection) -> dict[str, int]:
    tabelas = ORDEM + [
        "cadastro.registro_ponto",
        "configuracao.assunto",
        "configuracao.agente",
        "configuracao.codigo_registro",
        "configuracao.integracao",
        "configuracao.modelo_mensagem",
        "configuracao.job",
        "cadastro.parametro_sistema",
    ]
    return {t: con.execute(text(f"SELECT count(*) FROM {t}")).scalar() for t in tabelas}


def gerar_e_gravar(con: Connection) -> dict:
    cfg = carregar()
    g = Gerador(cfg.seed, tempo.hoje(), tempo.agora())
    senha_hash = PasswordHasher().hash("1234")  # um hash só: todos começam com a senha de desenvolvimento
    ponto = g.gerar(senha_hash, cfg.pasta_arquivos)
    g.t["apoio.indicador_setor"] = indicadores(g)
    for tabela in ORDEM:
        gravar_tabela(con, tabela, g.t.get(tabela, []))
        if tabela == "cadastro.clinica":
            copiar(
                con,
                "cadastro.registro_ponto",
                ["id_registro", "id_colaborador", "data", "entrada", "saida_almoco", "volta_almoco", "saida"],
                ponto,
            )
    acertar_sequencias(con)
    return g.resumo


def executar(papel: str = "carga_dados") -> dict:
    engine = criar_engine(papel)
    resumo: dict = {}
    with engine.begin() as con:
        ja_tem = con.execute(text("SELECT count(*) FROM cadastro.empresa")).scalar()
        if ja_tem:
            log.info("dados fictícios já existem: nada a gerar (use a restauração para recriar)")
        else:
            log.info("gerando dados fictícios (SEED=%s, hoje=%s)...", carregar().seed, tempo.hoje())
            resumo = gerar_e_gravar(con)
        novos = configuracao_inicial.aplicar(con)
        log.info(
            "configuração inicial — linhas novas: %s", {k: v for k, v in novos.items() if v} or "nenhuma"
        )
        for tabela, n in contagens(con).items():
            log.info("  %-40s %7d", tabela, n)
        if resumo:
            log.info("padrões plantados: %s", resumo.get("plantados"))
            log.info("setor com férias: %s", resumo.get("A3.3_setor_ferias"))
    engine.dispose()
    return resumo


def limpar(con: Connection) -> None:
    """Apaga os dados fictícios (restauração). Mantém configuracao (assuntos, agentes, integrações...)."""
    tabelas = (
        con.execute(
            text("""
        SELECT format('%I.%I', schemaname, tablename) FROM pg_tables WHERE schemaname = ANY(:e)
    """),
            {"e": ESQUEMAS_DADOS},
        )
        .scalars()
        .all()
    )
    if tabelas:
        con.execute(text(f"TRUNCATE {', '.join(tabelas)} CASCADE"))
