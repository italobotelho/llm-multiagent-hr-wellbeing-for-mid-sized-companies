"""Exporta o JSON Schema do envelope para docs/contratos/ (`make contratos`)."""

import json
from pathlib import Path

from .catalogo import ACOES, EVENTOS
from .envelope import Resultado, Tarefa

DESTINO = Path(__file__).resolve().parents[2] / "docs" / "contratos"


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    for nome, modelo in (("tarefa", Tarefa), ("resultado", Resultado)):
        (DESTINO / f"{nome}.schema.json").write_text(
            json.dumps(modelo.model_json_schema(), ensure_ascii=False, indent=2) + "\n"
        )
    catalogo = {
        "acoes": {a: {"agente": ag, "descricao": d, "exemplo": ex} for a, (ag, d, ex) in ACOES.items()},
        "eventos": EVENTOS,
    }
    (DESTINO / "catalogo.json").write_text(json.dumps(catalogo, ensure_ascii=False, indent=2) + "\n")
    print(f"schemas gravados em {DESTINO}")


if __name__ == "__main__":
    main()
