"""Dashboards (seção 11.3) a partir das visões de `relatorio` (grupo mínimo já aplicado no banco).

Recorte por perfil (seção 10.2): RH e auditor veem a empresa toda; o gestor só os setores dele; o TST vê
visão geral, absenteísmo e SST. Valores protegidos (NULL nas visões) aparecem como "menos de 5".
Os dados dos gráficos vão para a página em JSON (<script type="application/json">) e o Chart.js desenha.
"""

from __future__ import annotations

import json
from collections import OrderedDict
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request
from sinergia_comum import tempo

from .. import bd
from ..autenticacao.permissoes import csrf, exigir
from .visual import nome_tipo, pagina

rotas = APIRouter(dependencies=[Depends(csrf)])
LEITORES = exigir("RH", "GESTOR", "TST", "AUDITOR")
ABAS = OrderedDict(
    [
        ("geral", "Visão geral"),
        ("absenteismo", "Absenteísmo"),
        ("atestados", "Atestados e casos"),
        ("pessoas", "Pessoas e férias"),
        ("sst", "SST"),
        ("mensagens", "Mensagens"),
    ]
)
ABAS_PERFIL = {
    "RH": list(ABAS),
    "AUDITOR": list(ABAS),
    "GESTOR": ["geral", "absenteismo", "atestados", "pessoas", "sst"],
    "TST": ["geral", "absenteismo", "sst"],
}
NOME_ESTADO = {
    "NOVO": "Novo",
    "RECEBIDO": "Recebido",
    "VALIDADO": "Validado",
    "EM_VALIDACAO_RH": "Em validação no RH",
    "SEM_PENDENCIAS": "Sem pendências",
    "DIVERGENCIA": "Divergência",
    "ESCALADO": "Escalado",
    "EM_ACOMPANHAMENTO": "Em acompanhamento",
    "ENCERRADO": "Encerrado",
}
MES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def _mes(d: date) -> str:
    return f"{MES[d.month - 1]}/{d.strftime('%y')}"


def recorte(u: dict, area: int | None, setor: int | None) -> dict:
    """Decide o nível das visões (EMPRESA, AREA, SETOR) e os filtros permitidos para o perfil."""
    if u["perfil"] == "GESTOR":
        meus = u["setores"]
        if not meus:
            raise HTTPException(403, "Nenhum setor ligado ao seu usuário. Fale com o admin.")
        setores = [s for s in meus if s == setor] or meus
        return {"nivel": "SETOR", "setores": setores, "area": None, "filtro_setores": meus}
    if setor:
        return {"nivel": "SETOR", "setores": [setor], "area": None, "filtro_setores": None}
    if area:
        return {"nivel": "AREA", "setores": None, "area": area, "filtro_setores": None}
    return {"nivel": "EMPRESA", "setores": None, "area": None, "filtro_setores": None}


def _where(r: dict, prefixo: str = "") -> tuple[str, dict]:
    p = {"nivel": r["nivel"]}
    w = f"{prefixo}nivel = :nivel"
    if r["setores"]:
        w += f" AND {prefixo}id_setor = ANY(:setores)"
        p["setores"] = r["setores"]
    if r["area"]:
        w += f" AND {prefixo}id_area = :area"
        p["area"] = r["area"]
    return w, p


def _soma(valores) -> int | None:
    """Soma valores protegidos: se algum grupo está protegido, o total não pode ser mostrado com exatidão."""
    vals = list(valores)
    if any(v is None for v in vals):
        return None
    return sum(vals)


def _exib(v) -> str:
    return "menos de 5" if v is None else f"{v:,}".replace(",", ".")


def grafico(
    id_: str,
    titulo: str,
    rotulos: list,
    series: list[dict],
    tipo: str = "bar",
    unidade: str = "",
    horizontal: bool = False,
    descricao: str = "",
) -> dict:
    return {
        "id": id_,
        "titulo": titulo,
        "rotulos": rotulos,
        "series": series,
        "tipo": tipo,
        "unidade": unidade,
        "horizontal": horizontal,
        "descricao": descricao,
    }


