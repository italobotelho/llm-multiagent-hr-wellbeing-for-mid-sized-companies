"""Homologação formal das bases RAG do A2 sem desligar ``RAG_EXIGIR_APROVACAO=1``.

Em produção, a aprovação para ``APROVADA`` exige revisão prévia do conteúdo por um
revisor humano identificado (RH/TST/jurídico, informando ``--responsavel`` nominal).
Uso típico em índice local (``StoreMemoria``, ``indice.json``)::

    uv run python scripts/homologar_bases_a2.py --indice agentes_sim/agente_sim/modelos/A2-sinergia/indice_local/indice.json
    uv run python scripts/homologar_bases_a2.py --indice /app/indice_local/indice.json --responsavel "Maria Silva (RH)" --confirmar

Em ``pgvector`` (quando ``rag.documento`` estiver em uso), informe ``--database-url`` ou ``DATABASE_URL``.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import UTC, datetime
from pathlib import Path

PADRAO_INDICE = Path("agentes_sim/agente_sim/modelos/A2-sinergia/indice_local/indice.json")
BASES_CONHECIDAS = ("epi", "pausas_ergonomia", "direitos_beneficios", "saude_ocupacional")


def homologar_indice_local(
    caminho_indice: Path,
    *,
    responsavel: str,
    bases: list[str] | None = None,
    confirmar: bool = False,
) -> dict[str, dict[str, object]]:
    """Atualiza o campo ``aprovacao`` das bases selecionadas em ``indice.json``."""
    if not caminho_indice.exists():
        raise FileNotFoundError(f"Índice local não encontrado: {caminho_indice}")
    dados = json.loads(caminho_indice.read_text(encoding="utf-8"))
    alvos = set(bases or dados.get("bases", {}).keys())
    momento = datetime.now(UTC).isoformat(timespec="seconds")
    resumo: dict[str, dict[str, object]] = {}

    for slug, trechos in dados.get("bases", {}).items():
        if slug not in alvos:
            continue
        anterior = str(trechos[0].get("aprovacao") or "PENDENTE") if trechos else "VAZIA"
        ja_aprovada = anterior.strip().upper().startswith("APROVAD")
        alterados = 0
        if confirmar and trechos and not ja_aprovada:
            for trecho in trechos:
                trecho["aprovacao"] = "APROVADA"
                alterados += 1
        resumo[slug] = {
            "trechos": len(trechos),
            "aprovacao_anterior": anterior,
            "aprovacao_final": "APROVADA" if (confirmar or ja_aprovada) else anterior,
            "alterados": alterados,
            "responsavel": responsavel,
            "momento": momento,
        }

    if confirmar and any(v["alterados"] for v in resumo.values()):
        dados["homologacao"] = {
            "responsavel": responsavel,
            "confirmado_em": momento,
            "bases": sorted(k for k, v in resumo.items() if v["aprovacao_final"] == "APROVADA"),
        }
        caminho_indice.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    return resumo


def homologar_pgvector(
    database_url: str,
    *,
    responsavel: str,
    bases: list[str] | None = None,
    confirmar: bool = False,
) -> dict[str, dict[str, object]]:
    """Marca ``rag.documento.aprovacao = 'APROVADA'`` para os documentos ativos das bases."""
    from sqlalchemy import create_engine, text

    alvos = list(bases or BASES_CONHECIDAS)
    engine = create_engine(database_url, pool_pre_ping=True)
    resumo: dict[str, dict[str, object]] = {}
    with engine.begin() as con:
        linhas = con.execute(
            text(
                "SELECT b.slug, d.id, d.titulo, d.versao, d.aprovacao "
                "FROM rag.documento d JOIN rag.base b ON b.id = d.id_base "
                "WHERE d.ativo AND b.slug = ANY(:alvos)"
            ),
            {"alvos": alvos},
        ).mappings()
        for linha in linhas:
            anterior = str(linha["aprovacao"] or "PENDENTE")
            ja_aprovada = anterior.strip().upper().startswith("APROVAD")
            alterados = 0
            if confirmar and not ja_aprovada:
                con.execute(
                    text("UPDATE rag.documento SET aprovacao = 'APROVADA' WHERE id = :id"),
                    {"id": linha["id"]},
                )
                alterados = 1
            resumo[str(linha["slug"])] = {
                "titulo": linha["titulo"],
                "versao": linha["versao"],
                "aprovacao_anterior": anterior,
                "aprovacao_final": "APROVADA" if (confirmar or ja_aprovada) else anterior,
                "alterados": alterados,
                "responsavel": responsavel,
            }
    return resumo


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Homologa formalmente bases RAG do A2 (RAG_EXIGIR_APROVACAO=1).")
    ap.add_argument("--indice", type=Path, default=PADRAO_INDICE, help="Caminho para indice.json do A2.")
    ap.add_argument("--database-url", help="URL SQLAlchemy para modo pgvector (em vez de --indice).")
    ap.add_argument("--responsavel", default="RH-Curadoria", help="Identificação do aprovador.")
    ap.add_argument("--bases", nargs="*", help="Slugs específicos das bases a homologar.")
    ap.add_argument(
        "--confirmar",
        action="store_true",
        help="Aplica a aprovação (sem esta flag executa apenas inspeção/dry-run).",
    )
    args = ap.parse_args(argv)

    db_url = args.database_url or (os.getenv("DATABASE_URL") if not args.indice.exists() else None)
    if args.database_url or (db_url and not args.indice.exists()):
        resumo = homologar_pgvector(
            db_url,
            responsavel=args.responsavel,
            bases=args.bases,
            confirmar=args.confirmar,
        )
    else:
        resumo = homologar_indice_local(
            args.indice,
            responsavel=args.responsavel,
            bases=args.bases,
            confirmar=args.confirmar,
        )
    print(json.dumps({"confirmar": args.confirmar, "bases": resumo}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
