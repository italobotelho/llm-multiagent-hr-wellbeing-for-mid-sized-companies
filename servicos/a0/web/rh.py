"""Telas do RH: início, casos (linha do tempo, baixa do original, retomar acompanhamento), alertas (leitura),
médicos e clínicas (lista de referência), modelos de mensagem e colaboradores (ficha, sem CID).

A fila de validação e a caixa de mensagens ficam em web/rh_fila.py. O RH nunca vê CID: ele não existe no banco.
Tabelas: orquestracao.caso/caso_transicao, apoio.alerta (leitura), cadastro.profissional_saude/clinica,
configuracao.modelo_mensagem, cadastro.* (leitura).
"""

from __future__ import annotations

import csv
import io
import json
from collections import defaultdict

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sinergia_comum import tempo

from .. import auditoria, bd
from ..agentes import cliente
from ..autenticacao.permissoes import csrf, exigir
from ..casos import estados, processador
from .visual import pagina, parcial

rotas = APIRouter(dependencies=[Depends(csrf)])
RH = exigir("RH")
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


def _aviso(tipo: str, texto: str) -> dict:
    return {"HX-Trigger": json.dumps({"aviso": {"tipo": tipo, "texto": texto}})}


# ------------------------------------------------------------------ início
@rotas.get("/rh")
def inicio_rh(request: Request, u: dict = Depends(RH)):
    numeros = bd.linha("""SELECT
        (SELECT count(*) FROM orquestracao.caso WHERE estado = 'EM_VALIDACAO_RH') AS fila,
        (SELECT count(*) FROM orquestracao.caso WHERE estado = 'ESCALADO') AS escalados,
        (SELECT count(*) FROM apoio.alerta WHERE status IN ('ABERTO', 'EM_ANALISE')) AS alertas,
        (SELECT count(*) FROM orquestracao.conversa_humana WHERE NOT lida_rh AND status <> 'FECHADA') AS nao_lidas,
        (SELECT count(*) FROM orquestracao.conversa_humana WHERE prioridade = 'ALTA' AND status <> 'FECHADA') AS prioridade,
        (SELECT count(*) FROM orquestracao.caso WHERE aberto_em::date = public.hoje_sistema()) AS casos_hoje,
        (SELECT count(*) FROM orquestracao.tarefa_agente WHERE status = 'AGUARDANDO') AS aguardando""")
    situacao = bd.linha("SELECT * FROM relatorio.vw_situacao_colaborador WHERE nivel = 'EMPRESA'")
    escalados = bd.linhas("""SELECT k.id_caso, c.nome, k.atualizado_em FROM orquestracao.caso k JOIN cadastro.colaborador c USING (id_colaborador)
                             WHERE k.estado = 'ESCALADO' ORDER BY k.atualizado_em DESC LIMIT 5""")
    avisos = bd.linhas(
        """SELECT * FROM orquestracao.entrega WHERE destinatario = :u AND canal = 'PAINEL'
                          ORDER BY id_entrega DESC LIMIT 6""",
        u=u["id_usuario"],
    )
    return pagina(
        request,
        "paginas/rh_inicio.html",
        {"n": numeros, "situacao": situacao, "escalados": escalados, "avisos": avisos},
    )


# ------------------------------------------------------------------ casos
@rotas.get("/rh/casos")
def tela_casos(
    request: Request,
    estado: str = "",
    busca: str = "",
    pagina_n: int = 1,
    abrir: int | None = None,
    u: dict = Depends(RH),
):
    where, p = ["true"], {"lim": 30, "off": (max(1, pagina_n) - 1) * 30}
    if estado in ESTADOS:
        where.append("k.estado = :estado")
        p["estado"] = estado
    if busca.strip():
        where.append("(c.nome ILIKE :b OR c.matricula::text = :bm OR k.id_caso::text = :bm)")
        p["b"], p["bm"] = f"%{busca.strip()}%", busca.strip()
    casos = bd.linhas(
        f"""SELECT k.*, c.nome, c.matricula, s.nome AS setor FROM orquestracao.caso k
                          JOIN cadastro.colaborador c USING (id_colaborador) JOIN cadastro.setor s USING (id_setor)
                          WHERE {" AND ".join(where)} ORDER BY k.atualizado_em DESC LIMIT :lim OFFSET :off""",
        **p,
    )
    contagem = dict(
        (r["estado"], r["n"])
        for r in bd.linhas("SELECT estado, count(*) AS n FROM orquestracao.caso GROUP BY estado")
    )
    return pagina(
        request,
        "paginas/rh_casos.html",
        {
            "casos": casos,
            "estado": estado,
            "busca": busca,
            "contagem": contagem,
            "estados": ESTADOS,
            "pagina_n": pagina_n,
            "abrir": abrir,
        },
    )


