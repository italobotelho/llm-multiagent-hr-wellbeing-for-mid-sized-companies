"""Painel do admin: usuários, assuntos (com Testar roteamento), integrações, parâmetros, agendamentos,
histórico de alterações e restauração dos dados de demonstração.

Toda mudança vai para configuracao.historico (segredos mascarados). Proteções: o admin não se desativa e o
sistema nunca fica sem um admin ativo. Tabelas: cadastro.usuario/usuario_setor/parametro_sistema,
configuracao.assunto/integracao/job/historico.
"""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sinergia_comum.cifra import cifrar, decifrar, mascarar
from sinergia_comum.config import carregar

from .. import auditoria, bd, llm, parametros
from ..autenticacao import senhas, sessao
from ..autenticacao.permissoes import PERFIS, csrf, exigir
from ..entrega import email as smtp
from ..roteamento import assuntos, classificar
from .visual import com_aviso, pagina, parcial

rotas = APIRouter(dependencies=[Depends(csrf)])
ADMIN = exigir("ADMIN")


def _aviso(tipo: str, texto: str) -> dict:
    return {"HX-Trigger": json.dumps({"aviso": {"tipo": tipo, "texto": texto}})}


# ------------------------------------------------------------------ usuários
def _usuarios(busca: str, perfil: str) -> list[dict]:
    where, p = ["true"], {}
    if busca.strip():
        where.append("(u.login ILIKE :b OR u.nome_exibicao ILIKE :b)")
        p["b"] = f"%{busca.strip()}%"
    if perfil in PERFIS:
        where.append("u.perfil = :p")
        p["p"] = perfil
    return bd.linhas(
        f"""SELECT u.*, (u.bloqueado_ate > now()) AS bloqueado,
                         (SELECT string_agg(s.nome, ', ') FROM cadastro.usuario_setor us JOIN cadastro.setor s USING (id_setor)
                          WHERE us.id_usuario = u.id_usuario) AS setores
                         FROM cadastro.usuario u WHERE {" AND ".join(where)}
                         ORDER BY (u.perfil = 'COLABORADOR'), u.perfil, u.login LIMIT 100""",
        **p,
    )


@rotas.get("/admin/usuarios")
def tela_usuarios(request: Request, busca: str = "", perfil: str = "", u: dict = Depends(ADMIN)):
    return pagina(
        request,
        "paginas/admin_usuarios.html",
        {
            "usuarios": _usuarios(busca, perfil),
            "busca": busca,
            "perfil": perfil,
            "perfis": PERFIS,
            "setores": bd.linhas("SELECT * FROM cadastro.setor ORDER BY nome"),
        },
    )


def _lista_usuarios(request: Request, aviso: tuple[str, str]):
    return parcial(
        request, "parciais/admin_usuarios_lista.html", {"usuarios": _usuarios("", "")}, headers=_aviso(*aviso)
    )


def _admins_ativos(con, exceto: int | None = None) -> int:
    return bd.valor(
        "SELECT count(*) FROM cadastro.usuario WHERE perfil = 'ADMIN' AND ativo AND id_usuario <> COALESCE(:e, -1)",
        con,
        e=exceto,
    )


