"""Adaptadores que instrumentam por fora o A1-Sinergia e o A2-Sinergia (sem editar o código deles).

Cada adaptador troca algumas funções por versões "embrulhadas" que abrem um span e medem a duração; a função
original é chamada com os mesmos argumentos e o retorno volta intacto. O span leva só um resumo técnico
(contagens, modo, status), nunca o texto do atestado, da pergunta ou dos trechos recuperados.

- A1: OCR do documento, extração estruturada, análise da conversa e execução da TAREFA.
- A2: execução da TAREFA, busca híbrida do RAG (recuperação) e embedding da consulta.

Quem chama: servir.py (opção --adaptador). Não lê nem grava tabelas.
"""

from __future__ import annotations

import functools
import logging
from collections.abc import Callable
from typing import Any

from . import operacao

log = logging.getLogger("sinergia.obs.adaptadores")


def envolver(
    fn: Callable,
    nome: str,
    *,
    tipo: str = "span",
    metrica: str | None = None,
    entrada: Callable[..., dict] | None = None,
    saida: Callable[[Any], dict] | None = None,
) -> Callable:
    """Versão instrumentada de `fn`. Os resumos de entrada/saída nunca podem derrubar a chamada original."""
    if getattr(fn, "_sinergia_obs", False):
        return fn

    @functools.wraps(fn)
    def envolvida(*args, **kwargs):
        resumo_entrada = None
        if entrada is not None:
            try:
                resumo_entrada = entrada(*args, **kwargs)
            except Exception:  # noqa: BLE001
                resumo_entrada = None
        with operacao(nome, tipo=tipo, entrada=resumo_entrada, metrica=metrica) as op:
            retorno = fn(*args, **kwargs)
            if saida is not None:
                try:
                    resumo = saida(retorno) or {}
                    metadados = resumo.pop("_metadados", {})
                    op.registrar(
                        resumo,
                        resultado=resumo.pop("_resultado", None),
                        erro=resumo.pop("_erro", None),
                        **metadados,
                    )
                except Exception:  # noqa: BLE001
                    pass
            return retorno

    envolvida._sinergia_obs = True  # type: ignore[attr-defined]
    return envolvida


def _acao(tarefa: Any) -> str | None:
    if isinstance(tarefa, dict):
        return tarefa.get("acao")
    return getattr(tarefa, "acao", None)


def _resultado_envelope(d: Any) -> dict:
    d = d if isinstance(d, dict) else (d.model_dump(mode="json") if hasattr(d, "model_dump") else {})
    erro = d.get("erro") or {}
    return {
        "status": d.get("status"),
        "estado_proposto": d.get("estado_proposto"),
        "codigo": erro.get("codigo"),
        "_resultado": "erro" if d.get("status") == "ERRO" else "ok",
        "_erro": f"{erro.get('codigo')}" if d.get("status") == "ERRO" else None,
    }


def _decisao(par: Any) -> dict:
    decisao = par[1] if isinstance(par, tuple) and len(par) > 1 else None
    return {
        "usou_llm": getattr(decisao, "usou_llm", None),
        "confianca": getattr(decisao, "confianca", None),
        "modelo": getattr(decisao, "modelo", None),
    }


def adaptar_a1() -> None:
    from sinergia.agentes.a1_recepcao import servico as s

    s.processar_arquivo_atestado = envolver(
        s.processar_arquivo_atestado,
        "A1 · OCR do documento",
        tipo="tool",
        metrica="a1.ocr",
        saida=lambda r: {
            "mime": getattr(r, "mime", None),
            "legibilidade": str(getattr(r, "legibilidade", "")),
            "confianca_media": getattr(r, "confianca_media", None),
            "caracteres": len(getattr(r, "texto_extraido", "") or ""),
        },
    )
    s.extrair_atestado_via_llm = envolver(
        s.extrair_atestado_via_llm,
        "A1 · extração estruturada",
        tipo="chain",
        metrica="a1.extracao",
        saida=_decisao,
    )
    s.analisar_conversa_atestado = envolver(
        s.analisar_conversa_atestado,
        "A1 · análise da conversa",
        tipo="chain",
        metrica="a1.analise_conversa",
        saida=_decisao,
    )
    s.ServicoA1.executar = envolver(
        s.ServicoA1.executar,
        "A1 · executar TAREFA",
        tipo="agent",
        metrica="a1.executar",
        entrada=lambda _self, tarefa, *a, **k: {"acao": _acao(tarefa)},
        saida=_resultado_envelope,
    )


