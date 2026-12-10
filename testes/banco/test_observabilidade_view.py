"""Testes da camada SQL de observabilidade (`grafana_indicadores`)."""

from __future__ import annotations

import uuid
from pathlib import Path

from sqlalchemy import text

from .conftest import engine

INDICADORES_SQL = Path(__file__).resolve().parents[2] / "observabilidade" / "postgresql" / "indicadores.sql"


def test_view_grafana_indicadores_tarefas_inclui_epi_e_afastamento():
    """Confere `a2.orientar_epi` e `a2.acompanhar_afastamento` em `grafana_indicadores.tarefas` (k >= 5)."""
    with engine().connect() as con:
        tx = con.begin()
        try:
            existe = con.execute(
                text("SELECT to_regclass('grafana_indicadores.tarefas') IS NOT NULL")
            ).scalar()
            if not existe:
                sql_bruto = INDICADORES_SQL.read_text(encoding="utf-8")
                linhas = [
                    linha
                    for linha in sql_bruto.splitlines()
                    if linha.strip().upper() not in {"BEGIN;", "COMMIT;"}
                ]
                con.connection.driver_connection.cursor().execute("\n".join(linhas))

            colabs = (
                con.execute(
                    text("SELECT id_colaborador FROM cadastro.colaborador ORDER BY id_colaborador LIMIT 5")
                )
                .scalars()
                .all()
            )
            assert len(colabs) == 5

            for id_colab in colabs:
                id_caso = con.execute(
                    text(
                        "INSERT INTO orquestracao.caso (id_colaborador, tipo, origem, estado) "
                        "VALUES (:c, 'ATESTADO', 'FORMULARIO', 'NOVO') RETURNING id_caso"
                    ),
                    {"c": id_colab},
                ).scalar_one()
                for acao in ("a2.orientar_epi", "a2.acompanhar_afastamento"):
                    con.execute(
                        text(
                            "INSERT INTO orquestracao.tarefa_agente "
                            "(id_mensagem, acao, destino, id_caso, modo, status, tarefa) "
                            "VALUES (:m, :a, 'A2', :k, 'SINCRONO', 'RESPONDIDA', '{}'::jsonb)"
                        ),
                        {"m": str(uuid.uuid4()), "a": acao, "k": id_caso},
                    )

            rows = con.execute(
                text(
                    "SELECT acao, sum(total) AS total "
                    "FROM grafana_indicadores.tarefas "
                    "WHERE destino = 'A2' AND acao IN ('a2.orientar_epi', 'a2.acompanhar_afastamento') "
                    "GROUP BY acao"
                )
            ).all()
            por_acao = {r.acao: int(r.total) for r in rows}
            assert por_acao.get("a2.orientar_epi", 0) >= 5, por_acao
            assert por_acao.get("a2.acompanhar_afastamento", 0) >= 5, por_acao
        finally:
            tx.rollback()