@rotas.post("/admin/usuarios")
async def criar_usuario(request: Request, u: dict = Depends(ADMIN)):
    f = await request.form()
    login, nome, perfil = (
        str(f.get("login", "")).strip().lower(),
        str(f.get("nome_exibicao", "")).strip(),
        str(f.get("perfil", "")),
    )
    setores_sel = [int(x) for x in f.getlist("setores") if str(x).isdigit()]
    matricula = str(f.get("matricula", "")).strip()
    if not login or not nome or perfil not in PERFIS:
        raise HTTPException(400, "Preencha login, nome e perfil.")
    id_colaborador = None
    if perfil == "COLABORADOR":
        id_colaborador = bd.valor(
            "SELECT id_colaborador FROM cadastro.colaborador WHERE matricula::text = :m", m=matricula or login
        )
        if not id_colaborador:
            raise HTTPException(400, "Para o perfil Funcionário, informe uma matrícula existente.")
        if bd.valor("SELECT 1 FROM cadastro.usuario WHERE id_colaborador = :c", c=id_colaborador):
            raise HTTPException(400, "Este colaborador já tem usuário.")
    if bd.valor("SELECT 1 FROM cadastro.usuario WHERE lower(login) = :l", l=login):
        raise HTTPException(400, "Já existe um usuário com esse login.")
    with bd.transacao() as con:
        novo = bd.valor(
            """INSERT INTO cadastro.usuario (login, nome_exibicao, perfil, id_colaborador, senha_hash, trocar_senha)
                           VALUES (:l, :n, :p, :c, :h, true) RETURNING id_usuario""",
            con,
            l=login,
            n=nome,
            p=perfil,
            c=id_colaborador,
            h=senhas.gerar_hash(parametros.obter("senha_padrao_usuario", "1234")),
        )
        for s in setores_sel if perfil == "GESTOR" else []:
            bd.executar(
                "INSERT INTO cadastro.usuario_setor (id_usuario, id_setor) VALUES (:u, :s) ON CONFLICT DO NOTHING",
                con,
                u=novo,
                s=s,
            )
        auditoria.historico(
            u["login"],
            "usuario",
            "criar",
            chave=login,
            depois={"perfil": perfil, "setores": setores_sel},
            con=con,
        )
    return _lista_usuarios(
        request, ("ok", f"Usuário {login} criado com a senha padrão (troca obrigatória no primeiro acesso).")
    )


@rotas.get("/admin/usuarios/{id_usuario}")
def form_usuario(request: Request, id_usuario: int, u: dict = Depends(ADMIN)):
    alvo = bd.linha("SELECT * FROM cadastro.usuario WHERE id_usuario = :i", i=id_usuario)
    if not alvo:
        raise HTTPException(404, "Usuário não encontrado.")
    alvo["setores"] = [
        r["id_setor"]
        for r in bd.linhas("SELECT id_setor FROM cadastro.usuario_setor WHERE id_usuario = :i", i=id_usuario)
    ]
    return parcial(
        request,
        "parciais/admin_usuario_form.html",
        {
            "alvo": alvo,
            "perfis": PERFIS,
            "todos_setores": bd.linhas("SELECT * FROM cadastro.setor ORDER BY nome"),
        },
    )


@rotas.post("/admin/usuarios/{id_usuario}")
async def editar_usuario(request: Request, id_usuario: int, u: dict = Depends(ADMIN)):
    f = await request.form()
    nome, perfil = str(f.get("nome_exibicao", "")).strip(), str(f.get("perfil", ""))
    ativo = f.get("ativo") == "true"
    setores_sel = [int(x) for x in f.getlist("setores") if str(x).isdigit()]
    alvo = bd.linha("SELECT * FROM cadastro.usuario WHERE id_usuario = :i", i=id_usuario)
    if not alvo or perfil not in PERFIS or not nome:
        raise HTTPException(400, "Dados inválidos.")
    if perfil == "COLABORADOR" and not alvo["id_colaborador"]:
        raise HTTPException(400, "Só usuários ligados a um colaborador podem ter o perfil Funcionário.")
    with bd.transacao() as con:
        if id_usuario == u["id_usuario"] and (not ativo or perfil != "ADMIN"):
            raise HTTPException(400, "Você não pode desativar nem tirar o perfil de admin de si mesmo.")
        if (
            alvo["perfil"] == "ADMIN"
            and (not ativo or perfil != "ADMIN")
            and _admins_ativos(con, id_usuario) == 0
        ):
            raise HTTPException(400, "O sistema não pode ficar sem nenhum admin ativo.")
        bd.executar(
            "UPDATE cadastro.usuario SET nome_exibicao = :n, perfil = :p, ativo = :a WHERE id_usuario = :i",
            con,
            n=nome,
            p=perfil,
            a=ativo,
            i=id_usuario,
        )
        bd.executar("DELETE FROM cadastro.usuario_setor WHERE id_usuario = :i", con, i=id_usuario)
        for s in setores_sel if perfil == "GESTOR" else []:
            bd.executar(
                "INSERT INTO cadastro.usuario_setor (id_usuario, id_setor) VALUES (:u, :s)",
                con,
                u=id_usuario,
                s=s,
            )
        auditoria.historico(
            u["login"],
            "usuario",
            "editar",
            chave=alvo["login"],
            antes={"nome": alvo["nome_exibicao"], "perfil": alvo["perfil"], "ativo": alvo["ativo"]},
            depois={"nome": nome, "perfil": perfil, "ativo": ativo, "setores": setores_sel},
            con=con,
        )
    if not ativo:
        sessao.encerrar_do_usuario(id_usuario)
    return _lista_usuarios(request, ("ok", f"Usuário {alvo['login']} salvo."))


