"""Cliente único do LLM (Groq via langchain-groq), com modo falso (seção 10.11, decisão D11).

Usado só quando as regras não decidem:
- classificar_assunto: mensagem do funcionário entre os assuntos ativos (modelo rápido);
- classificar_intencao_rh: pergunta do chat do RH (modelo rápido);
- decidir_excecao: justificativa nas exceções, como divergência de ponto (modelo principal).
Modo falso: sem chave na integração ou com SINERGIA_LLM_FALSO=1 → as funções devolvem None e o
sistema segue pelas regras (menu, regra de reserva). Erros de cota/401/tempo viram LLMIndisponivel.
Cada chamada fica registrada (modelo, tokens, latência, se foi falsa) em memória para o painel.
Tabelas: configuracao.integracao (lê; grava testado_em/resultado_teste).
"""

from __future__ import annotations

import logging
import os
import threading
import time
from collections import deque
from typing import Literal

import httpx
import sinergia_observabilidade as obs
from pydantic import BaseModel, Field
from sinergia_comum.cifra import decifrar
from sinergia_comum.protecao import remover_dados_sensiveis

from . import bd

log = logging.getLogger("a0.llm")
CHAMADAS: deque = deque(maxlen=50)
transporte: httpx.BaseTransport | None = None

_COOLDOWN_429_S = 45.0
_COOLDOWN_LOCK = threading.Lock()
_COOLDOWN_429: dict[str, float] = {}
MODELOS_BACKUP_RAPIDO: tuple[str, ...] = ("openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b")
MODELOS_BACKUP_PRINCIPAL: tuple[str, ...] = ("openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b")

# Tarifas estimadas por 1M tokens (USD) para monitoramento de custo em produção.
TARIFAS_USD_POR_MILHAO: dict[str, tuple[float, float]] = {
    "openai/gpt-oss-20b": (0.10, 0.50),
    "openai/gpt-oss-120b": (0.15, 0.75),
    "qwen/qwen3.8-27b": (0.20, 0.60),
    "llama-3.3-70b-versatile": (0.59, 0.79),
}
_TARIFA_PADRAO_USD = (0.15, 0.75)


def cotacao_usd_brl() -> float:
    try:
        return max(0.0, float(os.environ.get("SINERGIA_USD_BRL", "5.80")))
    except ValueError:
        return 5.80


def calcular_custo(
    modelo: str | None, tokens_entrada: int | None, tokens_saida: int | None
) -> tuple[float, float]:
    if not modelo or (not tokens_entrada and not tokens_saida):
        return 0.0, 0.0
    p_in, p_out = TARIFAS_USD_POR_MILHAO.get(modelo, _TARIFA_PADRAO_USD)
    usd = ((tokens_entrada or 0) / 1_000_000) * p_in + ((tokens_saida or 0) / 1_000_000) * p_out
    brl = usd * cotacao_usd_brl()
    return round(usd, 6), round(brl, 6)


class LLMIndisponivel(Exception):
    """O LLM não respondeu (sem cota, chave inválida, fora do ar ou demorou demais)."""


class ClassificacaoAssunto(BaseModel):
    id_assunto: int | None = Field(description="id do assunto escolhido, ou null se nenhum serve")
    id_assunto_secundario: int | None = Field(
        default=None,
        description=(
            "id de um segundo assunto apenas se a mensagem pedir duas demandas de agentes distintos "
            "(ex: enviar atestado e tirar dúvida de férias/EPI); null caso contrário"
        ),
    )
    confianca: float = Field(ge=0, le=1, description="confiança de 0 a 1")
    motivo: str = Field(description="uma frase curta explicando a escolha")


class RespostaCumprimento(BaseModel):
    texto: str = Field(description="Resposta breve em português brasileiro (até 240 caracteres)")


def responder_cumprimento(texto: str) -> tuple[RespostaCumprimento, str] | None:
    sistema = (
        "Você é o assistente SinergIA. Responda ao cumprimento em JSON em português brasileiro, "
        "em até duas frases curtas (máximo 240 caracteres), e pergunte como pode ajudar. "
        "Não invente informações sobre a empresa nem afirme que executou ações."
    )
    r = _chamar("responder_cumprimento", RespostaCumprimento, sistema, texto)
    if r is None:
        return None
    obj, modelo = r
    obj.texto = obj.texto.strip()[:240]
    if not obj.texto:
        raise LLMIndisponivel("o LLM devolveu um cumprimento vazio")
    return obj, modelo


