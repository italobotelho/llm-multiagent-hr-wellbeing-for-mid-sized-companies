"""Sondas de leitura e validação local do SinergIA 2."""

import argparse
import json
import socket
from pathlib import Path
from unittest.mock import patch

import httpx
import psycopg
from psycopg.rows import dict_row
from pydantic import ValidationError
from sinergia_contratos.envelope import Resultado, Tarefa


def conectar():
    return psycopg.connect(
        autocommit=True,
        connect_timeout=5,
        row_factory=dict_row,
        options="-c default_transaction_read_only=on -c statement_timeout=5000",
    )


def banco(_args):
    with conectar() as con:
        return con.execute("""SELECT current_database() AS banco, current_user AS papel,
                          current_setting('transaction_read_only') AS somente_leitura""").fetchone()


def permissoes(args):
    with conectar() as con:
        linha = con.execute(
            """
            SELECT c.oid::regclass::text AS objeto, current_user AS papel,
              has_schema_privilege(c.relnamespace, 'USAGE') AS schema_usage,
              has_table_privilege(c.oid, 'SELECT') AS leitura,
              has_table_privilege(c.oid, 'INSERT') AS inserir,
              has_table_privilege(c.oid, 'UPDATE') AS atualizar,
              has_table_privilege(c.oid, 'DELETE') AS excluir
            FROM pg_class c WHERE c.oid = to_regclass(%s)
        """,
            (args.objeto,),
        ).fetchone()
        if not linha:
            raise ValueError("objeto não encontrado ou schema inacessível")
        return linha


def http(args):
    dados = []
    with httpx.Client(base_url=args.url, timeout=5, follow_redirects=False) as cli:
        for rota in ("/saude", "/cartao") if args.agente else ("/saude",):
            resposta = cli.get(rota)
            resposta.raise_for_status()
            corpo = resposta.json()
            if not isinstance(corpo, dict):
                raise ValueError("a sonda esperava um objeto JSON")
            item = {"rota": rota, "http": resposta.status_code}
            if rota == "/saude":
                if corpo.get("ok") is not True:
                    raise ValueError("a sonda respondeu sem ok=true")
                item["ok"] = True
            if args.agente:
                if corpo.get("agente") != args.agente:
                    raise ValueError("identidade divergente da esperada")
                item["agente"] = args.agente
            if rota == "/cartao":
                if corpo.get("protocolo") != "sinergia/1":
                    raise ValueError("versão inesperada no cartão")
                item["protocolo"] = "sinergia/1"
            dados.append(item)
    return dados


def porta(args):
    with socket.create_connection((args.host, args.porta), timeout=5):
        return {"tcp": "aberta", "porta": args.porta}


def validar(args):
    modelo = Tarefa if args.tipo == "tarefa" else Resultado
    mensagem = modelo.model_validate_json(args.arquivo.read_bytes())
    return {"valido": True, "tipo": mensagem.tipo, "acao": mensagem.acao}


def roteamento(args):
    # Usa classificadores reais e só a consulta de assuntos. Força fallback local.
    from a0 import llm
    from a0.roteamento import assuntos, classificar
    from sinergia_comum.protecao import remover_dados_sensiveis

    with conectar() as con, patch.object(assuntos.bd, "linhas", lambda sql: con.execute(sql).fetchall()):
        with patch.object(llm, "classificar_assunto", return_value=None):
            rota = classificar.classificar(
                remover_dados_sensiveis(args.texto), anexo=args.anexo, id_assunto_botao=args.botao
            )
    return {
        "como": rota.como,
        "intencao": rota.intencao,
        "id_assunto": (rota.assunto or {}).get("id_assunto"),
    }


def argumentos():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True)
    sub.add_parser("banco").set_defaults(func=banco)
    cmd = sub.add_parser("permissoes")
    cmd.add_argument("objeto", help="nome qualificado de uma tabela ou visão")
    cmd.set_defaults(func=permissoes)
    cmd = sub.add_parser("http")
    cmd.add_argument("url")
    cmd.add_argument("--agente", choices=["A1", "A2", "A3"])
    cmd.set_defaults(func=http)
    cmd = sub.add_parser("porta")
    cmd.add_argument("host")
    cmd.add_argument("porta", type=int, choices=range(1, 65536), metavar="1..65535")
    cmd.set_defaults(func=porta)
    cmd = sub.add_parser("validar")
    cmd.add_argument("tipo", choices=["tarefa", "resultado"])
    cmd.add_argument("arquivo", type=Path)
    cmd.set_defaults(func=validar)
    cmd = sub.add_parser("roteamento")
    cmd.add_argument("texto")
    cmd.add_argument("--anexo", action="store_true")
    cmd.add_argument("--botao", type=int)
    cmd.set_defaults(func=roteamento)
    return parser.parse_args()


def main():
    args = argumentos()
    try:
        print(json.dumps(args.func(args), ensure_ascii=False, indent=2))
    except ValidationError as erro:
        raise SystemExit(f"Envelope inválido: {erro.error_count()} erro(s) de validação") from None
    except httpx.HTTPStatusError as erro:
        raise SystemExit(f"Sonda recebeu HTTP {erro.response.status_code}") from None
    except (psycopg.Error, OSError, ValueError, httpx.HTTPError) as erro:
        raise SystemExit(f"Sonda falhou: {getattr(erro, 'sqlstate', None) or type(erro).__name__}") from None


if __name__ == "__main__":
    main()