@rotas.post("/admin/usuarios/{id_usuario}/desbloquear")
def desbloquear(request: Request, id_usuario: int, u: dict = Depends(ADMIN)):
    login = bd.valor(
        "UPDATE cadastro.usuario SET falhas_login = 0, bloqueado_ate = NULL WHERE id_usuario = :i RETURNING login",
        i=id_usuario,
    )
    auditoria.historico(u["login"], "usuario", "desbloquear", chave=login)
    auditoria.acesso("DESBLOQUEIO", id_usuario=id_usuario, login=login, detalhe={"por": u["login"]})
    return _lista_usuarios(request, ("ok", f"Usuário {login} desbloqueado."))


@rotas.post("/admin/usuarios/{id_usuario}/redefinir-senha")
def redefinir_senha(request: Request, id_usuario: int, u: dict = Depends(ADMIN)):
    login = bd.valor(
        """UPDATE cadastro.usuario SET senha_hash = :h, trocar_senha = true, falhas_login = 0, bloqueado_ate = NULL
                        WHERE id_usuario = :i RETURNING login""",
        i=id_usuario,
        h=senhas.gerar_hash(parametros.obter("senha_padrao_usuario", "1234")),
    )
    sessao.encerrar_do_usuario(id_usuario)
    auditoria.historico(u["login"], "usuario", "redefinir_senha", chave=login)
    return _lista_usuarios(
        request,
        ("ok", f"Senha de {login} redefinida para a padrão; ele vai criar uma nova no próximo acesso."),
    )


# ------------------------------------------------------------------ assuntos
CAMPOS_ASSUNTO = ("nome", "descricao", "agente_destino", "acao_destino", "intencao", "ordem", "prioridade")


@rotas.get("/admin/assuntos")
def tela_assuntos(request: Request, u: dict = Depends(ADMIN)):
    assuntos.recarregar()
    return pagina(
        request,
        "paginas/admin_assuntos.html",
        {"lista": assuntos.todos(), "repetidas": assuntos.palavras_repetidas()},
    )


@rotas.get("/admin/assuntos/novo")
def novo_assunto(request: Request, u: dict = Depends(ADMIN)):
    return parcial(
        request,
        "parciais/admin_assunto_form.html",
        {
            "a": {
                "ordem": 70,
                "prioridade": "NORMAL",
                "ativo": True,
                "palavras_chave": [],
                "exemplos": [],
                "agente_destino": "A2",
                "acao_destino": "a2.responder",
            }
        },
    )


@rotas.get("/admin/assuntos/{id_assunto}")
def form_assunto(request: Request, id_assunto: int, u: dict = Depends(ADMIN)):
    a = bd.linha("SELECT * FROM configuracao.assunto WHERE id_assunto = :i", i=id_assunto)
    if not a:
        raise HTTPException(404, "Assunto não encontrado.")
    return parcial(request, "parciais/admin_assunto_form.html", {"a": a})


def _lista_assuntos(request: Request, aviso: tuple[str, str]):
    assuntos.recarregar()
    return parcial(
        request,
        "parciais/admin_assuntos_lista.html",
        {"lista": assuntos.todos(), "repetidas": assuntos.palavras_repetidas()},
        headers=_aviso(*aviso),
    )


