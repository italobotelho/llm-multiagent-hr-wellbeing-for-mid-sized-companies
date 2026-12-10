"""Testa a homologação formal das bases RAG do A2 sem desligar RAG_EXIGIR_APROVACAO=1."""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "scripts"))

from homologar_bases_a2 import homologar_indice_local, main  # noqa: E402


def _criar_indice_pendente(destino: Path) -> Path:
    trecho_base = {
        "id_trecho": "EPI-Q001#1",
        "id_pergunta": "EPI-Q001",
        "parte": 1,
        "base": "epi",
        "documento_titulo": "EPI Demo",
        "documento_versao": "1.0",
        "documento_sha256": "abc123",
        "vigencia_inicio": "2026-01-01",
        "aprovacao": "PENDENTE",
        "secao": "1. Uso",
        "titulo": "Troca de luva",
        "variacoes": ["luva rasgada"],
        "resposta": "Solicite reposição ao TST.",
        "fonte": "NR-6 (OFICIAL)",
        "tipos_fonte": ["OFICIAL"],
        "ordem": 1,
        "texto_indexado": "Troca de luva",
        "variacoes_extras": [],
        "embedding": [0.1, 0.2],
    }
    indice = destino / "indice.json"
    indice.write_text(
        json.dumps({"versao_indice": 1, "bases": {"epi": [trecho_base]}}, ensure_ascii=False),
        encoding="utf-8",
    )
    return indice


def test_homologacao_atualiza_aprovacao_e_preserva_idempotencia(tmp_path: Path):
    indice = _criar_indice_pendente(tmp_path)

    # Sem --confirmar (dry-run), nada muda no arquivo.
    res_dry = homologar_indice_local(indice, responsavel="RH Teste", confirmar=False)
    assert res_dry["epi"]["alterados"] == 0
    assert json.loads(indice.read_text(encoding="utf-8"))["bases"]["epi"][0]["aprovacao"] == "PENDENTE"

    # Via CLI com --confirmar, base passa a APROVADA e registra metadados de homologação.
    rc = main(["--indice", str(indice), "--responsavel", "RH Teste", "--confirmar"])
    assert rc == 0
    lido = json.loads(indice.read_text(encoding="utf-8"))
    assert lido["bases"]["epi"][0]["aprovacao"] == "APROVADA"
    assert lido["homologacao"]["responsavel"] == "RH Teste"
    assert lido["homologacao"]["bases"] == ["epi"]

    # Reexecução é idempotente.
    res_re = homologar_indice_local(indice, responsavel="RH Teste", confirmar=True)
    assert res_re["epi"]["alterados"] == 0
