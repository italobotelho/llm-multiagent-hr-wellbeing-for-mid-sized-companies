"""Decide o assunto de uma mensagem: (1) anexo ou botão; (2) palavra-chave; (3) LLM rápido com a lista de
assuntos; (4) menu. Regras primeiro, LLM só quando é preciso critério.

Devolve uma Rota com o porquê (vai para o rastro e para "Testar roteamento" do admin).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .. import llm
from . import assuntos

CONFIANCA_MINIMA = 0.5

_SINAIS_ACAO_ATESTADO = (
    "quero mandar",
    "quero enviar",
    "preciso mandar",
    "preciso enviar",
    "mandar atestado",
    "enviar atestado",
    "mandar meu",
    "enviar meu",
    "anexo",
    "anexar",
    "anexei",
    "segue o atestado",
    "segue meu",
    "faltei",
    "vou faltar",
    "preciso entregar",
    "entregar meu",
    "registrar ausencia",
    "registrar meu",
    "meu atestado",
    "minha declaracao",
    "fui ao medico",
    "fui no medico",
    "estou doente",
    "tive consulta",
)

_SINAIS_NORMA_ATESTADO = (
    "quem ",
    "perde ",
    "perder ",
    "abona",
    "desconta",
    "conta para",
    "quantos dias",
    "qual o prazo",
    "qual e o prazo",
    "como funciona",
    "tenho direito",
    "pode tirar",
    "e verdade",
    "regra",
    "lei",
    "politica",
    "interfere",
)


def _eh_mencao_normativa_atestado(texto: str) -> bool:
    """Diferencia pergunta normativa ('quem está de atestado perde férias?') de envio/relato de ausência."""
    t = assuntos.normalizar(texto)
    if not t:
        return False
    if any(s in t for s in _SINAIS_ACAO_ATESTADO):
        return False
    return "?" in (texto or "") or any(s in t for s in _SINAIS_NORMA_ATESTADO)


def _alvo_assunto(a: dict | None) -> str:
    intencao = (a or {}).get("intencao") or ""
    if intencao in ("SENSIVEL", "ATESTADO", "RH", "FORA_ESCOPO"):
        return intencao
    if intencao.startswith("F"):
        return "A2"
    return "OUTRO"


def _eh_par_composto_valido(a: dict, b: dict) -> bool:
    ta, tb = _alvo_assunto(a), _alvo_assunto(b)
    return {ta, tb} in ({"ATESTADO", "A2"}, {"RH", "A2"})


@dataclass
class Rota:
    como: str  # anexo, botao, palavra, llm, menu, llm_indisponivel
    assunto: dict | None = None
    palavra: str | None = None
    confianca: float | None = None
    motivo: str = ""
    usou_llm: bool = False
    modelo: str | None = None
    secundaria: Rota | None = None

    @property
    def intencao(self) -> str | None:
        return (self.assunto or {}).get("intencao")

    def resumo(self) -> dict:
        d = asdict(self)
        d["assunto"] = (
            {"id_assunto": self.assunto["id_assunto"], "nome": self.assunto["nome"]} if self.assunto else None
        )
        d["secundaria"] = self.secundaria.resumo() if self.secundaria else None
        return d


def _montar_rota_composta(
    prim_tuple: tuple[dict, str],
    sec_tuple: tuple[dict, str],
    *,
    como: str,
    confianca: float | None = 1.0,
    usou_llm: bool = False,
    modelo: str | None = None,
) -> Rota:
    # Mantém ATESTADO ou RH como rota primária e A2 (F*) como secundária.
    (a1, p1), (a2, p2) = prim_tuple, sec_tuple
    if _alvo_assunto(a1) == "A2" and _alvo_assunto(a2) in ("ATESTADO", "RH"):
        (a1, p1), (a2, p2) = (a2, p2), (a1, p1)
    sec = Rota(
        como,
        a2,
        palavra=p2 or None,
        confianca=confianca,
        motivo=f"Demanda secundária {a2['nome']}" + (f' ("{p2}")' if p2 else ""),
        usou_llm=usou_llm,
        modelo=modelo,
    )
    motivo = f"Rota composta: {a1['nome']} + {a2['nome']}" + (
        f' (palavras "{p1}" e "{p2}")' if p1 and p2 else ""
    )
    return Rota(
        como,
        a1,
        palavra=p1 or None,
        confianca=confianca,
        motivo=motivo,
        usou_llm=usou_llm,
        modelo=modelo,
        secundaria=sec,
    )


def classificar(texto: str, *, anexo: bool = False, id_assunto_botao: int | None = None) -> Rota:
    achados = assuntos.todos_por_palavra(texto) if (texto or "").strip() else []
    sensivel = next(((a, p) for a, p in achados if a.get("intencao") == "SENSIVEL"), None)
    if sensivel:
        a, palavra = sensivel
        return Rota(
            "palavra",
            a,
            palavra=palavra,
            confianca=1.0,
            motivo=f'Palavra-chave "{palavra}" do assunto {a["nome"]}',
        )

    if anexo:
        a = assuntos.por_intencao("ATESTADO")
        f_match = next(((fa, fp) for fa, fp in achados if _alvo_assunto(fa) == "A2"), None)
        if f_match and a:
            fa, fp = f_match
            sec = Rota(
                "palavra", fa, palavra=fp, confianca=1.0, motivo=f'Palavra-chave "{fp}" de {fa["nome"]}'
            )
            return Rota(
                "anexo",
                a,
                motivo=f"Mensagem com anexo (Atestado) e dúvida adicional ({fa['nome']})",
                secundaria=sec,
            )
        return Rota("anexo", a, motivo="Mensagem com anexo vai para o Atestado")

    if id_assunto_botao:
        a = assuntos.por_id(id_assunto_botao)
        if a and a["ativo"]:
            return Rota("botao", a, motivo=f"Botão do menu: {a['nome']}")

    if achados:
        uteis = [(a, p) for a, p in achados if a.get("intencao") != "FORA_ESCOPO"] or achados
        tem_a2 = any(_alvo_assunto(a) == "A2" for a, _ in uteis)
        tem_atestado = any(_alvo_assunto(a) == "ATESTADO" for a, _ in uteis)
        if tem_a2 and tem_atestado and _eh_mencao_normativa_atestado(texto):
            uteis = [(a, p) for a, p in uteis if _alvo_assunto(a) != "ATESTADO"]

        if len(uteis) >= 2:
            for i, par_i in enumerate(uteis):
                for par_j in uteis[i + 1 :]:
                    if _eh_par_composto_valido(par_i[0], par_j[0]):
                        return _montar_rota_composta(par_i, par_j, como="palavra")

        a, palavra = uteis[0]
        return Rota(
            "palavra",
            a,
            palavra=palavra,
            confianca=1.0,
            motivo=f'Palavra-chave "{palavra}" do assunto {a["nome"]}',
        )

    if not (texto or "").strip():
        return Rota("menu", motivo="Mensagem vazia")
    try:
        r = llm.classificar_assunto(texto, assuntos.ativos())
    except llm.LLMIndisponivel as exc:
        return Rota(
            "llm_indisponivel", motivo=f"O assistente está indisponível: {str(exc)[:120]}", usou_llm=True
        )
    if r is None:
        return Rota("menu", motivo="Nenhuma palavra-chave e o LLM está em modo falso: mostra o menu")
    c, modelo = r
    a = assuntos.por_id(c.id_assunto) if c.id_assunto else None
    if a and a["ativo"] and c.confianca >= CONFIANCA_MINIMA:
        if a.get("intencao") == "SENSIVEL":
            return Rota(
                "llm", a, confianca=c.confianca, motivo=f"LLM: {c.motivo}", usou_llm=True, modelo=modelo
            )
        b = assuntos.por_id(c.id_assunto_secundario) if getattr(c, "id_assunto_secundario", None) else None
        if b and b["ativo"] and b.get("intencao") != "SENSIVEL" and _eh_par_composto_valido(a, b):
            if not (
                (_alvo_assunto(a) == "ATESTADO" or _alvo_assunto(b) == "ATESTADO")
                and _eh_mencao_normativa_atestado(texto)
            ):
                return _montar_rota_composta(
                    (a, ""),
                    (b, ""),
                    como="llm",
                    confianca=c.confianca,
                    usou_llm=True,
                    modelo=modelo,
                )
        return Rota("llm", a, confianca=c.confianca, motivo=f"LLM: {c.motivo}", usou_llm=True, modelo=modelo)
    return Rota(
        "menu",
        confianca=c.confianca,
        motivo=f"LLM sem confiança suficiente ({c.confianca:.2f}): {c.motivo}",
        usou_llm=True,
        modelo=modelo,
    )