def _caso_completo(id_caso: int) -> dict:
    from .rh_fila import _caso

    k = _caso(id_caso)
    k["tarefas"] = bd.linhas(
        """SELECT id_tarefa_agente, acao, destino, status, modo, enviada_em, duracao_ms FROM orquestracao.tarefa_agente
                                WHERE id_caso = :c ORDER BY enviada_em""",
        c=id_caso,
    )
    k["decisoes"] = bd.linhas(
        "SELECT * FROM orquestracao.decisao WHERE id_caso = :c ORDER BY criado_em", c=id_caso
    )
    return k


@rotas.get("/rh/casos/{id_caso}")
def detalhe_caso(request: Request, id_caso: int, u: dict = Depends(RH)):
    return parcial(request, "parciais/rh_caso_detalhe.html", {"k": _caso_completo(id_caso)})


@rotas.post("/rh/casos/{id_caso}/baixa")
def baixa_original(request: Request, id_caso: int, u: dict = Depends(RH)):
    k = _caso_completo(id_caso)
    if not k["id_atestado"]:
        raise HTTPException(400, "Este caso ainda não tem atestado registrado.")
    d = cliente.despachar(
        "a1.registrar_baixa_fisica",
        contexto={"id_colaborador": k["id_colaborador"], "perfil": "RH", "canal": "painel"},
        payload={
            "id_atestado": k["id_atestado"],
            "recebido_por": u["login"],
            "data_hora": tempo.agora().isoformat(),
        },
        id_caso=id_caso,
        registro_inicial=k["registro_inicial"],
    )
    auditoria.acesso(
        "BAIXA_ORIGINAL", id_usuario=u["id_usuario"], login=u["login"], detalhe={"id_caso": id_caso}
    )
    if d.status == "RESPONDIDA" and d.resultado and d.resultado["status"] == "ERRO":
        aviso = ("erro", d.resultado["erro"]["mensagem"])
    elif d.status == "RESPONDIDA" and d.resultado:
        processador.aplicar(processador.tarefa(d.id_mensagem), d.resultado)
        aviso = ("ok", f"Baixa do original do atestado nº {k['id_atestado']} registrada.")
    elif d.status == "AGUARDANDO":
        aviso = ("info", "Pedido enviado ao A1 (modo manual).")
    else:
        aviso = ("erro", d.erro or "Falhou.")
    return parcial(
        request, "parciais/rh_caso_detalhe.html", {"k": _caso_completo(id_caso)}, headers=_aviso(*aviso)
    )


@rotas.post("/rh/casos/{id_caso}/retomar")
def retomar(request: Request, id_caso: int, motivo: str = Form(""), u: dict = Depends(RH)):
    with bd.transacao() as con:
        ok = estados.mover(
            con,
            id_caso,
            "EM_ACOMPANHAMENTO",
            "RH",
            motivo.strip() or f"RH ({u['login']}) respondeu e retomou o acompanhamento",
        )
    auditoria.acesso(
        "CASO_RETOMADO", id_usuario=u["id_usuario"], login=u["login"], detalhe={"id_caso": id_caso, "ok": ok}
    )
    aviso = (
        ("ok", "Caso voltou para acompanhamento.")
        if ok
        else ("erro", "Transição recusada pela máquina de estados.")
    )
    return parcial(
        request, "parciais/rh_caso_detalhe.html", {"k": _caso_completo(id_caso)}, headers=_aviso(*aviso)
    )


