"""Tabela evento → ações (seção 8.4) como DADOS.

Cada evento de um RESULTADO vira uma lista de Reações: chamar um agente (com o payload montado a
partir do caso) ou executar uma ação interna do A0. `condicao` decide se a reação vale para o caso.
Os testes conferem cada linha desta tabela.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

Ctx = dict  # {"caso": dict|None, "evento": dict, "resultado": dict, "tarefa": dict}


def _periodo(ctx: Ctx) -> dict:
    a = (ctx.get("caso") or {}).get("dados_atestado") or {}
    return {"inicio": a.get("inicio"), "fim": a.get("fim")}


def _id_atestado(ctx: Ctx):
    caso = ctx.get("caso") or {}
    return ctx["evento"].get("dados", {}).get("id_atestado") or caso.get("id_atestado")


def _p_abrir(ctx: Ctx) -> dict:
    caso = ctx["caso"]
    return {
        "id_caso": caso["id_caso"],
        "id_atestado": _id_atestado(ctx),
        "periodo": _periodo(ctx),
        "origem": caso["origem"],
        "situacao_validacao": caso.get("situacao_validacao"),
    }


def _p_verificar(ctx: Ctx) -> dict:
    caso = ctx["caso"]
    return {"id_caso": caso["id_caso"], "id_colaborador": caso["id_colaborador"], "periodo": _periodo(ctx)}


TIPO_AVISO_DECISAO = {"validar": "validado", "rejeitar": "rejeitado", "pedir_correcao": "correcao_pedida"}


def _p_avisar(tipo: str | Callable[[Ctx], str]) -> Callable[[Ctx], dict]:
    def montar(ctx: Ctx) -> dict:
        caso = ctx.get("caso") or {}
        dados = ctx["evento"].get("dados", {})
        t = tipo(ctx) if callable(tipo) else tipo
        return {
            "tipo": t,
            "id_caso": caso.get("id_caso"),
            "id_atestado": _id_atestado(ctx) if caso else None,
            "motivo": dados.get("motivo") or caso.get("motivo_decisao_rh"),
            "assunto": dados.get("assunto"),
            "id_conversa_humana": dados.get("id_conversa_humana"),
        }

    return montar


def _tipo_decisao(ctx: Ctx) -> str:
    return TIPO_AVISO_DECISAO.get(ctx["evento"].get("dados", {}).get("decisao"), "validado")


def _caso_validado(ctx: Ctx) -> bool:
    return (ctx.get("caso") or {}).get("estado") == "VALIDADO"


def _decisao_validar(ctx: Ctx) -> bool:
    return ctx["evento"].get("dados", {}).get("decisao") == "validar" and _caso_validado(ctx)


@dataclass(frozen=True)
class Reacao:
    tipo: str  # "agente" ou "interna"
    nome: str  # ação do catálogo ou nome da ação interna (processador.INTERNAS)
    payload: Callable[[Ctx], dict] = field(default=lambda ctx: {})
    condicao: Callable[[Ctx], bool] | None = None
    descricao: str = ""


EVENTOS: dict[str, list[Reacao]] = {
    "atestado.registrado": [
        Reacao(
            "agente",
            "a3.abrir_acompanhamento",
            _p_abrir,
            descricao='e-mail "Recebemos seu atestado" e prazos',
        ),
        Reacao("agente", "a3.verificar_caso", _p_verificar, _caso_validado, "se VALIDADO, confere o ponto"),
    ],
    "atestado.em_validacao_rh": [
        Reacao("interna", "notificar_fila_rh", descricao="aviso no painel do RH"),
        Reacao(
            "agente", "a3.avisar_evento", _p_avisar("em_analise"), descricao="avisa o funcionário: em análise"
        ),
    ],
    "atestado.decisao_rh": [
        Reacao(
            "agente",
            "a3.avisar_evento",
            _p_avisar(_tipo_decisao),
            descricao="validado, rejeitado ou correção pedida",
        ),
        Reacao("agente", "a3.verificar_caso", _p_verificar, _decisao_validar, "se validado, confere o ponto"),
    ],
    "atestado.invalido": [
        Reacao("interna", "manter_novo", descricao="mostra a mensagem do A1; caso fica em NOVO")
    ],
    "atestado.baixa_registrada": [Reacao("interna", "registrar_baixa", descricao="registra no caso")],
    "solicitacao_epi.aberta": [Reacao("interna", "avisar_tst", descricao="avisa o TST no painel")],
    "prazo_legal": [Reacao("interna", "escalar_rh", descricao="escala ao RH (e SESMT)")],
    "alerta.sem_resposta": [Reacao("interna", "reescalar", descricao="reescala ao RH")],
    "mensagem_rh.nova": [
        Reacao(
            "agente",
            "a3.avisar_evento",
            _p_avisar("nova_mensagem_rh"),
            descricao="avisa: nova mensagem do RH",
        )
    ],
}


def reacoes(evento: dict, ctx_base: Ctx) -> list[tuple[Reacao, dict]]:
    """Reações que valem para este evento, já com o payload montado."""
    ctx = {**ctx_base, "evento": evento}
    saida = []
    for r in EVENTOS.get(evento.get("tipo"), []):
        if r.condicao is None or r.condicao(ctx):
            saida.append((r, r.payload(ctx)))
    return saida