@rotas.post("/admin/assuntos/salvar")
def salvar_assunto(
    request: Request,
    id_assunto: int | None = Form(None),
    nome: str = Form(...),
    descricao: str = Form(...),
    palavras_chave: str = Form(""),
    exemplos: str = Form(""),
    agente_destino: str = Form(...),
    acao_destino: str = Form(""),
    intencao: str = Form(""),
    ordem: int = Form(100),
    prioridade: str = Form("NORMAL"),
    ativo: bool = Form(False),
    u: dict = Depends(ADMIN),
):
    if (
        agente_destino not in ("A1", "A2", "A3", "RH", "A0")
        or prioridade not in ("NORMAL", "ALTA")
        or not nome.strip()
    ):
        raise HTTPException(400, "Dados inválidos.")
    pc = [p.strip() for p in palavras_chave.replace("\n", ",").split(",") if p.strip()]
    ex = [e.strip() for e in exemplos.splitlines() if e.strip()]
    dados = {
        "nome": nome.strip()[:80],
        "descricao": descricao.strip(),
        "agente_destino": agente_destino,
        "acao_destino": acao_destino.strip() or None,
        "intencao": intencao.strip() or None,
        "ordem": ordem,
        "prioridade": prioridade,
        "ativo": ativo,
        "pc": pc,
        "ex": ex,
        "q": u["login"],
    }
    with bd.transacao() as con:
        if id_assunto:
            antes = bd.linha("SELECT * FROM configuracao.assunto WHERE id_assunto = :i", con, i=id_assunto)
            if antes["fixo"]:  # assunto fixo: não muda o destino nem a intenção, nem pode ser desligado
                dados.update(
                    agente_destino=antes["agente_destino"],
                    acao_destino=antes["acao_destino"],
                    intencao=antes["intencao"],
                    ativo=True,
                )
            bd.executar(
                """UPDATE configuracao.assunto SET nome = :nome, descricao = :descricao, palavras_chave = :pc, exemplos = :ex,
                           agente_destino = :agente_destino, acao_destino = :acao_destino, intencao = :intencao, ordem = :ordem,
                           prioridade = :prioridade, ativo = :ativo, versao = versao + 1, atualizado_por = :q WHERE id_assunto = :i""",
                con,
                i=id_assunto,
                **dados,
            )
            auditoria.historico(
                u["login"],
                "assunto",
                "editar",
                chave=dados["nome"],
                antes={k: antes[k] for k in (*CAMPOS_ASSUNTO, "palavras_chave", "ativo")},
                depois={k: v for k, v in dados.items() if k != "q"},
                con=con,
            )
        else:
            bd.executar(
                """INSERT INTO configuracao.assunto (nome, descricao, palavras_chave, exemplos, agente_destino, acao_destino, intencao,
                           ordem, prioridade, ativo, atualizado_por) VALUES (:nome, :descricao, :pc, :ex, :agente_destino, :acao_destino,
                           :intencao, :ordem, :prioridade, :ativo, :q)""",
                con,
                **dados,
            )
            auditoria.historico(
                u["login"],
                "assunto",
                "criar",
                chave=dados["nome"],
                depois={k: v for k, v in dados.items() if k != "q"},
                con=con,
            )
    return _lista_assuntos(
        request, ("ok", f'Assunto "{dados["nome"]}" salvo; o roteamento já usa a nova versão.')
    )


@rotas.post("/admin/assuntos/{id_assunto}/mover")
def mover_assunto(request: Request, id_assunto: int, direcao: str = Form(...), u: dict = Depends(ADMIN)):
    lista = assuntos.todos()
    i = next((n for n, a in enumerate(lista) if a["id_assunto"] == id_assunto), None)
    j = (i - 1) if direcao == "subir" else (i + 1)
    if i is None or not 0 <= j < len(lista):
        return _lista_assuntos(request, ("info", "Já está na ponta."))
    a, b = lista[i], lista[j]
    oa, ob = (
        (b["ordem"], a["ordem"])
        if a["ordem"] != b["ordem"]
        else (b["ordem"] + (1 if j > i else -1), a["ordem"])
    )
    with bd.transacao() as con:
        bd.executar(
            "UPDATE configuracao.assunto SET ordem = :o WHERE id_assunto = :i", con, o=oa, i=a["id_assunto"]
        )
        bd.executar(
            "UPDATE configuracao.assunto SET ordem = :o WHERE id_assunto = :i", con, o=ob, i=b["id_assunto"]
        )
        auditoria.historico(
            u["login"],
            "assunto",
            "reordenar",
            chave=a["nome"],
            antes={"ordem": a["ordem"]},
            depois={"ordem": oa},
            con=con,
        )
    return _lista_assuntos(request, ("ok", "Ordem alterada."))