# ------------------------------------------------------------------ alertas (leitura; quem trata é o A3)
@rotas.get("/rh/alertas")
def tela_alertas(request: Request, codigo: str = "", status: str = "abertos", u: dict = Depends(RH)):
    where, p = [], {}
    if status == "abertos":
        where.append("al.status IN ('ABERTO', 'EM_ANALISE')")
    elif status in ("RESOLVIDO", "DESCARTADO"):
        where.append("al.status = :st")
        p["st"] = status
    if codigo:
        where.append("al.codigo = :cod")
        p["cod"] = codigo
    alertas = bd.linhas(
        f"""SELECT al.*, c.nome, c.matricula, s.nome AS setor,
                            (SELECT count(*) FROM apoio.alerta_historico h WHERE h.id_alerta = al.id_alerta) AS respostas
                            FROM apoio.alerta al LEFT JOIN cadastro.colaborador c USING (id_colaborador)
                            LEFT JOIN cadastro.setor s ON s.id_setor = COALESCE(al.id_setor, c.id_setor)
                            {"WHERE " + " AND ".join(where) if where else ""}
                            ORDER BY CASE al.prioridade WHEN 'CRITICA' THEN 0 WHEN 'ALTA' THEN 1 WHEN 'MEDIA' THEN 2 ELSE 3 END, al.criado_em""",
        **p,
    )
    resumo = bd.linhas(
        """SELECT codigo, count(*) AS n FROM apoio.alerta WHERE status IN ('ABERTO', 'EM_ANALISE') GROUP BY codigo ORDER BY codigo"""
    )
    return pagina(
        request,
        "paginas/rh_alertas.html",
        {"alertas": alertas, "codigo": codigo, "status": status, "resumo": resumo, "agora": tempo.agora()},
    )


# ------------------------------------------------------------------ médicos e clínicas
@rotas.get("/rh/referencias")
def tela_referencias(request: Request, busca: str = "", u: dict = Depends(RH)):
    b = f"%{busca.strip()}%"
    prof = bd.linhas(
        """SELECT * FROM cadastro.profissional_saude WHERE nome ILIKE :b OR numero ILIKE :b
                        ORDER BY ativo DESC, nome LIMIT 200""",
        b=b,
    )
    clin = bd.linhas(
        "SELECT * FROM cadastro.clinica WHERE nome ILIKE :b ORDER BY ativo DESC, nome LIMIT 200", b=b
    )
    return pagina(request, "paginas/rh_referencias.html", {"prof": prof, "clin": clin, "busca": busca})


@rotas.post("/rh/referencias/profissional")
def salvar_profissional(
    request: Request,
    id_profissional: int | None = Form(None),
    nome: str = Form(...),
    conselho: str = Form(...),
    numero: str = Form(...),
    uf: str = Form(...),
    u: dict = Depends(RH),
):
    if (
        conselho not in ("CRM", "CRO", "OUTRO")
        or not nome.strip()
        or not numero.strip()
        or len(uf.strip()) != 2
    ):
        raise HTTPException(400, "Preencha nome, conselho, número e UF (2 letras).")
    dados = {"nome": nome.strip(), "conselho": conselho, "numero": numero.strip(), "uf": uf.strip().upper()}
    with bd.transacao() as con:
        if id_profissional:
            antes = bd.linha(
                "SELECT nome, conselho, numero, uf FROM cadastro.profissional_saude WHERE id_profissional = :i",
                con,
                i=id_profissional,
            )
            bd.executar(
                """UPDATE cadastro.profissional_saude SET nome = :nome, conselho = :conselho, numero = :numero, uf = :uf
                           WHERE id_profissional = :i""",
                con,
                i=id_profissional,
                **dados,
            )
            auditoria.historico(
                u["login"],
                "profissional_saude",
                "editar",
                chave=str(id_profissional),
                antes=antes,
                depois=dados,
                con=con,
            )
        else:
            bd.executar(
                """INSERT INTO cadastro.profissional_saude (nome, conselho, numero, uf, incluido_por) VALUES (:nome, :conselho, :numero, :uf, :q)
                           ON CONFLICT (conselho, numero, uf) DO UPDATE SET nome = EXCLUDED.nome, ativo = true""",
                con,
                q=u["login"],
                **dados,
            )
            auditoria.historico(
                u["login"],
                "profissional_saude",
                "incluir",
                chave=f"{conselho}-{dados['uf']} {dados['numero']}",
                depois=dados,
                con=con,
            )
    return tela_referencias(request, "", u)


@rotas.post("/rh/referencias/profissional/{id_profissional}/ativo")
def ativar_profissional(
    request: Request, id_profissional: int, ativo: bool = Form(...), u: dict = Depends(RH)
):
    with bd.transacao() as con:
        bd.executar(
            "UPDATE cadastro.profissional_saude SET ativo = :a WHERE id_profissional = :i",
            con,
            a=ativo,
            i=id_profissional,
        )
        auditoria.historico(
            u["login"],
            "profissional_saude",
            "ativar" if ativo else "desativar",
            chave=str(id_profissional),
            con=con,
        )
    return tela_referencias(request, "", u)


