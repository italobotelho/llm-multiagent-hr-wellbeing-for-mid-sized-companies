"""Envia TAREFA ou RESULTADO a um ambiente de teste isolado."""

import argparse
import getpass
import json
import os
from pathlib import Path

import httpx
from pydantic import ValidationError
from sinergia_contratos.envelope import Resultado, Tarefa


def enviar(args, token):
    modelo = Tarefa if args.tipo == "tarefa" else Resultado
    arquivo = args.arquivo.read_bytes()
    envelope = modelo.model_validate_json(arquivo)
    if "id_mensagem" not in json.loads(arquivo):
        raise ValueError("informe id_mensagem explicitamente")
    rota = "/tarefas" if args.tipo == "tarefa" else "/agentes/resultados"
    with httpx.Client(base_url=args.url, timeout=args.timeout, follow_redirects=False) as cli:
        resposta = cli.post(
            rota, headers={"Authorization": f"Bearer {token}"}, json=envelope.model_dump(mode="json")
        )
    resposta.raise_for_status()
    saida = {"http": resposta.status_code, "tipo": envelope.tipo, "id_mensagem": str(envelope.id_mensagem)}
    if args.tipo == "tarefa":
        if resposta.status_code == 200:
            resultado = Resultado.model_validate_json(resposta.content)
            if (resultado.em_resposta_a, resultado.origem, resultado.acao) != (
                envelope.id_mensagem,
                envelope.destino,
                envelope.acao,
            ):
                raise ValueError("RESULTADO incompatível com a TAREFA enviada")
            saida.update(status=resultado.status, id_resultado=str(resultado.id_mensagem))
        elif resposta.status_code == 202:
            aceite = resposta.json()
            if (
                not isinstance(aceite, dict)
                or aceite.get("aceita") is not True
                or aceite.get("id_mensagem") != str(envelope.id_mensagem)
            ):
                raise ValueError("aceite não confirma o UUID da TAREFA enviada")
        else:
            raise ValueError("resposta diferente de HTTP 200/202")
        if args.esperar and resposta.status_code != args.esperar:
            raise ValueError(f"esperava HTTP {args.esperar}, recebeu {resposta.status_code}")
    else:
        ack = resposta.json()
        if not isinstance(ack, dict) or ack.get("ok") is not True:
            raise ValueError("o A0 não confirmou o callback")
        saida["repetido"] = ack.get("repetido") is True
    return saida


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tipo", choices=["tarefa", "callback"])
    parser.add_argument("url", help="base HTTP explícita do serviço de teste")
    parser.add_argument("arquivo", type=Path)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--esperar", type=int, choices=[200, 202], help="status esperado para TAREFA")
    parser.add_argument(
        "--ambiente-isolado", action="store_true", help="confirma que a URL é de uma instância descartável"
    )
    args = parser.parse_args()
    if not args.ambiente_isolado:
        parser.error("confirme --ambiente-isolado antes de enviar mensagens que podem gravar dados")
    if (args.tipo == "callback" and args.esperar) or not 0 < args.timeout <= 300:
        parser.error("use --esperar só para TAREFA e timeout positivo de até 300 s")
    token = os.environ.get("SINERGIA_TOKEN")
    if not token:
        if not os.isatty(0):
            parser.error("forneça SINERGIA_TOKEN por um ambiente privado")
        token = getpass.getpass("Token do agente de teste: ")
    if not token or not token.isascii() or any(c.isspace() for c in token):
        parser.error("token ausente ou inválido")
    try:
        print(json.dumps(enviar(args, token), ensure_ascii=False, indent=2))
    except ValidationError as erro:
        raise SystemExit(f"Envelope inválido: {erro.error_count()} erro(s)") from None
    except httpx.HTTPStatusError as erro:
        raise SystemExit(f"Serviço respondeu HTTP {erro.response.status_code}") from None
    except (httpx.HTTPError, OSError, ValueError) as erro:
        detalhe = str(erro) if type(erro) is ValueError else type(erro).__name__
        raise SystemExit(f"Envio de teste falhou: {detalhe}") from None


if __name__ == "__main__":
    main()