@rotas.post("/admin/assuntos/{id_assunto}/excluir")
def excluir_assunto(request: Request, id_assunto: int, u: dict = Depends(ADMIN)):
    a = bd.linha("SELECT * FROM configuracao.assunto WHERE id_assunto = :i", i=id_assunto)
    if not a or a["fixo"]:
        raise HTTPException(400, "Assuntos fixos não podem ser excluídos.")
    with bd.transacao() as con:
        bd.executar("DELETE FROM configuracao.assunto WHERE id_assunto = :i", con, i=id_assunto)
        auditoria.historico(
            u["login"],
            "assunto",
            "excluir",
            chave=a["nome"],
            antes={"nome": a["nome"], "palavras_chave": a["palavras_chave"]},
            con=con,
        )
    return _lista_assuntos(request, ("ok", f'Assunto "{a["nome"]}" excluído.'))


@rotas.post("/admin/assuntos/testar")
def testar_roteamento(request: Request, frase: str = Form(...), u: dict = Depends(ADMIN)):
    assuntos.recarregar()
    rota = classificar.classificar(frase)
    return parcial(request, "parciais/admin_teste_roteamento.html", {"rota": rota, "frase": frase})


# ------------------------------------------------------------------ integrações
@rotas.get("/admin/integracoes")
def tela_integracoes(request: Request, u: dict = Depends(ADMIN)):
    ints = {i["nome"]: i for i in bd.linhas("SELECT * FROM configuracao.integracao")}
    g = ints.get("groq", {})
    try:
        chave = mascarar(decifrar(g.get("chave_cifrada"))) if g.get("chave_cifrada") else ""
    except RuntimeError:
        chave = "(não foi possível decifrar: a CHAVE_MESTRA mudou)"
    return pagina(
        request,
        "paginas/admin_integracoes.html",
        {
            "groq": g,
            "smtp": ints.get("smtp", {}),
            "chave_mascarada": chave,
            "estado_llm": llm.estado(),
            "chamadas": llm.ultimas_chamadas(10),
            "resumo_llm": llm.resumo_metricas(),
        },
    )


@rotas.post("/admin/integracoes/groq")
def salvar_groq(
    request: Request,
    url_base: str = Form(...),
    chave: str = Form(""),
    apagar_chave: bool = Form(False),
    modelo_rapido: str = Form(...),
    modelo_principal: str = Form(...),
    tempo_limite_s: int = Form(20),
    ativo: bool = Form(False),
    u: dict = Depends(ADMIN),
):
    atual = bd.linha("SELECT * FROM configuracao.integracao WHERE nome = 'groq'")
    nova_chave = (
        None if apagar_chave else (cifrar(chave.strip()) if chave.strip() else atual["chave_cifrada"])
    )
    params = {
        "modelo_rapido": modelo_rapido.strip(),
        "modelo_principal": modelo_principal.strip(),
        "tempo_limite_s": max(3, min(120, tempo_limite_s)),
    }
    with bd.transacao() as con:
        bd.executar(
            """UPDATE configuracao.integracao SET url_base = :u, chave_cifrada = :c, parametros = CAST(:p AS jsonb), ativo = :a
                       WHERE nome = 'groq'""",
            con,
            u=url_base.strip().rstrip("/"),
            c=nova_chave,
            p=json.dumps(params),
            a=ativo,
        )
        auditoria.historico(
            u["login"],
            "integracao",
            "editar",
            chave="groq",
            antes={
                "url_base": atual["url_base"],
                "parametros": atual["parametros"],
                "ativo": atual["ativo"],
                "chave": "definida" if atual["chave_cifrada"] else "vazia",
            },
            depois={
                "url_base": url_base,
                "parametros": params,
                "ativo": ativo,
                "chave": mascarar(chave.strip())
                if chave.strip()
                else ("apagada" if apagar_chave else "mantida"),
            },
            con=con,
        )
    return com_aviso(RedirectResponse("/admin/integracoes", status_code=303), "ok", "Integração Groq salva.")


@rotas.post("/admin/integracoes/groq/testar")
def testar_groq(request: Request, u: dict = Depends(ADMIN)):
    r = llm.testar_conexao()
    return parcial(
        request,
        "parciais/admin_teste_groq.html",
        {"r": r},
        headers=_aviso("ok" if r["ok"] else "erro", r["mensagem"]),
    )


