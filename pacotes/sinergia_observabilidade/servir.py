"""Lançador instrumentado dos agentes: liga a observabilidade e depois executa o comando original do agente.

Uso (CMD das imagens dos agentes):
    python -m sinergia_observabilidade.servir --servico a1 --app pacote.modulo:app [--adaptador a1] \\
        -- uvicorn pacote.modulo:app --host 0.0.0.0 --port 8101
    python -m sinergia_observabilidade.servir --servico a2 --app agente_a2.api_a0:app --adaptador a2 \\
        --principal agente_a2.api_a0:main

O app é importado uma vez, instrumentado (métricas + span em POST /tarefas) e então o uvicorn/o `main` original
sobe exatamente como antes. Se qualquer parte da instrumentação falhar, o agente sobe sem ela.
Quem chama: Dockerfiles do A1-Sinergia, A2-Sinergia e do agente simulado (A3). Não lê nem grava tabelas.
"""

from __future__ import annotations

import argparse
import importlib
import logging
import os
import sys

log = logging.getLogger("sinergia.obs.servir")


def _importar(alvo: str):
    modulo, _, atributo = alvo.partition(":")
    obj = importlib.import_module(modulo)
    return getattr(obj, atributo) if atributo else obj


def main(argv: list[str] | None = None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    comando: list[str] = []
    if "--" in argv:
        i = argv.index("--")
        argv, comando = argv[:i], argv[i + 1 :]
    p = argparse.ArgumentParser(prog="sinergia_observabilidade.servir")
    p.add_argument("--servico", default=os.environ.get("OBS_SERVICO"))
    p.add_argument("--app", required=True, help="modulo:atributo do app FastAPI")
    p.add_argument("--adaptador", choices=["a1", "a2"], default=None)
    p.add_argument(
        "--principal", default=None, help="modulo:funcao que sobe o servidor (em vez de `-- uvicorn ...`)"
    )
    args = p.parse_args(argv)
    servico = (args.servico or os.environ.get("AGENTE", "agente")).lower()
    # Sem logging.basicConfig: o formato e o nível dos logs do agente continuam os de antes.

    try:
        import sinergia_observabilidade as obs

        obs.configurar(servico, simulado=args.app.split(":")[0] == "agente_sim.servidor")
        if obs.metricas_ativas() or obs.langfuse_ativo():
            obs.instrumentar_app(_importar(args.app), rastrear=("/tarefas",))
            if args.adaptador:
                from . import adaptadores

                adaptadores.aplicar(args.adaptador)
    except Exception as exc:  # noqa: BLE001 — a observabilidade nunca impede o agente de subir
        log.warning(
            "observabilidade não aplicada (%s: %s); subindo o agente sem ela", exc.__class__.__name__, exc
        )

    if args.principal:
        _importar(args.principal)()
        return
    if comando and comando[0] == "uvicorn":
        from uvicorn.main import main as uvicorn_main

        uvicorn_main(comando[1:], prog_name="uvicorn")
        return
    raise SystemExit("informe --principal modulo:funcao ou `-- uvicorn modulo:app ...`")


if __name__ == "__main__":
    main()
