"""Fila de entrega (orquestracao.entrega): quem recebe, por qual canal e quando.

Regras (seção 10.7):
- conversa e mensagens do caso saem na hora;
- lembretes, avisos e alertas esperam se a pessoa estiver fora da jornada, afastada ou de férias
  (exceto os do próprio caso e os obrigatórios), com motivo_espera;
- e-mail só se preferencia_aviso = PAINEL_EMAIL e o e-mail estiver confirmado;
- o que é obrigatório (protocolo do atestado, prazos legais) sempre aparece no painel na hora.
Status: ENFILEIRADA → ENVIADA → ENTREGUE → LIDA; falha → ERRO e nova tentativa até envio_max_tentativas.
"""

from __future__ import annotations

import html
import logging
from datetime import datetime, time, timedelta

from sinergia_comum import tempo
from sinergia_comum.config import carregar
from sinergia_comum.protecao import remover_dados_sensiveis

from .. import bd, fundo, parametros, seguranca
from . import email as smtp

log = logging.getLogger("a0.entrega")


def destinatarios(para: dict, con=None) -> list[dict]:
    """Resolve `para {perfil, id_colaborador}` em usuários ativos."""
    if para.get("id_colaborador"):
        return bd.linhas(
            """SELECT u.id_usuario, u.perfil, c.* FROM cadastro.usuario u JOIN cadastro.colaborador c USING (id_colaborador)
                            WHERE u.id_colaborador = :c AND u.ativo AND c.situacao = 'ATIVO'""",
            con,
            c=int(para["id_colaborador"]),
        )
    perfil = (para.get("perfil") or "").upper()
    if perfil in ("RH", "TST", "GESTOR", "AUDITOR", "ADMIN", "SESMT"):
        perfil = "TST" if perfil == "SESMT" else perfil
        return bd.linhas(
            "SELECT id_usuario, perfil, NULL::integer AS id_colaborador FROM cadastro.usuario WHERE perfil = :p AND ativo",
            con,
            p=perfil,
        )
    return []


def _proximo_turno(c: dict, a_partir: datetime) -> datetime:
    d = a_partir.date()
    for _ in range(10):
        inicio = datetime.combine(d, c["jornada_inicio"], tzinfo=tempo.FUSO)
        if d.weekday() < 5 and inicio > a_partir:
            return inicio
        d += timedelta(days=1)
    return a_partir + timedelta(hours=12)


def motivo_espera(c: dict, agora: datetime, con=None) -> tuple[str | None, datetime]:
    """Para avisos e lembretes: devolve (motivo, quando entregar). Sem motivo = agora."""
    if not c.get("id_colaborador"):
        return None, agora
    hoje = agora.date()
    afast = bd.valor(
        """SELECT max(fim) FROM afastamento.atestado WHERE id_colaborador = :c
                        AND situacao_validacao <> 'REJEITADO' AND :h BETWEEN inicio AND fim""",
        con,
        c=c["id_colaborador"],
        h=hoje,
    )
    if afast:
        return "Afastado: entrega no retorno", _proximo_turno(
            c, datetime.combine(afast, time(23, 59), tzinfo=tempo.FUSO)
        )
    ferias = bd.valor(
        """SELECT max(fim) FROM cadastro.ferias WHERE id_colaborador = :c AND situacao <> 'CANCELADA'
                         AND :h BETWEEN inicio AND fim""",
        con,
        c=c["id_colaborador"],
        h=hoje,
    )
    if ferias:
        return "De férias: entrega na volta", _proximo_turno(
            c, datetime.combine(ferias, time(23, 59), tzinfo=tempo.FUSO)
        )
    ini, fim = c["jornada_inicio"], c["jornada_fim"]
    agora_t = agora.timetz().replace(tzinfo=None)
    if ini < fim:
        dentro = agora.weekday() < 5 and (ini <= agora_t <= fim)
    else:
        # Turno noturno atravessa a meia-noite: começa seg–sex (weekday < 5) e termina ter–sáb (1 <= weekday <= 5).
        dentro = (agora.weekday() < 5 and agora_t >= ini) or (1 <= agora.weekday() <= 5 and agora_t <= fim)
    if not dentro:
        return "Fora da jornada: entrega no início do próximo turno", _proximo_turno(c, agora)
    return None, agora