@rotas.post("/admin/integracoes/smtp")
def salvar_smtp(
    request: Request,
    host: str = Form(...),
    porta: int = Form(...),
    remetente: str = Form(...),
    u: dict = Depends(ADMIN),
):
    p = {"host": host.strip(), "porta": porta, "remetente": remetente.strip()}
    with bd.transacao() as con:
        antes = bd.valor("SELECT parametros FROM configuracao.integracao WHERE nome = 'smtp'", con)
        bd.executar(
            "UPDATE configuracao.integracao SET url_base = :u, parametros = CAST(:p AS jsonb) WHERE nome = 'smtp'",
            con,
            u=f"smtp://{p['host']}:{porta}",
            p=json.dumps(p),
        )
        auditoria.historico(u["login"], "integracao", "editar", chave="smtp", antes=antes, depois=p, con=con)
    return com_aviso(RedirectResponse("/admin/integracoes", status_code=303), "ok", "SMTP salvo.")


@rotas.post("/admin/integracoes/smtp/testar")
def testar_smtp(request: Request, para: str = Form(""), u: dict = Depends(ADMIN)):
    ok, msg = smtp.testar()
    if ok and para.strip():
        try:
            smtp.enviar(
                para.strip(),
                "Teste do SinergIA",
                "Se você recebeu esta mensagem, o SMTP do SinergIA está funcionando.",
            )
            msg += f" · e-mail de teste enviado para {para.strip()}"
        except OSError as exc:
            ok, msg = False, f"Falhou ao enviar: {exc}"
    bd.executar(
        "UPDATE configuracao.integracao SET testado_em = now(), resultado_teste = :r WHERE nome = 'smtp'",
        r=msg,
    )
    return HTMLResponse(
        f'<p class="text-sm {"text-emerald-700" if ok else "text-red-600"}">{msg}</p>',
        headers=_aviso("ok" if ok else "erro", msg),
    )


# ------------------------------------------------------------------ parâmetros
@rotas.get("/admin/parametros")
def tela_parametros(request: Request, u: dict = Depends(ADMIN)):
    parametros.limpar_cache()
    return pagina(request, "paginas/admin_parametros.html", {"lista": parametros.todos()})


@rotas.post("/admin/parametros/{chave}")
def salvar_parametro(request: Request, chave: str, valor: str = Form(...), u: dict = Depends(ADMIN)):
    p = bd.linha("SELECT * FROM cadastro.parametro_sistema WHERE chave = :c", c=chave)
    if not p:
        raise HTTPException(404, "Parâmetro não encontrado.")
    valor = valor.strip()
    try:
        if p["tipo"] == "INTEIRO":
            valor = str(int(valor))
        elif p["tipo"] == "DECIMAL":
            valor = str(float(valor.replace(",", ".")))
        elif p["tipo"] == "BOOLEANO":
            valor = "true" if valor.lower() in ("true", "1", "sim", "on") else "false"
    except ValueError:
        return HTMLResponse(
            "", status_code=400, headers=_aviso("erro", f"Valor inválido para {chave} ({p['tipo'].lower()}).")
        )
    with bd.transacao() as con:
        bd.executar(
            "UPDATE cadastro.parametro_sistema SET valor = :v, atualizado_por = :q WHERE chave = :c",
            con,
            v=valor,
            q=u["login"],
            c=chave,
        )
        auditoria.historico(
            u["login"],
            "parametro",
            "editar",
            chave=chave,
            antes={"valor": p["valor"]},
            depois={"valor": valor},
            con=con,
        )
    parametros.limpar_cache()
    return HTMLResponse("", headers=_aviso("ok", f"{chave} = {valor}"))


# ------------------------------------------------------------------ agendamentos
def _jobs() -> list[dict]:
    from ..agendador import agenda

    jobs = bd.linhas("SELECT * FROM configuracao.job ORDER BY nome")
    for j in jobs:
        j["proxima"] = agenda.proxima_execucao(j["nome"])
    return jobs


@rotas.get("/admin/agendamentos")
def tela_agendamentos(request: Request, u: dict = Depends(ADMIN)):
    return pagina(
        request,
        "paginas/admin_agendamentos.html",
        {"jobs": _jobs(), "agendador_ativo": carregar().agendador_ativo},
    )


