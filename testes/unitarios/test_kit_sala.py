"""Validações da seleção limpa de matrículas e da geração do kit de sala (25+5 folhas e 3 slides)."""

from __future__ import annotations

import json
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from dados_ficticios.gerador import Gerador  # noqa: E402

from scripts import gerar_fichas_turma as gf  # noqa: E402


def test_matriculas_turma_50_mais_10_validas_e_livres_em_2026_12_11():
    caminho = RAIZ / "docs" / "experimento_turma" / "MATRICULAS_TURMA.json"
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    principais = dados["participantes"]
    reservas = dados["reservas"]

    assert len(principais) == 50
    assert len(reservas) == 10
    logins_p = [x["login"] for x in principais]
    logins_r = [x["login"] for x in reservas]
    assert len(set(logins_p)) == 50
    assert len(set(logins_r)) == 10
    assert set(logins_p).isdisjoint(set(logins_r))

    # Ondas exatas: A (#01-#17), B (#18-#34), C (#35-#50)
    assert [x["onda"] for x in principais[:17]] == ["A"] * 17
    assert [x["onda"] for x in principais[17:34]] == ["B"] * 17
    assert [x["onda"] for x in principais[34:]] == ["C"] * 16

    # Nenhuma matrícula conhecida de férias/afastamento ou faixa reservada 1..140
    proibidos = {"10143", "10153", "10166", "10173", "10183", "10189"}
    assert set(logins_p + logins_r).isdisjoint(proibidos)

    hoje = date(2026, 12, 11)
    g = Gerador(42, hoje, datetime(2026, 12, 11, 16, 30, tzinfo=ZoneInfo("America/Sao_Paulo")))
    g.gerar("hash", None)
    ferias_hoje = {
        f["id_colaborador"]
        for f in g.t["cadastro.ferias"]
        if f["situacao"] != "CANCELADA" and f["inicio"] <= hoje <= f["fim"]
    }
    atest_hoje = {
        a["id_colaborador"]
        for a in g.t["afastamento.atestado"]
        if a["situacao_validacao"] != "REJEITADO" and a["inicio"] <= hoje <= a["fim"]
    }
    col_by_id = {c["id_colaborador"]: c for c in g.t["cadastro.colaborador"]}
    usr_by_login = {u["login"]: u for u in g.t["cadastro.usuario"]}

    for login in logins_p + logins_r:
        u = usr_by_login[login]
        cid = u["id_colaborador"]
        assert 141 <= cid <= 400
        assert u["perfil"] == "COLABORADOR" and u["ativo"] is True
        c = col_by_id[cid]
        assert c["situacao"] == "ATIVO" and c["email"]
        assert cid not in ferias_hoje
        assert cid not in atest_hoje


def test_carregar_fichas_preserva_contagem_de_folhas():
    principais, reservas, senha = gf.carregar_fichas(
        RAIZ / "docs" / "experimento_turma" / "MATRICULAS_TURMA.json"
    )
    assert len(principais) == 50
    assert len(reservas) == 10
    assert senha == "1234"
    # 2 fichas por folha A4 -> 25 folhas principais e 5 folhas reserva
    assert (len(principais) + 1) // 2 == 25
    assert (len(reservas) + 1) // 2 == 5