def enfileirar(
    saida: dict, *, origem: str, autor: str, id_caso: int | None = None, obrigatoria: bool = False, con=None
) -> list[int]:
    """Grava as entregas de uma Saída. Idempotente por (origem, canal, destinatário). Devolve ids de e-mail a enviar já."""
    agora = tempo.agora()
    tipo = saida.get("tipo", "mensagem")
    titulo = remover_dados_sensiveis(saida.get("titulo") or "")
    texto = remover_dados_sensiveis(saida.get("texto") or "")
    fontes = [f if isinstance(f, str) else f.get("titulo", str(f)) for f in (saida.get("fontes") or [])]
    if fontes:
        texto += "\n\nFonte: " + "; ".join(fontes)
    canais = saida.get("canais_sugeridos") or ["painel"]
    agendada = saida.get("agendar_para")
    emails_agora: list[int] = []
    for d in destinatarios(saida.get("para") or {}, con):
        espera, quando = None, agora
        if tipo != "mensagem" and not id_caso and not obrigatoria:
            espera, quando = motivo_espera(d, agora, con)
        if agendada:
            quando = max(quando, datetime.fromisoformat(str(agendada)))
        painel_ja = obrigatoria or quando <= agora
        bd.executar(
            """INSERT INTO orquestracao.entrega (destinatario, canal, tipo, titulo, texto, status, motivo_espera, agendar_para,
                       entregue_em, id_saida_origem, id_caso, obrigatoria, sensivel, autor, tentativas)
                       VALUES (:d, 'PAINEL', :t, :ti, :tx, :s, :m, :q, :ent, :o, :c, :ob, :se, :a, :n)
                       ON CONFLICT (id_saida_origem, canal, destinatario) DO NOTHING""",
            con,
            d=d["id_usuario"],
            t=tipo,
            ti=titulo,
            tx=texto,
            s="ENTREGUE" if painel_ja else "ENFILEIRADA",
            m=None if painel_ja else espera,
            q=agora if painel_ja else quando,
            ent=agora if painel_ja else None,
            o=origem,
            c=id_caso,
            ob=obrigatoria,
            se=bool(saida.get("sensivel")),
            a=autor,
            n=1 if painel_ja else 0,
        )
        quer_email = (
            "email" in canais
            and d.get("preferencia_aviso") == "PAINEL_EMAIL"
            and d.get("email")
            and d.get("email_confirmado_em")
        )
        if quer_email and not saida.get("sensivel"):
            novo = bd.valor(
                """INSERT INTO orquestracao.entrega (destinatario, canal, tipo, titulo, texto, status, motivo_espera, agendar_para,
                               id_saida_origem, id_caso, obrigatoria, sensivel, autor)
                               VALUES (:d, 'EMAIL', :t, :ti, :tx, 'ENFILEIRADA', :m, :q, :o, :c, :ob, false, :a)
                               ON CONFLICT (id_saida_origem, canal, destinatario) DO NOTHING RETURNING id_entrega""",
                con,
                d=d["id_usuario"],
                t=tipo,
                ti=titulo,
                tx=texto,
                m=espera if quando > agora else None,
                q=quando,
                o=origem,
                c=id_caso,
                ob=obrigatoria,
                a=autor,
            )
            if novo and quando <= agora:
                emails_agora.append(novo)
    return emails_agora


def mandar_emails(ids: list[int]) -> None:
    """Dispara os e-mails em segundo plano (depois do commit)."""
    for i in ids:
        fundo.enviar(enviar_email, i)


def entregar_simples(
    id_usuario: int,
    titulo: str,
    texto: str,
    *,
    tipo: str = "mensagem",
    origem: str,
    autor: str = "A0",
    id_caso: int | None = None,
    email: bool = False,
    con=None,
) -> list[int]:
    """Atalho para mensagens próprias do A0 (avisos ao RH, ao TST...)."""
    u = bd.linha(
        "SELECT id_colaborador, perfil FROM cadastro.usuario WHERE id_usuario = :u", con, u=id_usuario
    )
    para = {"perfil": u["perfil"], "id_colaborador": u["id_colaborador"]} if u else {}
    if u and not u["id_colaborador"]:
        # usuário interno (RH, TST...): entrega direta só para ele
        bd.executar(
            """INSERT INTO orquestracao.entrega (destinatario, canal, tipo, titulo, texto, status, entregue_em, id_saida_origem,
                       id_caso, autor, tentativas) VALUES (:d, 'PAINEL', :t, :ti, :tx, 'ENTREGUE', now(), :o, :c, :a, 1)
                       ON CONFLICT (id_saida_origem, canal, destinatario) DO NOTHING""",
            con,
            d=id_usuario,
            t=tipo,
            ti=titulo,
            tx=texto,
            o=origem,
            c=id_caso,
            a=autor,
        )
        return []
    return enfileirar(
        {
            "tipo": tipo,
            "para": para,
            "titulo": titulo,
            "texto": texto,
            "canais_sugeridos": ["painel", "email"] if email else ["painel"],
        },
        origem=origem,
        autor=autor,
        id_caso=id_caso,
        con=con,
    )