@rotas.post("/admin/agendamentos/{nome}")
def salvar_job(
    request: Request,
    nome: str,
    agendamento: str = Form(...),
    ativo: bool = Form(False),
    u: dict = Depends(ADMIN),
):
    from ..agendador import agenda

    j = bd.linha("SELECT * FROM configuracao.job WHERE nome = :n", n=nome)
    if not j:
        raise HTTPException(404, "Job não encontrado.")
    try:
        agenda.gatilho(j["tipo"], agendamento.strip())
    except ValueError as exc:
        return parcial(
            request,
            "parciais/admin_jobs.html",
            {"jobs": _jobs()},
            headers=_aviso("erro", f"Agendamento inválido: {exc}"),
        )
    with bd.transacao() as con:
        bd.executar(
            "UPDATE configuracao.job SET agendamento = :a, ativo = :at WHERE nome = :n",
            con,
            a=agendamento.strip(),
            at=ativo,
            n=nome,
        )
        auditoria.historico(
            u["login"],
            "job",
            "editar",
            chave=nome,
            antes={"agendamento": j["agendamento"], "ativo": j["ativo"]},
            depois={"agendamento": agendamento.strip(), "ativo": ativo},
            con=con,
        )
    agenda.reprogramar()
    return parcial(
        request,
        "parciais/admin_jobs.html",
        {"jobs": _jobs()},
        headers=_aviso("ok", f"Job {nome} salvo e reprogramado."),
    )


@rotas.post("/admin/agendamentos/{nome}/executar")
def executar_job(request: Request, nome: str, u: dict = Depends(ADMIN)):
    from ..agendador import agenda

    resultado = agenda.executar(nome)
    auditoria.historico(u["login"], "job", "executar_agora", chave=nome, depois={"resultado": resultado})
    return parcial(
        request,
        "parciais/admin_jobs.html",
        {"jobs": _jobs()},
        headers=_aviso("erro" if resultado.startswith("ERRO") else "ok", f"{nome}: {resultado}"),
    )


# ------------------------------------------------------------------ histórico
@rotas.get("/admin/historico")
def tela_historico(request: Request, objeto: str = "", pagina_n: int = 1, u: dict = Depends(ADMIN)):
    linhas = bd.linhas(
        """SELECT * FROM configuracao.historico WHERE (:o = '' OR objeto = :o)
                          ORDER BY ocorrido_em DESC, id_historico DESC LIMIT 50 OFFSET :off""",
        o=objeto,
        off=(max(1, pagina_n) - 1) * 50,
    )
    objetos = [
        r["objeto"] for r in bd.linhas("SELECT DISTINCT objeto FROM configuracao.historico ORDER BY objeto")
    ]
    acessos = bd.linhas("SELECT * FROM orquestracao.log_acesso ORDER BY ocorrido_em DESC LIMIT 30")
    return pagina(
        request,
        "paginas/admin_historico.html",
        {"linhas": linhas, "objeto": objeto, "objetos": objetos, "pagina_n": pagina_n, "acessos": acessos},
    )


# ------------------------------------------------------------------ restaurar demonstração
@rotas.get("/admin/restaurar")
def tela_restaurar(request: Request, u: dict = Depends(ADMIN)):
    return pagina(request, "paginas/admin_restaurar.html", {"dev": carregar().desenvolvimento})


@rotas.post("/admin/restaurar")
def restaurar(request: Request, confirmacao: str = Form(""), u: dict = Depends(ADMIN)):
    if not carregar().desenvolvimento:
        raise HTTPException(403, "Só é possível restaurar com AMBIENTE=desenvolvimento.")
    if confirmacao.strip() != "RESTAURAR":
        return pagina(
            request,
            "paginas/admin_restaurar.html",
            {"dev": True, "erro": "Digite RESTAURAR (em maiúsculas) para confirmar."},
            status_code=400,
        )
    from db_init.restaurar import restaurar as executar_restauracao

    auditoria.historico(u["login"], "demonstracao", "restaurar_inicio")
    resultado = executar_restauracao()
    auditoria.historico(u["login"], "demonstracao", "restaurar", depois={"backup": resultado["backup"]})
    auditoria.acesso("RESTAURAR_DEMO", login=u["login"], detalhe={"backup": resultado["backup"]})
    from ..roteamento import assuntos as cache_assuntos

    cache_assuntos.recarregar()
    parametros.limpar_cache()
    r = RedirectResponse("/entrar", status_code=303)
    r.delete_cookie(sessao.COOKIE)
    return com_aviso(
        r, "ok", f"Dados de demonstração recriados. Backup em {resultado['backup']}. Entre de novo."
    )