class ClassificacaoRH(BaseModel):
    intencao: Literal["CONSULTA_DADOS", "CONSULTA_ALERTAS", "CONSULTA_NORMA", "ACAO", "AJUDA"]
    confianca: float = Field(ge=0, le=1)
    motivo: str


class DecisaoExcecao(BaseModel):
    decisao: Literal["ESCALAR"] = "ESCALAR"
    prioridade: Literal["NORMAL", "ALTA"] = "ALTA"
    justificativa: str = Field(description="justificativa curta em português para o RH, sem dados de saúde")
    modelo: str | None = None


def config() -> dict:
    i = bd.linha("SELECT * FROM configuracao.integracao WHERE nome = 'groq'") or {}
    p = i.get("parametros") or {}
    try:
        chave = decifrar(i.get("chave_cifrada")) if i.get("chave_cifrada") else ""
    except RuntimeError:
        chave = ""
    return {
        "url_base": i.get("url_base") or "https://api.groq.com/openai/v1",
        "chave": chave,
        "ativo": i.get("ativo", True),
        "modelo_rapido": p.get("modelo_rapido") or "openai/gpt-oss-20b",
        "modelo_principal": p.get("modelo_principal") or "openai/gpt-oss-120b",
        "tempo_limite_s": p.get("tempo_limite_s") or 20,
    }


def estado() -> dict:
    c = config()
    if os.environ.get("SINERGIA_LLM_FALSO") == "1":
        return {"falso": True, "motivo": "SINERGIA_LLM_FALSO=1"}
    if not c["chave"]:
        return {"falso": True, "motivo": "sem chave da Groq (configure em Integrações)"}
    if not c["ativo"]:
        return {"falso": True, "motivo": "integração desativada"}
    return {
        "falso": False,
        "motivo": None,
        "modelo_rapido": c["modelo_rapido"],
        "modelo_principal": c["modelo_principal"],
    }


def _registrar(
    funcao: str,
    modelo: str | None,
    falso: bool,
    inicio: float,
    tokens: int | None = None,
    erro: str | None = None,
    *,
    tokens_entrada: int | None = None,
    tokens_saida: int | None = None,
    fallback_de: str | None = None,
    motivo_fallback: str | None = None,
):
    if tokens is not None and tokens_entrada is None and tokens_saida is None:
        tokens_entrada = int(round(tokens * 0.7))
        tokens_saida = max(0, tokens - tokens_entrada)
    custo_usd, custo_brl = calcular_custo(modelo, tokens_entrada, tokens_saida) if not falso else (0.0, 0.0)
    latencia_ms = int((time.monotonic() - inicio) * 1000)
    item = {
        "quando": time.strftime("%Y-%m-%d %H:%M:%S"),
        "funcao": funcao,
        "modelo": modelo,
        "falso": falso,
        "latencia_ms": latencia_ms,
        "tokens": tokens,
        "tokens_entrada": tokens_entrada,
        "tokens_saida": tokens_saida,
        "custo_usd": custo_usd,
        "custo_brl": custo_brl,
        "erro": erro,
        "fallback_de": fallback_de,
        "motivo_fallback": motivo_fallback,
    }
    CHAMADAS.appendleft(item)
    log.info(
        "LLM %s modelo=%s fallback_de=%s falso=%s tokens=%s latencia=%sms custo_usd=%.6f erro=%s",
        funcao,
        modelo,
        fallback_de,
        falso,
        tokens,
        latencia_ms,
        custo_usd,
        erro,
    )
    try:
        bd.executar(
            """INSERT INTO orquestracao.chamada_llm
               (funcao, modelo, falso, latencia_ms, tokens_entrada, tokens_saida, tokens_total, custo_usd, custo_brl, erro)
               VALUES (:fn, :m, :fa, :lat, :te, :ts, :tt, :usd, :brl, :err)""",
            fn=funcao,
            m=modelo,
            fa=falso,
            lat=latencia_ms,
            te=tokens_entrada,
            ts=tokens_saida,
            tt=tokens,
            usd=custo_usd,
            brl=custo_brl,
            err=erro,
        )
    except Exception:  # noqa: BLE001 — telemetria nunca derruba o atendimento
        pass