def avisar_perfil(
    perfil: str, titulo: str, texto: str, *, origem: str, id_caso: int | None = None, con=None
) -> None:
    for d in destinatarios({"perfil": perfil}, con):
        entregar_simples(
            d["id_usuario"], titulo, texto, tipo="alerta", origem=origem, id_caso=id_caso, con=con
        )


def link_lida(id_entrega: int) -> str:
    return (
        f"{carregar().a0_url_publica}/entregas/{id_entrega}/lida?token={seguranca.gerar('lida', id_entrega)}"
    )


def enviar_email(id_entrega: int) -> bool:
    e = bd.linha(
        """SELECT e.*, c.email, c.nome FROM orquestracao.entrega e JOIN cadastro.usuario u ON u.id_usuario = e.destinatario
                    JOIN cadastro.colaborador c USING (id_colaborador) WHERE e.id_entrega = :i""",
        i=id_entrega,
    )
    if not e or e["status"] not in ("ENFILEIRADA", "ERRO"):
        return False
    maximo = parametros.obter("envio_max_tentativas", 3)
    link = link_lida(id_entrega)
    corpo = f"{e['texto']}\n\nMarcar como lida: {link}\n\n— SinergIA · Metalúrgica Horizonte (mensagem automática, dados fictícios)"
    corpo_html = (
        f"<div style='font-family:Inter,Arial,sans-serif;max-width:560px'>"
        f"<p style='font-size:20px;font-weight:800;color:#0F172A'>Sinerg<span style='color:#DB2777'>IA</span></p>"
        f"<h2 style='color:#7C3AED'>{html.escape(e['titulo'])}</h2>"
        f"<p style='white-space:pre-line;color:#0F172A'>{html.escape(e['texto'])}</p>"
        f"<p><a href='{html.escape(link)}' style='background:#7C3AED;color:#fff;padding:10px 16px;border-radius:12px;"
        f"text-decoration:none'>Marcar como lida</a></p>"
        f"<p style='color:#64748B;font-size:12px'>SinergIA · Metalúrgica Horizonte · mensagem automática (dados fictícios)</p></div>"
    )
    try:
        smtp.enviar(e["email"], e["titulo"], corpo, corpo_html)
        bd.executar(
            """UPDATE orquestracao.entrega SET status = 'ENVIADA', enviada_em = now(), tentativas = tentativas + 1,
                       erro = NULL, motivo_espera = NULL WHERE id_entrega = :i""",
            i=id_entrega,
        )
        return True
    except OSError as exc:
        tent = bd.valor(
            """UPDATE orquestracao.entrega SET status = 'ERRO', tentativas = tentativas + 1, erro = :e,
                           agendar_para = now() + interval '2 minutes' WHERE id_entrega = :i RETURNING tentativas""",
            i=id_entrega,
            e=f"{exc.__class__.__name__}: {str(exc)[:200]}",
        )
        log.warning("e-mail %s falhou (tentativa %s): %s", id_entrega, tent, exc)
        if tent >= maximo:
            avisar_perfil(
                "RH",
                "Falha ao enviar e-mail",
                f'Não foi possível enviar "{e["titulo"]}" para {e["nome"]} '
                f"depois de {tent} tentativas. A mensagem continua no painel da pessoa.",
                origem=f"falha-email:{id_entrega}",
            )
        return False


def entregar_pendentes() -> dict:
    """Job `entregas`: libera o painel que venceu e envia/reenvia os e-mails."""
    painel = bd.executar("""UPDATE orquestracao.entrega SET status = 'ENTREGUE', entregue_em = now(), motivo_espera = NULL, tentativas = 1
                            WHERE canal = 'PAINEL' AND status = 'ENFILEIRADA' AND agendar_para <= now()""")
    maximo = parametros.obter("envio_max_tentativas", 3)
    ids = [
        r["id_entrega"]
        for r in bd.linhas(
            """SELECT id_entrega FROM orquestracao.entrega WHERE canal = 'EMAIL'
              AND ((status = 'ENFILEIRADA') OR (status = 'ERRO' AND tentativas < :m)) AND agendar_para <= now()
              ORDER BY id_entrega LIMIT 50""",
            m=maximo,
        )
    ]
    enviados = sum(1 for i in ids if enviar_email(i))
    return {"painel": painel, "emails": enviados, "tentados": len(ids)}


def marcar_lida(id_entrega: int, id_usuario: int | None = None) -> bool:
    filtro = "AND destinatario = :u" if id_usuario else ""
    return bool(
        bd.executar(
            f"""UPDATE orquestracao.entrega SET status = 'LIDA', lida_em = COALESCE(lida_em, now())
                                WHERE id_entrega = :i {filtro} AND status IN ('ENTREGUE', 'ENVIADA', 'LIDA')""",
            i=id_entrega,
            u=id_usuario,
        )
    )