@rotas.post("/rh/referencias/clinica")
def salvar_clinica(
    request: Request,
    id_clinica: int | None = Form(None),
    nome: str = Form(...),
    cnpj: str = Form(""),
    u: dict = Depends(RH),
):
    nome = nome.strip()[:200]
    cnpj = "".join(ch for ch in cnpj if ch.isdigit())[:14] or None
    if not nome:
        raise HTTPException(400, "Informe o nome da clínica.")
    with bd.transacao() as con:
        if id_clinica:
            bd.executar(
                "UPDATE cadastro.clinica SET nome = :n, cnpj = :c WHERE id_clinica = :i",
                con,
                n=nome,
                c=cnpj,
                i=id_clinica,
            )
            auditoria.historico(
                u["login"],
                "clinica",
                "editar",
                chave=str(id_clinica),
                depois={"nome": nome, "cnpj": cnpj},
                con=con,
            )
        else:
            bd.executar(
                """INSERT INTO cadastro.clinica (nome, cnpj, incluido_por) VALUES (:n, :c, :q)
                           ON CONFLICT (nome) DO UPDATE SET ativo = true""",
                con,
                n=nome,
                c=cnpj,
                q=u["login"],
            )
            auditoria.historico(
                u["login"], "clinica", "incluir", chave=nome, depois={"nome": nome, "cnpj": cnpj}, con=con
            )
    return tela_referencias(request, "", u)


@rotas.post("/rh/referencias/clinica/{id_clinica}/ativo")
def ativar_clinica(request: Request, id_clinica: int, ativo: bool = Form(...), u: dict = Depends(RH)):
    with bd.transacao() as con:
        bd.executar(
            "UPDATE cadastro.clinica SET ativo = :a WHERE id_clinica = :i", con, a=ativo, i=id_clinica
        )
        auditoria.historico(
            u["login"], "clinica", "ativar" if ativo else "desativar", chave=str(id_clinica), con=con
        )
    return tela_referencias(request, "", u)


@rotas.post("/rh/referencias/importar")
def importar_csv(request: Request, arquivo: UploadFile = File(...), u: dict = Depends(RH)):
    """Planilha CSV (separador ; ou ,) com colunas nome, conselho, numero, uf."""
    bruto = arquivo.file.read(2_000_000).decode("utf-8-sig", errors="replace")
    dialeto = csv.Sniffer().sniff(bruto[:2000], delimiters=";,") if bruto.strip() else csv.excel
    linhas = list(csv.DictReader(io.StringIO(bruto), dialect=dialeto))
    ok, erros = 0, []
    with bd.transacao() as con:
        for n, linha in enumerate(linhas, 2):
            lin = {(k or "").strip().lower(): (v or "").strip() for k, v in linha.items()}
            conselho = lin.get("conselho", "").upper()
            if (
                not lin.get("nome")
                or not lin.get("numero")
                or len(lin.get("uf", "")) != 2
                or conselho not in ("CRM", "CRO", "OUTRO")
            ):
                erros.append(f"linha {n}: dados incompletos")
                continue
            bd.executar(
                """INSERT INTO cadastro.profissional_saude (nome, conselho, numero, uf, incluido_por) VALUES (:n, :c, :num, :uf, :q)
                           ON CONFLICT (conselho, numero, uf) DO UPDATE SET nome = EXCLUDED.nome, ativo = true""",
                con,
                n=lin["nome"],
                c=conselho,
                num=lin["numero"],
                uf=lin["uf"].upper(),
                q=u["login"],
            )
            ok += 1
        auditoria.historico(
            u["login"],
            "profissional_saude",
            "importar_csv",
            depois={"importados": ok, "erros": len(erros)},
            con=con,
        )
    r = tela_referencias(request, "", u)
    texto = f"{ok} profissional(is) importado(s)." + (
        f" {len(erros)} linha(s) ignorada(s): {'; '.join(erros[:3])}" if erros else ""
    )
    r.headers.update(_aviso("ok" if not erros else "info", texto))
    return r


# ------------------------------------------------------------------ modelos de mensagem
EXEMPLO_VARIAVEIS = {
    "nome": "Marina",
    "numero": "90031",
    "prazo": "26/11/2026",
    "data": "24/11/2026 10:30",
    "motivo": "falta a assinatura",
    "assunto": "Holerite de outubro",
    "codigo": "123456",
    "email": "marina@exemplo.example",
    "epi": "protetor auricular",
}