def ultimas_chamadas(limite: int = 15) -> list[dict]:
    """Lê as últimas chamadas persistidas no PostgreSQL, com fallback para a memória."""
    try:
        linhas = bd.linhas(
            """SELECT to_char(quando AT TIME ZONE 'America/Sao_Paulo', 'YYYY-MM-DD HH24:MI:SS') AS quando,
                      funcao, modelo, falso, latencia_ms, tokens_total AS tokens,
                      tokens_entrada, tokens_saida, custo_usd, custo_brl, erro
               FROM orquestracao.chamada_llm
               ORDER BY id_chamada DESC LIMIT :lim""",
            lim=limite,
        )
        if linhas:
            return linhas
    except Exception:  # noqa: BLE001
        pass
    return list(CHAMADAS)[:limite]


def resumo_metricas() -> dict:
    """Totaliza chamadas, tokens, latência média e custo estimado (US$ / R$)."""
    try:
        r = bd.linha(
            """SELECT count(*) AS total_chamadas,
                      count(*) FILTER (WHERE NOT falso) AS chamadas_reais,
                      coalesce(sum(tokens_total), 0) AS tokens_total,
                      coalesce(round(avg(latencia_ms)), 0) AS latencia_media_ms,
                      coalesce(sum(custo_usd), 0) AS custo_usd_total,
                      coalesce(sum(custo_brl), 0) AS custo_brl_total
               FROM orquestracao.chamada_llm"""
        )
        if r and (r.get("total_chamadas") or 0) > 0:
            return {
                "total_chamadas": int(r["total_chamadas"]),
                "chamadas_reais": int(r["chamadas_reais"]),
                "tokens_total": int(r["tokens_total"]),
                "latencia_media_ms": int(r["latencia_media_ms"]),
                "custo_usd_total": float(r["custo_usd_total"]),
                "custo_brl_total": float(r["custo_brl_total"]),
                "fonte": "banco",
            }
    except Exception:  # noqa: BLE001
        pass
    lista = list(CHAMADAS)
    return {
        "total_chamadas": len(lista),
        "chamadas_reais": sum(1 for c in lista if not c.get("falso")),
        "tokens_total": sum(c.get("tokens") or 0 for c in lista),
        "latencia_media_ms": int(sum(c.get("latencia_ms") or 0 for c in lista) / len(lista)) if lista else 0,
        "custo_usd_total": round(sum(float(c.get("custo_usd") or 0) for c in lista), 6),
        "custo_brl_total": round(sum(float(c.get("custo_brl") or 0) for c in lista), 6),
        "fonte": "memoria",
    }


def limpar_cooldowns() -> None:
    """Limpa a janela de cooldown 429 dos modelos LLM (útil em testes e reconfiguração)."""
    with _COOLDOWN_LOCK:
        _COOLDOWN_429.clear()


def _em_cooldown(modelo: str) -> bool:
    agora = time.monotonic()
    with _COOLDOWN_LOCK:
        expira = _COOLDOWN_429.get(modelo)
        if expira is None:
            return False
        if agora >= expira:
            _COOLDOWN_429.pop(modelo, None)
            return False
        return True


def _marcar_cooldown_429(modelo: str, segundos: float = _COOLDOWN_429_S) -> None:
    with _COOLDOWN_LOCK:
        _COOLDOWN_429[modelo] = time.monotonic() + max(1.0, segundos)


def _eh_erro_429(exc: Exception) -> bool:
    msg = f"{exc.__class__.__name__} {exc}".lower()
    return any(tok in msg for tok in ("429", "rate limit", "rate_limit", "tokens per minute", "tpm", "quota"))


def _cascata_modelos(c: dict, principal: bool) -> list[str]:
    primario = c["modelo_principal"] if principal else c["modelo_rapido"]
    extra_env = [m.strip() for m in os.environ.get("SINERGIA_LLM_BACKUPS", "").split(",") if m.strip()]
    base = MODELOS_BACKUP_PRINCIPAL if principal else MODELOS_BACKUP_RAPIDO
    brutos = [primario, *extra_env, *base]
    vistos: list[str] = []
    for m in brutos:
        if m and m not in vistos:
            vistos.append(m)
    return vistos