def dados_aba(aba: str, r: dict, meses: int) -> dict:
    w, p = _where(r)
    hoje = tempo.hoje()
    inicio = date(hoje.year, hoje.month, 1)
    for _ in range(meses - 1):
        inicio = date(inicio.year - (inicio.month == 1), (inicio.month - 2) % 12 + 1, 1)
    p["desde"] = inicio
    kpis, graficos = [], []
    if aba == "geral":
        sit = bd.linhas(f"SELECT * FROM relatorio.vw_situacao_colaborador WHERE {w}", **p)
        abs_mes = bd.linhas(
            f"SELECT * FROM relatorio.vw_absenteismo_mensal WHERE {w} AND competencia = :mes",
            **p,
            mes=date(hoje.year, hoje.month, 1),
        )
        alertas = bd.linhas(f"SELECT total FROM relatorio.vw_alertas_resumo WHERE {w}", **p)
        dias = _soma(a["dias_perdidos"] for a in abs_mes)
        cap = sum((a["colaboradores"] or 0) * (a["dias_uteis"] or 0) for a in abs_mes)
        pct = round(100 * dias / cap, 1) if dias is not None and cap else None
        kpis = [
            ("Ativos", _exib(_soma(s["ativos"] for s in sit))),
            ("Afastados hoje", _exib(_soma(s["afastados_hoje"] for s in sit))),
            ("De férias hoje", _exib(_soma(s["ferias_hoje"] for s in sit))),
            ("Absenteísmo do mês", f"{pct:.1f}%".replace(".", ",") if pct is not None else "menos de 5"),
            ("Alertas abertos", _exib(_soma(a["total"] for a in alertas))),
        ]
        casos = bd.linhas(f"SELECT estado, total FROM relatorio.vw_casos_estado WHERE {w}", **p)
        por_estado = {}
        for c in casos:
            por_estado[c["estado"]] = (
                None
                if c["total"] is None or por_estado.get(c["estado"], 0) is None
                else por_estado.get(c["estado"], 0) + c["total"]
            )
        ordem = [e for e in NOME_ESTADO if e in por_estado]
        graficos.append(
            grafico(
                "casos",
                "Casos de atestado por estado",
                [NOME_ESTADO[e] for e in ordem],
                [{"nome": "Casos", "valores": [por_estado[e] for e in ordem]}],
                horizontal=True,
                unidade="casos",
            )
        )
    elif aba == "absenteismo":
        linhas = bd.linhas(
            f"""SELECT competencia, sum(dias_perdidos) AS dias, sum(colaboradores * dias_uteis) AS cap,
                               bool_or(dias_perdidos IS NULL) AS protegido FROM relatorio.vw_absenteismo_mensal
                               WHERE {w} AND competencia >= :desde GROUP BY competencia ORDER BY competencia""",
            **p,
        )
        graficos.append(
            grafico(
                "abs_mes",
                "Absenteísmo por mês (% dos dias úteis)",
                [_mes(x["competencia"]) for x in linhas],
                [
                    {
                        "nome": "Absenteísmo",
                        "valores": [
                            None
                            if x["protegido"] or not x["cap"]
                            else round(100 * float(x["dias"]) / float(x["cap"]), 2)
                            for x in linhas
                        ],
                    }
                ],
                tipo="line",
                unidade="%",
            )
        )
        ws, ps = _where(r | {"nivel": "SETOR"})
        if r["nivel"] == "EMPRESA":
            ws, ps = "nivel = 'SETOR'", {}
        setores = bd.linhas(
            f"""SELECT setor, absenteismo_pct FROM relatorio.vw_absenteismo_mensal WHERE {ws} AND competencia = :mes
                                ORDER BY absenteismo_pct DESC NULLS LAST""",
            **ps,
            mes=date(hoje.year, hoje.month, 1),
        )
        graficos.append(
            grafico(
                "abs_setor",
                "Absenteísmo por setor no mês atual (%)",
                [x["setor"] for x in setores],
                [
                    {
                        "nome": "Absenteísmo",
                        "valores": [
                            float(x["absenteismo_pct"]) if x["absenteismo_pct"] is not None else None
                            for x in setores
                        ],
                    }
                ],
                horizontal=True,
                unidade="%",
            )
        )
    elif aba == "atestados":
        sit = bd.linhas(
            f"""SELECT situacao_validacao, sum(total) AS total, bool_or(total IS NULL) AS protegido FROM relatorio.vw_atestados_status
                            WHERE {w} AND competencia >= :desde GROUP BY 1 ORDER BY 2 DESC NULLS LAST""",
            **p,
        )
        graficos.append(
            grafico(
                "at_sit",
                "Atestados por situação de validação",
                [x["situacao_validacao"].replace("_", " ").lower() for x in sit],
                [
                    {
                        "nome": "Atestados",
                        "valores": [None if x["protegido"] else int(x["total"]) for x in sit],
                    }
                ],
                horizontal=True,
                unidade="atestados",
                descricao='Grupos com menos de 5 aparecem como "menos de 5".',
            )
        )
        tipos = bd.linhas(
            f"""SELECT tipo, sum(total) AS total, bool_or(total IS NULL) AS protegido FROM relatorio.vw_atestados_status
                              WHERE {w} AND competencia >= :desde GROUP BY 1 ORDER BY 2 DESC NULLS LAST""",
            **p,
        )
        graficos.append(
            grafico(
                "at_tipo",
                "Atestados por tipo",
                [nome_tipo(x["tipo"]) for x in tipos],
                [
                    {
                        "nome": "Atestados",
                        "valores": [None if x["protegido"] else int(x["total"]) for x in tipos],
                    }
                ],
                horizontal=True,
                unidade="atestados",
            )
        )
        fila = bd.linhas(f"SELECT tipo_divergencia, casos FROM relatorio.vw_fila_validacao_rh WHERE {w}", **p)
        graficos.append(
            grafico(
                "fila",
                "Fila do RH por tipo de divergência",
                [x["tipo_divergencia"].replace("_", " ").lower() for x in fila],
                [{"nome": "Casos", "valores": [x["casos"] for x in fila]}],
                horizontal=True,
                unidade="casos",
            )
        )
    elif aba == "pessoas":
        f = bd.linhas(
            f"SELECT mes, sum(em_ferias) AS n, bool_or(em_ferias IS NULL) AS protegido FROM relatorio.vw_ferias_proximas WHERE {w} GROUP BY mes ORDER BY mes",
            **p,
        )
        graficos.append(
            grafico(
                "ferias",
                "Pessoas com férias no mês",
                [_mes(x["mes"]) for x in f],
                [{"nome": "Em férias", "valores": [None if x["protegido"] else int(x["n"]) for x in f]}],
                unidade="pessoas",
            )
        )
        ws = (
            "nivel = 'SETOR'"
            + (" AND id_setor = ANY(:setores)" if r["setores"] else "")
            + (" AND id_area = :area" if r["area"] else "")
        )
        sit = bd.linhas(
            f"SELECT setor, ativos, afastados_hoje, ferias_hoje FROM relatorio.vw_situacao_colaborador WHERE {ws} ORDER BY setor",
            **{k: v for k, v in p.items() if k in ("setores", "area")},
        )
        graficos.append(
            grafico(
                "ativos_setor",
                "Ativos por setor",
                [x["setor"] for x in sit],
                [{"nome": "Ativos", "valores": [x["ativos"] for x in sit]}],
                horizontal=True,
                unidade="pessoas",
            )
        )
    elif aba == "sst":
        s = (
            bd.linha(
                f"""SELECT sum(exames_vencidos) AS a, sum(exames_vencendo_30d) AS b, sum(treinamentos_pendentes) AS c,
                         sum(epi_nunca_entregue) AS d, sum(epi_troca_vencida) AS e,
                         bool_or(exames_vencidos IS NULL) AS pa, bool_or(exames_vencendo_30d IS NULL) AS pb, bool_or(treinamentos_pendentes IS NULL) AS pc,
                         bool_or(epi_nunca_entregue IS NULL) AS pd, bool_or(epi_troca_vencida IS NULL) AS pe
                         FROM relatorio.vw_sst_pendencias WHERE {w}""",
                **p,
            )
            or {}
        )
        rot = [
            "Exame vencido",
            "Exame vence em 30 dias",
            "Treinamento pendente",
            "EPI nunca entregue",
            "Troca de EPI vencida",
        ]
        vals = [None if s.get("p" + k) else int(s.get(k) or 0) for k in "abcde"]
        kpis = list(zip(rot, [_exib(v) for v in vals], strict=True))
        graficos.append(
            grafico(
                "sst",
                "Pessoas com pendências de SST",
                rot,
                [{"nome": "Pessoas", "valores": vals}],
                horizontal=True,
                unidade="pessoas",
            )
        )
    elif aba == "mensagens":
        m = bd.linhas(
            """SELECT canal, status, sum(total) AS total, bool_or(total IS NULL) AS protegido FROM relatorio.vw_entregas_status
                         WHERE competencia >= :desde GROUP BY 1, 2""",
            desde=p["desde"],
        )
        status = ["ENFILEIRADA", "ENVIADA", "ENTREGUE", "LIDA", "ERRO"]
        series = []
        for canal, nome in (("PAINEL", "Painel"), ("EMAIL", "E-mail")):
            por = {
                x["status"]: (None if x["protegido"] else int(x["total"])) for x in m if x["canal"] == canal
            }
            series.append({"nome": nome, "valores": [por.get(st, 0) for st in status]})
        graficos.append(
            grafico(
                "entregas",
                "Mensagens por status e canal",
                [st.lower() for st in status],
                series,
                unidade="mensagens",
            )
        )
    return {"kpis": kpis, "graficos": graficos}