def _modo_a2(modo: Any) -> Any:
    # Não exporta qual guardrail disparou (crise, emergência...): isso já seria um dado sensível da pessoa.
    return "guardrail" if isinstance(modo, str) and modo.startswith("guardrail") else modo


def adaptar_a2() -> None:
    from agente_a2.agente import AgenteA2
    from agente_a2.llm import prompts
    from agente_a2.rag import embeddings, recuperador

    def _saida_execucao(exe: Any) -> dict:
        r = _resultado_envelope(exe.resultado)
        r.update(
            modo=_modo_a2((exe.telemetria or {}).get("modo")), latencia_ms=getattr(exe, "latencia_ms", None)
        )
        return r

    AgenteA2.executar_detalhado = envolver(
        AgenteA2.executar_detalhado,
        "A2 · executar TAREFA",
        tipo="agent",
        metrica="a2.executar",
        entrada=lambda _self, tarefa, *a, **k: {
            "acao": _acao(tarefa) if not isinstance(tarefa, str) else None
        },
        saida=_saida_execucao,
    )

    def _resumo_busca(busca: Any) -> dict:
        trechos = busca.trechos
        documentos = {p.trecho.documento_sha256 for p in trechos if p.trecho.documento_sha256}
        return {
            "estrategia": "hibrida",
            "trechos": len(trechos),
            "documentos": len(documentos),
            "sem_resultados": not trechos,
            "_metadados": {"sem_resultados": "false" if trechos else "true"},
            "melhor_pontuacao": round(float(busca.melhor), 4) if trechos else None,
            "pontuacoes": [round(float(p.pontuacao), 4) for p in trechos],
        }

    recuperador.Recuperador.buscar_multi = envolver(
        recuperador.Recuperador.buscar_multi,
        "A2 · RAG busca híbrida",
        tipo="retriever",
        metrica="a2.rag_busca",
        entrada=lambda _self, consultas, hoje, intencao=None, tema=None, *a, **k: {
            "consultas": len(consultas or []),
            "intencao": intencao,
        },
        saida=_resumo_busca,
    )
    prompts.montar_trechos = envolver(
        prompts.montar_trechos,
        "A2 · montar contexto RAG",
        tipo="tool",
        entrada=lambda busca: {"trechos": len(busca.trechos)},
    )
    if hasattr(embeddings, "SentenceTransformerEmbedder"):
        cls = embeddings.SentenceTransformerEmbedder
        cls.embed_consulta = envolver(
            cls.embed_consulta,
            "A2 · embedding da consulta",
            tipo="embedding",
            metrica="a2.embedding",
            entrada=lambda self, texto, *a, **k: {"modelo": getattr(self, "nome", None)},
            saida=lambda v: {"dimensao": len(v or [])},
        )


ADAPTADORES = {"a1": adaptar_a1, "a2": adaptar_a2}


def aplicar(nome: str) -> bool:
    fn = ADAPTADORES.get(nome)
    if fn is None:
        log.warning("adaptador desconhecido: %s", nome)
        return False
    try:
        fn()
        log.info("adaptador de observabilidade %s aplicado", nome)
        return True
    except Exception as exc:  # noqa: BLE001 — o agente sobe mesmo sem o adaptador
        log.warning("adaptador %s não aplicado (%s: %s)", nome, exc.__class__.__name__, exc)
        return False