@rotas.get("/rh/modelos")
def tela_modelos(request: Request, abrir: str | None = None, u: dict = Depends(RH)):
    modelos = bd.linhas("SELECT * FROM configuracao.modelo_mensagem ORDER BY codigo")
    return pagina(
        request,
        "paginas/rh_modelos.html",
        {"modelos": modelos, "abrir": abrir, "variaveis": EXEMPLO_VARIAVEIS},
    )


@rotas.get("/rh/modelos/{codigo}")
def editar_modelo(request: Request, codigo: str, u: dict = Depends(RH)):
    m = bd.linha("SELECT * FROM configuracao.modelo_mensagem WHERE codigo = :c", c=codigo)
    if not m:
        raise HTTPException(404, "Modelo não encontrado.")
    return parcial(
        request,
        "parciais/rh_modelo_form.html",
        {"m": m, "variaveis": EXEMPLO_VARIAVEIS, "previa": _previa(m["titulo"], m["texto"])},
    )


def _previa(titulo: str, texto: str) -> dict:
    v = defaultdict(lambda: "…", EXEMPLO_VARIAVEIS)
    try:
        return {"titulo": titulo.format_map(v), "texto": texto.format_map(v), "erro": None}
    except (ValueError, IndexError, KeyError) as exc:
        return {"titulo": titulo, "texto": texto, "erro": f"Variável mal escrita: {exc}"}


@rotas.post("/rh/modelos/{codigo}/previa")
def previa_modelo(
    request: Request, codigo: str, titulo: str = Form(""), texto: str = Form(""), u: dict = Depends(RH)
):
    return parcial(request, "parciais/rh_modelo_previa.html", {"previa": _previa(titulo, texto)})


@rotas.post("/rh/modelos/{codigo}")
def salvar_modelo(
    request: Request,
    codigo: str,
    titulo: str = Form(...),
    texto: str = Form(...),
    ativo: bool = Form(False),
    u: dict = Depends(RH),
):
    p = _previa(titulo, texto)
    m = bd.linha("SELECT * FROM configuracao.modelo_mensagem WHERE codigo = :c", c=codigo)
    if not m:
        raise HTTPException(404, "Modelo não encontrado.")
    if p["erro"]:
        return parcial(
            request,
            "parciais/rh_modelo_form.html",
            {"m": m | {"titulo": titulo, "texto": texto}, "variaveis": EXEMPLO_VARIAVEIS, "previa": p},
            headers=_aviso("erro", p["erro"]),
        )
    with bd.transacao() as con:
        bd.executar(
            """UPDATE configuracao.modelo_mensagem SET titulo = :t, texto = :x, ativo = :a, atualizado_por = :q WHERE codigo = :c""",
            con,
            t=titulo.strip(),
            x=texto.strip(),
            a=ativo,
            q=u["login"],
            c=codigo,
        )
        auditoria.historico(
            u["login"],
            "modelo_mensagem",
            "editar",
            chave=codigo,
            antes={"titulo": m["titulo"], "texto": m["texto"], "ativo": m["ativo"]},
            depois={"titulo": titulo, "texto": texto, "ativo": ativo},
            con=con,
        )
    m = bd.linha("SELECT * FROM configuracao.modelo_mensagem WHERE codigo = :c", c=codigo)
    return parcial(
        request,
        "parciais/rh_modelo_form.html",
        {"m": m, "variaveis": EXEMPLO_VARIAVEIS, "previa": p},
        headers=_aviso("ok", "Modelo salvo."),
    )


# ------------------------------------------------------------------ colaboradores
@rotas.get("/rh/colaboradores")
def tela_colaboradores(
    request: Request,
    busca: str = "",
    setor: int | None = None,
    situacao: str = "ATIVO",
    u: dict = Depends(RH),
):
    where, p = ["true"], {}
    if busca.strip():
        where.append("(c.nome ILIKE :b OR c.matricula::text = :bm)")
        p["b"], p["bm"] = f"%{busca.strip()}%", busca.strip()
    if setor:
        where.append("c.id_setor = :s")
        p["s"] = setor
    if situacao in ("ATIVO", "DESLIGADO"):
        where.append("c.situacao = :st")
        p["st"] = situacao
    linhas = bd.linhas(
        f"""SELECT c.id_colaborador, c.matricula, c.nome, c.situacao, s.nome AS setor, g.nome AS cargo,
                           EXISTS (SELECT 1 FROM afastamento.atestado a WHERE a.id_colaborador = c.id_colaborador
                                   AND public.hoje_sistema() BETWEEN a.inicio AND a.fim AND a.situacao_validacao <> 'REJEITADO') AS afastado,
                           EXISTS (SELECT 1 FROM cadastro.ferias f WHERE f.id_colaborador = c.id_colaborador
                                   AND public.hoje_sistema() BETWEEN f.inicio AND f.fim AND f.situacao <> 'CANCELADA') AS ferias
                           FROM cadastro.colaborador c JOIN cadastro.setor s USING (id_setor) JOIN cadastro.cargo g USING (id_cargo)
                           WHERE {" AND ".join(where)} ORDER BY c.nome LIMIT 100""",
        **p,
    )
    setores = bd.linhas("SELECT id_setor, nome FROM cadastro.setor ORDER BY nome")
    return pagina(
        request,
        "paginas/rh_colaboradores.html",
        {"linhas": linhas, "busca": busca, "setor": setor, "setores": setores, "situacao": situacao},
    )


