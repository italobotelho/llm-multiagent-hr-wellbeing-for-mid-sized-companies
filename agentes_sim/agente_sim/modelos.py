"""Modelos de resposta (seção 9.2): carrega os JSON de modelos/<AGENTE>/ e preenche as variáveis.

Um valor que é exatamente "{{x}}" vira o valor com tipo (número, nulo...); dentro de um texto maior,
vira texto. Variáveis saem da TAREFA (payload, registro_inicial, contexto).
"""

from __future__ import annotations

import json
import re
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from sinergia_contratos import ACOES, Resultado, Tarefa

from .textos import AVISO_PADRAO, AVISOS_A3, RESPOSTA_PADRAO, RESPOSTAS_A2

PASTA = Path(__file__).parent / "modelos"
FUSO = ZoneInfo("America/Sao_Paulo")
_VAR = re.compile(r"\{\{\s*(\w+)\s*\}\}")


def _br(d: str | None) -> str:
    try:
        return date.fromisoformat(str(d)[:10]).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return str(d or "")


def _mais_uteis(d: date, n: int) -> date:
    while n:
        d += timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


def variantes(agente: str, acao: str) -> list[str]:
    """Variantes da ação (arquivos <acao>__<variante>.json) + as de erro comuns."""
    proprias = sorted(p.stem.split("__", 1)[1] for p in (PASTA / agente).glob(f"{acao}__*.json"))
    comuns = sorted(p.stem.split("__", 1)[1] for p in (PASTA / "comum").glob("qualquer__*.json"))
    return proprias + comuns


def padroes(agente: str) -> dict[str, str]:
    return json.loads((PASTA / agente / "padroes.json").read_text(encoding="utf-8"))


def carregar(agente: str, acao: str, variante: str) -> dict:
    caminho = PASTA / agente / f"{acao}__{variante}.json"
    if not caminho.exists():
        caminho = PASTA / "comum" / f"qualquer__{variante}.json"
    if not caminho.exists():
        raise KeyError(f"variante {variante!r} não existe para {acao}")
    return json.loads(caminho.read_text(encoding="utf-8"))


def escolher_variante(agente: str, tarefa: dict, escolhida: str | None) -> str:
    """Variantes "virtuais": seguem a própria TAREFA (decisão do RH, intenção da pergunta)."""
    v = escolhida or padroes(agente).get(tarefa["acao"]) or variantes(agente, tarefa["acao"])[0]
    p = tarefa.get("payload") or {}
    if v == "conforme_decisao":
        return {"validar": "validado", "rejeitar": "rejeitado", "pedir_correcao": "correcao"}.get(
            p.get("decisao"), "validado"
        )
    if v == "conforme_intencao":
        return "relato_epi" if p.get("subtipo") == "avaria" else "com_fonte"
    return v