def _chamar(funcao: str, esquema: type[BaseModel], sistema: str, usuario: str, principal: bool = False):
    """Chamada com fallback em cascata e saída estruturada. Devolve (objeto, modelo) ou None no modo falso."""
    inicio = time.monotonic()
    st = estado()
    if st["falso"]:
        _registrar(funcao, None, True, inicio)
        return None
    c = config()
    from langchain_groq import ChatGroq

    cascata = _cascata_modelos(c, principal)
    elegiveis = [m for m in cascata if not _em_cooldown(m)]
    if not elegiveis:
        _registrar(funcao, cascata[0], False, inicio, erro="cooldown_429: todos os modelos em pausa")
        raise LLMIndisponivel("todos os modelos da cascata estão em cooldown 429")

    usuario_limpo = remover_dados_sensiveis(usuario)
    orcamentos = (12.0, 10.0, 8.0)
    teto_cfg = float(c.get("tempo_limite_s") or 20)
    ultimo_erro: Exception | None = None
    modelo_primario = elegiveis[0]
    motivos_fallback: list[str] = []

    for idx, modelo in enumerate(elegiveis):
        t_modelo = time.monotonic()
        timeout_etapa = min(teto_cfg, orcamentos[min(idx, len(orcamentos) - 1)])
        try:
            with obs.operacao(
                f"LLM · {funcao}",
                tipo="generation",
                metrica=None,
                entrada={"funcao": funcao, "modelo": modelo, "tentativa": idx + 1},
            ) as op:
                llm = ChatGroq(
                    model_name=modelo,
                    groq_api_key=c["chave"],
                    groq_api_base=c["url_base"].removesuffix("/openai/v1") or None,
                    temperature=0,
                    max_retries=0,
                    request_timeout=timeout_etapa,
                )
                estruturado = llm.with_structured_output(esquema, method="json_schema", include_raw=True)
                saida = estruturado.invoke([("system", sistema), ("human", usuario_limpo)])
                bruto = saida.get("raw")
                uso = getattr(bruto, "usage_metadata", None) or {}
                tokens_entrada = uso.get("input_tokens")
                tokens_saida = uso.get("output_tokens")
                tokens = uso.get("total_tokens")
                if tokens is None and tokens_entrada is not None and tokens_saida is not None:
                    tokens = int(tokens_entrada) + int(tokens_saida)
                obj = saida.get("parsed")
                if obj is None:
                    err_msg = f"saída inválida: {saida.get('parsing_error')}"
                    op.registrar(erro=err_msg)
                    _registrar(
                        funcao,
                        modelo,
                        False,
                        t_modelo,
                        tokens,
                        erro=err_msg,
                        tokens_entrada=tokens_entrada,
                        tokens_saida=tokens_saida,
                    )
                    motivos_fallback.append(f"{modelo}:saida_invalida")
                    ultimo_erro = LLMIndisponivel("o LLM devolveu uma resposta fora do formato")
                    continue
                fallback_de = modelo_primario if idx > 0 else None
                motivo_fb = "; ".join(motivos_fallback) if motivos_fallback else None
                op.registrar(
                    saida={"modelo": modelo, "fallback_de": fallback_de, "motivo_fallback": motivo_fb},
                    resultado="ok",
                    uso={"tokens_total": tokens} if tokens is not None else None,
                )
                _registrar(
                    funcao,
                    modelo,
                    False,
                    t_modelo,
                    tokens,
                    tokens_entrada=tokens_entrada,
                    tokens_saida=tokens_saida,
                    fallback_de=fallback_de,
                    motivo_fallback=motivo_fb,
                )
                if fallback_de:
                    log.warning("Fallback LLM em %s: %s -> %s (%s)", funcao, fallback_de, modelo, motivo_fb)
                return obj, modelo
        except Exception as exc:  # noqa: BLE001 — salta imediatamente para próximo modelo da cascata
            ultimo_erro = exc
            if _eh_erro_429(exc):
                _marcar_cooldown_429(modelo)
            err_curto = f"{exc.__class__.__name__}: {str(exc)[:160]}"
            motivos_fallback.append(f"{modelo}:{exc.__class__.__name__}")
            _registrar(funcao, modelo, False, t_modelo, erro=err_curto)
            continue

    raise LLMIndisponivel(str(ultimo_erro) if ultimo_erro else "falha na cascata LLM") from ultimo_erro