@rotas.get("/rh/colaboradores/{id_colaborador}")
def ficha(request: Request, id_colaborador: int, u: dict = Depends(RH)):
    c = bd.linha(
        """SELECT c.*, s.nome AS setor, a.nome AS area, g.nome AS cargo, g.grau_risco, m.nome AS municipio
                    FROM cadastro.colaborador c JOIN cadastro.setor s USING (id_setor) JOIN cadastro.area a USING (id_area)
                    JOIN cadastro.cargo g USING (id_cargo) LEFT JOIN cadastro.municipio m ON m.id_municipio = c.id_municipio
                    WHERE c.id_colaborador = :c""",
        c=id_colaborador,
    )
    if not c:
        raise HTTPException(404, "Colaborador não encontrado.")
    auditoria.acesso(
        "FICHA_COLABORADOR",
        id_usuario=u["id_usuario"],
        login=u["login"],
        detalhe={"id_colaborador": id_colaborador},
    )
    dados = {
        "casos": bd.linhas(
            "SELECT * FROM orquestracao.caso WHERE id_colaborador = :c ORDER BY aberto_em DESC LIMIT 10",
            c=id_colaborador,
        ),
        "atestados": bd.linhas(
            """SELECT a.id_atestado, a.tipo, a.inicio, a.fim, a.dias, a.situacao_validacao, a.origem_registro,
                                  (b.id_atestado IS NOT NULL) AS original FROM afastamento.atestado a LEFT JOIN afastamento.baixa_fisica b USING (id_atestado)
                                  WHERE a.id_colaborador = :c ORDER BY a.inicio DESC LIMIT 15""",
            c=id_colaborador,
        ),
        "ferias": bd.linhas(
            "SELECT * FROM cadastro.ferias WHERE id_colaborador = :c ORDER BY inicio DESC LIMIT 6",
            c=id_colaborador,
        ),
        "periodos": bd.linhas(
            "SELECT * FROM cadastro.periodo_aquisitivo WHERE id_colaborador = :c ORDER BY inicio DESC LIMIT 3",
            c=id_colaborador,
        ),
        "exames": bd.linhas(
            "SELECT tipo, data_realizacao, data_vencimento, resultado FROM cadastro.exame_colaborador WHERE id_colaborador = :c "
            "ORDER BY data_realizacao DESC LIMIT 5",
            c=id_colaborador,
        ),
        "treinamentos": bd.linhas(
            """SELECT t.nome, x.data_realizacao, x.data_vencimento FROM cadastro.colaborador_treinamento x
                                     JOIN cadastro.treinamento t USING (id_treinamento) WHERE x.id_colaborador = :c ORDER BY x.data_realizacao DESC LIMIT 10""",
            c=id_colaborador,
        ),
        "epis": bd.linhas(
            """SELECT e.nome, max(x.data_entrega) AS ultima, max(x.data_troca_prevista) AS troca FROM cadastro.cargo_epi ce
                             JOIN cadastro.epi e USING (id_epi) LEFT JOIN apoio.entrega_epi x ON x.id_epi = ce.id_epi AND x.id_colaborador = :c
                             WHERE ce.id_cargo = :g GROUP BY e.nome ORDER BY e.nome""",
            c=id_colaborador,
            g=c["id_cargo"],
        ),
        "beneficios": bd.linhas(
            """SELECT b.nome, cb.aderido_em, cb.cancelado_em FROM cadastro.colaborador_beneficio cb JOIN cadastro.beneficio b
                                   USING (id_beneficio) WHERE cb.id_colaborador = :c ORDER BY b.nome""",
            c=id_colaborador,
        ),
    }
    return pagina(request, "paginas/rh_ficha.html", {"c": c, **dados, "hoje": tempo.hoje()})