def variaveis(tarefa: dict) -> dict:
    p = tarefa.get("payload") or {}
    ri = tarefa.get("registro_inicial") or {}
    ctx = tarefa.get("contexto") or {}
    corr = tarefa.get("correlacao") or {}
    form = p.get("formulario") or p.get("atestado_confirmado") or {}
    hoje = datetime.now(FUSO).date()
    inicio = str(form.get("inicio") or ri.get("inicio_informado") or hoje.isoformat())[:10]
    try:
        d_inicio = date.fromisoformat(inicio)
    except ValueError:
        d_inicio = hoje
    dias = int(form.get("dias") or ri.get("dias_informados") or 1)
    fim = d_inicio + timedelta(days=max(dias, 1) - 1)
    emissao = str(form.get("data_emissao") or inicio)[:10]
    prof = form.get("profissional") or {}
    nome_completo = ri.get("nome") or p.get("nome") or "Colaborador"
    id_caso = corr.get("id_caso")
    id_atestado = p.get("id_atestado") or (
        90000 + int(id_caso) if id_caso else 90000 + uuid.uuid4().int % 9999
    )
    try:
        prazo = _mais_uteis(date.fromisoformat(emissao), 2)
    except ValueError:
        prazo = _mais_uteis(hoje, 2)
    intencao = str(p.get("intencao") or "")
    resposta, fonte = RESPOSTAS_A2.get(intencao[:2], RESPOSTA_PADRAO)
    tipo_ev = p.get("tipo") or ""
    v = {
        "id_caso": id_caso,
        "thread_id": corr.get("thread_id"),
        "id_colaborador": ctx.get("id_colaborador"),
        "perfil": p.get("perfil") or ctx.get("perfil") or "COLABORADOR",
        "nome": nome_completo.split()[0],
        "nome_completo": nome_completo,
        "inicio": d_inicio.isoformat(),
        "fim": fim.isoformat(),
        "dias": dias,
        "dias_mais_um": dias + 1,
        "inicio_br": d_inicio.strftime("%d/%m/%Y"),
        "fim_antes_br": (d_inicio - timedelta(days=1)).strftime("%d/%m/%Y"),
        "data_emissao": emissao,
        "tipo_atestado": form.get("tipo") or ri.get("tipo_informado") or "ATESTADO_MEDICO",
        "profissional_nome": prof.get("nome") or "Dra. Helena Prado",
        "profissional_conselho": prof.get("conselho") or "CRM",
        "profissional_numero": str(prof.get("numero") or "123456"),
        "profissional_uf": prof.get("uf") or "SP",
        "clinica": form.get("clinica") or "Clínica Saúde Integrada Campinas",
        "id_atestado": int(id_atestado),
        "prazo": prazo.isoformat(),
        "prazo_br": prazo.strftime("%d/%m/%Y"),
        "pergunta": p.get("pergunta") or p.get("texto") or "",
        "intencao": intencao,
        "resposta_intencao": resposta,
        "fonte_intencao": fonte,
        "motivo": p.get("motivo"),
        "recebido_por": p.get("recebido_por") or "rh",
        "competencia": p.get("competencia") or hoje.replace(day=1).isoformat(),
        "id_solicitacao_epi": 5000 + uuid.uuid4().int % 4000,
        "data_referencia": p.get("data_referencia") or hoje.isoformat(),
        "assunto": p.get("assunto") or "sua conversa",
    }
    v["profissional_texto"] = (
        f"{v['profissional_nome']} {v['profissional_conselho']}-{v['profissional_uf']} {v['profissional_numero']}"
    )
    titulo, texto = AVISOS_A3.get(tipo_ev, AVISO_PADRAO)
    fmt = {**v, "motivo": v["motivo"] or "não informado"}
    v["titulo_evento"], v["texto_evento"] = titulo.format(**fmt), texto.format(**fmt)
    return v


def _preencher(obj, v: dict):
    if isinstance(obj, dict):
        return {k: _preencher(x, v) for k, x in obj.items()}
    if isinstance(obj, list):
        return [_preencher(x, v) for x in obj]
    if isinstance(obj, str):
        inteiro = _VAR.fullmatch(obj.strip())
        if inteiro:
            return v.get(inteiro.group(1))
        return _VAR.sub(lambda m: "" if v.get(m.group(1)) is None else str(v.get(m.group(1))), obj)
    return obj


def montar_resultado(
    agente: str, tarefa: dict, variante: str | None = None, corpo: dict | None = None
) -> dict:
    """Monta o RESULTADO (envelope completo) para a TAREFA; `corpo` substitui o modelo (edição manual)."""
    nome_var = escolher_variante(agente, tarefa, variante)
    corpo = (
        corpo
        if corpo is not None
        else _preencher(carregar(agente, tarefa["acao"], nome_var), variaveis(tarefa))
    )
    envelope = {
        "protocolo": "sinergia/1",
        "id_mensagem": str(uuid.uuid4()),
        "tipo": "RESULTADO",
        "acao": tarefa["acao"],
        "origem": agente,
        "destino": "A0",
        "correlacao": tarefa.get("correlacao") or {},
        "em_resposta_a": tarefa["id_mensagem"],
        **{k: x for k, x in corpo.items() if k not in ("protocolo", "tipo")},
    }
    return json.loads(Resultado.model_validate(envelope).model_dump_json())


def corpo_editavel(agente: str, tarefa: dict, variante: str | None = None) -> dict:
    """Só a parte que a pessoa edita no console (sem os campos fixos do envelope)."""
    nome_var = escolher_variante(agente, tarefa, variante)
    return _preencher(carregar(agente, tarefa["acao"], nome_var), variaveis(tarefa))


def validar_tarefa(dados: dict) -> Tarefa:
    return Tarefa.model_validate(dados)


def acoes(agente: str) -> list[str]:
    return [a for a, (ag, _, _) in ACOES.items() if ag == agente]