def classificar_assunto(texto: str, assuntos: list[dict]) -> tuple[ClassificacaoAssunto, str] | None:
    lista = "\n".join(
        f"- id {a['id_assunto']}: {a['nome']} — {a['descricao']} Exemplos: {'; '.join(a['exemplos'] or [])}"
        for a in assuntos
    )
    sistema = (
        "Você classifica mensagens de funcionários de uma metalúrgica para o assistente SinergIA. "
        "Escolha o assunto principal (id_assunto), entre a lista. Se nenhum servir, use id_assunto null. "
        "Só preencha id_assunto_secundario se a mensagem pedir claramente duas ações/dúvidas de agentes distintos "
        "(ex.: enviar atestado E perguntar regra de férias/EPI, ou assunto de RH E dúvida normativa). "
        "Se for apenas uma dúvida normativa sobre atestado (ex.: 'quem está de atestado perde férias?'), "
        "escolha só o assunto de regras/férias e deixe id_assunto_secundario null. "
        "Responda só no formato pedido.\n\nAssuntos:\n" + lista
    )
    r = _chamar("classificar_assunto", ClassificacaoAssunto, sistema, texto)
    return r


def classificar_intencao_rh(texto: str) -> tuple[ClassificacaoRH, str] | None:
    sistema = (
        "Você classifica perguntas da equipe de RH no chat de dados do SinergIA: CONSULTA_DADOS (números, indicadores, "
        "contagens), CONSULTA_ALERTAS (alertas abertos), CONSULTA_NORMA (política, lei, procedimento), ACAO (executar algo, "
        "como dar baixa num atestado ou fechar uma conversa) ou AJUDA (o que o chat sabe fazer)."
    )
    return _chamar("classificar_intencao_rh", ClassificacaoRH, sistema, texto)


def decidir_excecao(tipo: str, contexto: dict) -> DecisaoExcecao | None:
    sistema = (
        "Você ajuda o orquestrador SinergIA a decidir exceções em casos de atestado. A decisão é sempre escalar ao RH; "
        "escreva uma justificativa curta e objetiva para o RH, sem diagnóstico, sem CID e sem dados pessoais."
    )
    r = _chamar(
        "decidir_excecao", DecisaoExcecao, sistema, f"Exceção: {tipo}. Dados: {contexto}", principal=True
    )
    if r is None:
        return None
    obj, modelo = r
    obj.justificativa = remover_dados_sensiveis(obj.justificativa)
    obj.modelo = modelo
    return obj


def testar_conexao() -> dict:
    """Lista os modelos em {url_base}/models e confere os configurados. Grava o resultado na integração."""
    c = config()
    if not c["chave"]:
        res = {"ok": False, "mensagem": "Sem chave: o sistema está em modo falso (regras e menu)."}
    else:
        try:
            with httpx.Client(timeout=10, transport=transporte) as cli:
                r = cli.get(f"{c['url_base']}/models", headers={"Authorization": f"Bearer {c['chave']}"})
            if r.status_code != 200:
                res = {"ok": False, "mensagem": f"A Groq respondeu HTTP {r.status_code}: {r.text[:200]}"}
            else:
                ativos = {m["id"] for m in r.json().get("data", [])}
                faltando = [m for m in (c["modelo_rapido"], c["modelo_principal"]) if m not in ativos]
                res = {
                    "ok": not faltando,
                    "modelos": sorted(ativos),
                    "mensagem": "Conexão ok; modelos configurados disponíveis."
                    if not faltando
                    else f"Conexão ok, mas estes modelos não existem mais: {', '.join(faltando)}",
                }
        except httpx.HTTPError as exc:
            res = {"ok": False, "mensagem": f"Sem contato com a Groq: {exc.__class__.__name__}"}
    bd.executar(
        "UPDATE configuracao.integracao SET testado_em = now(), resultado_teste = :r WHERE nome = 'groq'",
        r=res["mensagem"],
    )
    return res
