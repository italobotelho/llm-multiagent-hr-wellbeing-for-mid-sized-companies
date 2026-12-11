"""Sessões no servidor (orquestracao.sessao). O cookie guarda um valor aleatório; o banco, só o sha256.

Quem chama: login (criar), middleware (carregar), sair (encerrar), limpeza (job).
"""

from __future__ import annotations

from datetime import timedelta

from sinergia_comum import tempo

from .. import bd, parametros, seguranca

COOKIE = "sinergia_sessao"


def criar(id_usuario: int, ip: str | None, agente_usuario: str | None) -> tuple[str, str]:
    valor = seguranca.aleatorio(32)
    csrf = seguranca.aleatorio(24)
    horas = parametros.obter("sessao_horas", 8)
    bd.executar(
        """INSERT INTO orquestracao.sessao (id_sessao, id_usuario, csrf, expira_em, ip, agente_usuario)
                   VALUES (:s, :u, :c, :e, :ip, :ua)""",
        s=seguranca.sha256(valor),
        u=id_usuario,
        c=csrf,
        e=tempo.agora() + timedelta(hours=horas),
        ip=ip,
        ua=(agente_usuario or "")[:300],
    )
    return valor, csrf


def carregar(valor: str | None) -> dict | None:
    if not valor:
        return None
    u = bd.linha(
        """
        SELECT s.id_sessao, s.csrf, u.id_usuario, u.login, u.nome_exibicao, u.perfil, u.id_colaborador, u.ativo,
               u.trocar_senha, u.aceitou_privacidade_em
        FROM orquestracao.sessao s JOIN cadastro.usuario u USING (id_usuario)
        WHERE s.id_sessao = :s AND s.expira_em > now()""",
        s=seguranca.sha256(valor),
    )
    if not u or not u["ativo"]:
        return None
    bd.executar(
        """UPDATE orquestracao.sessao SET ultimo_acesso = now()
           WHERE id_sessao = :s
             AND (ultimo_acesso IS NULL OR ultimo_acesso < now() - interval '60 seconds')""",
        s=u["id_sessao"],
    )
    if u["perfil"] == "GESTOR":
        u["setores"] = [
            r["id_setor"]
            for r in bd.linhas(
                "SELECT id_setor FROM cadastro.usuario_setor WHERE id_usuario = :u", u=u["id_usuario"]
            )
        ]
    else:
        u["setores"] = []
    return u


def encerrar(valor: str | None) -> None:
    if valor:
        bd.executar("DELETE FROM orquestracao.sessao WHERE id_sessao = :s", s=seguranca.sha256(valor))


def encerrar_do_usuario(id_usuario: int) -> None:
    bd.executar("DELETE FROM orquestracao.sessao WHERE id_usuario = :u", u=id_usuario)
