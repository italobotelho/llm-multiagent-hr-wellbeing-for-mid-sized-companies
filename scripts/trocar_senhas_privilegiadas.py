"""Rotaciona senhas das contas privilegiadas antes de publicar o A0 na LAN.

Uso seguro (não imprime senhas nos logs):
  uv run python scripts/trocar_senhas_privilegiadas.py --dry-run
  $env:SENHA_PRIVILEGIADA = "..." ; uv run python scripts/trocar_senhas_privilegiadas.py --env-var SENHA_PRIVILEGIADA
  uv run python scripts/trocar_senhas_privilegiadas.py  # lê interativamente via getpass
"""

from __future__ import annotations

import argparse
import getpass
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ / "servicos") not in sys.path:
    sys.path.insert(0, str(RAIZ / "servicos"))
if str(RAIZ / "pacotes") not in sys.path:
    sys.path.insert(0, str(RAIZ / "pacotes"))

from a0.autenticacao import senhas  # noqa: E402
from sinergia_comum.bd import criar_engine  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402

SQL_SELECIONAR_PRIVILEGIADOS = text(
    """
    SELECT id_usuario, login, perfil
    FROM cadastro.usuario
    WHERE perfil IN ('ADMIN', 'RH', 'TST', 'AUDITOR', 'GESTOR')
       OR login IN ('admin', 'rh', 'tst', 'auditor')
       OR login LIKE 'gestor%'
    ORDER BY id_usuario
    """
)


def obter_nova_senha(env_var: str | None) -> str:
    if env_var:
        valor = os.environ.get(env_var, "")
        if len(valor) < 8:
            raise SystemExit(f"A variável {env_var} precisa ter ao menos 8 caracteres.")
        return valor
    s1 = getpass.getpass("Nova senha para todas as contas privilegiadas (>= 8 chars): ")
    if len(s1) < 8:
        raise SystemExit("Senha muito curta: mínimo de 8 caracteres.")
    s2 = getpass.getpass("Confirme a nova senha: ")
    if s1 != s2:
        raise SystemExit("As senhas não conferem.")
    return s1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rotaciona senhas de contas privilegiadas no SinergIA.")
    parser.add_argument("--dry-run", action="store_true", help="Lista contas afetadas sem gravar no banco.")
    parser.add_argument(
        "--env-var",
        default=None,
        help="Nome de variável de ambiente contendo a nova senha (nunca informe a senha na CLI).",
    )
    parser.add_argument(
        "--database-url",
        default=os.environ.get("DATABASE_URL"),
        help="URL opcional de conexão com privilégio de UPDATE em cadastro.usuario.",
    )
    args = parser.parse_args(argv)

    engine = (
        create_engine(args.database_url, pool_pre_ping=True, future=True)
        if args.database_url
        else criar_engine("a0_orquestrador")
    )
    with engine.connect() as con:
        contas = [dict(r) for r in con.execute(SQL_SELECIONAR_PRIVILEGIADOS).mappings()]

    if not contas:
        print("Nenhuma conta privilegiada encontrada.")
        return 0

    print(f"Contas privilegiadas localizadas ({len(contas)}):")
    for c in contas:
        print(f"  - id={c['id_usuario']} login={c['login']} perfil={c['perfil']}")

    if args.dry_run:
        print("Modo --dry-run concluído: nenhuma senha foi alterada.")
        return 0

    nova = obter_nova_senha(args.env_var)
    hash_novo = senhas.gerar_hash(nova)

    with engine.begin() as con:
        res = con.execute(
            text(
                """
                UPDATE cadastro.usuario
                SET senha_hash = :h, trocar_senha = false
                WHERE id_usuario = ANY(:ids)
                """
            ),
            {"h": hash_novo, "ids": [c["id_usuario"] for c in contas]},
        )
    print(f"Senhas atualizadas com sucesso para {res.rowcount} conta(s) privilegiada(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