@rotas.get("/dashboard")
def tela_dashboard(
    request: Request,
    aba: str = "geral",
    meses: int = 12,
    area: int | None = None,
    setor: int | None = None,
    u: dict = Depends(LEITORES),
):
    permitidas = ABAS_PERFIL[u["perfil"]]
    if aba not in permitidas:
        raise HTTPException(403, "Esta aba não está disponível para o seu perfil.")
    meses = meses if meses in (3, 6, 12, 18) else 12
    r = recorte(u, area, setor)
    dados = dados_aba(aba, r, meses)
    if u["perfil"] == "GESTOR":
        setores = bd.linhas(
            "SELECT id_setor, nome, id_area FROM cadastro.setor WHERE id_setor = ANY(:s) ORDER BY nome",
            s=u["setores"],
        )
        areas = []
    else:
        setores = bd.linhas("SELECT id_setor, nome, id_area FROM cadastro.setor ORDER BY nome")
        areas = bd.linhas("SELECT id_area, nome FROM cadastro.area ORDER BY nome")
    recorte_txt = {"EMPRESA": "Empresa toda", "AREA": "Área selecionada", "SETOR": "Setor"}[r["nivel"]]
    if u["perfil"] == "GESTOR":
        recorte_txt = "Seus setores: " + ", ".join(
            s["nome"] for s in setores if s["id_setor"] in r["setores"]
        )
    return pagina(
        request,
        "paginas/dashboard.html",
        {
            "aba": aba,
            "abas": [(a, ABAS[a]) for a in permitidas],
            "meses": meses,
            "area": area,
            "setor": setor,
            "setores": setores,
            "areas": areas,
            "kpis": dados["kpis"],
            "graficos": dados["graficos"],
            "recorte_txt": recorte_txt,
            "json_graficos": json.dumps(dados["graficos"], ensure_ascii=False, default=str),
        },
    )
