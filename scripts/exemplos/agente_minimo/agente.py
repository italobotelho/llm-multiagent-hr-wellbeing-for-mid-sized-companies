"""Base didática do A2. Executa somente a ação a2.responder."""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import sqlite3
import time
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sinergia_contratos.catalogo import acoes_do_agente
from sinergia_contratos.envelope import Resultado, Tarefa, resultado_para

ACAO = "a2.responder"
VERSAO = "0.1.0-exemplo"


@dataclass(frozen=True)
class Config:
    banco: Path
    a0: str
    host: str
    porta: int
    esquema: str
    modo: str

    @classmethod
    def ambiente(cls) -> Config:
        modo = os.getenv("AGENTE_MODO", "sincrono")
        esquema = os.getenv("AGENTE_ESQUEMA", "http")
        if modo not in {"sincrono", "assincrono"} or esquema not in {"http", "https"}:
            raise ValueError("modo ou esquema inválido")
        return cls(
            Path(os.getenv("AGENTE_BANCO", "dados/agente-minimo.sqlite3")),
            os.getenv("A0_URL", "http://127.0.0.1:18000"),
            os.getenv("AGENTE_HOST", "127.0.0.1"),
            int(os.getenv("AGENTE_PORTA", "8112")),
            esquema,
            modo,
        )


class Armazem:
    def __init__(self, caminho: Path):
        self.caminho = caminho
        caminho.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        caminho.touch(mode=0o600, exist_ok=True)
        with closing(self.conectar()) as con, con:
            con.execute(
                "CREATE TABLE IF NOT EXISTS credencial (id INTEGER PRIMARY KEY CHECK (id = 1), token TEXT NOT NULL)"
            )
            con.execute("""CREATE TABLE IF NOT EXISTS recibo (
                id TEXT PRIMARY KEY, resumo TEXT NOT NULL, modo TEXT NOT NULL,
                resultado TEXT NOT NULL, confirmado INTEGER NOT NULL DEFAULT 0
            )""")

    def conectar(self) -> sqlite3.Connection:
        return sqlite3.connect(self.caminho)

    def token(self) -> str:
        with closing(self.conectar()) as con:
            linha = con.execute("SELECT token FROM credencial WHERE id = 1").fetchone()
        return linha[0] if linha else ""

    def guardar_token(self, token: str) -> None:
        with closing(self.conectar()) as con, con:
            con.execute(
                """INSERT INTO credencial (id, token) VALUES (1, ?)
                        ON CONFLICT(id) DO UPDATE SET token = excluded.token""",
                (token,),
            )

    def receber(self, tarefa: Tarefa, modo: str) -> tuple[str, str]:
        ident = str(tarefa.id_mensagem)
        canonico = json.dumps(tarefa.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        resumo = hashlib.sha256(canonico.encode()).hexdigest()
        with closing(self.conectar()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            anterior = con.execute(
                "SELECT resumo, modo, resultado FROM recibo WHERE id = ?", (ident,)
            ).fetchone()
            if anterior:
                if anterior[0] != resumo:
                    raise HTTPException(409, "UUID já associado a outra TAREFA")
                return anterior[1], anterior[2]
            resultado = responder(tarefa).model_dump_json()
            con.execute(
                "INSERT INTO recibo (id, resumo, modo, resultado) VALUES (?, ?, ?, ?)",
                (ident, resumo, modo, resultado),
            )
            return modo, resultado

    def pendentes(self) -> int:
        with closing(self.conectar()) as con:
            return con.execute(
                "SELECT count(*) FROM recibo WHERE modo = 'assincrono' AND confirmado = 0"
            ).fetchone()[0]

    def callback(self, ident: UUID) -> str:
        with closing(self.conectar()) as con:
            linha = con.execute(
                "SELECT resultado FROM recibo WHERE id = ? AND modo = 'assincrono'", (str(ident),)
            ).fetchone()
        if not linha:
            raise ValueError("TAREFA assíncrona não encontrada")
        return linha[0]

    def confirmar(self, ident: UUID) -> None:
        with closing(self.conectar()) as con, con:
            con.execute("UPDATE recibo SET confirmado = 1 WHERE id = ?", (str(ident),))


def responder(tarefa: Tarefa) -> Resultado:
    pergunta = tarefa.payload.get("pergunta")
    if not isinstance(pergunta, str) or not pergunta.strip():
        return resultado_para(
            tarefa, status="ERRO", erro={"codigo": "PERGUNTA_INVALIDA", "mensagem": "Informe uma pergunta."}
        )
    return resultado_para(
        tarefa,
        saidas=[
            {
                "para": {"perfil": tarefa.contexto.perfil, "id_colaborador": tarefa.contexto.id_colaborador},
                "titulo": "Resposta de demonstração",
                "texto": "O agente recebeu a pergunta. A lógica de orientação será implementada no agente real.",
            }
        ],
    )


def cartao() -> dict:
    return {
        "agente": "A2",
        "nome": "A2 de estudo",
        "versao": VERSAO,
        "protocolo": "sinergia/1",
        "transporte": "REST",
        "simulado": True,
        "acoes": [a for a in acoes_do_agente("A2") if a["acao"] == ACAO],
    }


def criar_app(config: Config | None = None) -> FastAPI:
    config = config or Config.ambiente()
    armazem = Armazem(config.banco)
    app = FastAPI(title="SinergIA 2 — A2 de estudo")

    @app.get("/saude")
    def saude():
        return {
            "ok": True,
            "agente": "A2",
            "versao": VERSAO,
            "modo": config.modo,
            "tarefas_pendentes": armazem.pendentes(),
        }

    @app.get("/cartao")
    def ver_cartao():
        return cartao()

    @app.post("/tarefas")
    async def tarefas(request: Request, authorization: str = Header(default="")):
        token = armazem.token()
        if not token or not hmac.compare_digest(authorization.encode(), f"Bearer {token}".encode()):
            raise HTTPException(401, "token ausente ou inválido")
        try:
            dados = await request.json()
            if not isinstance(dados, dict) or "id_mensagem" not in dados:
                raise ValueError("id_mensagem obrigatório")
            tarefa = Tarefa.model_validate(dados)
        except (ValueError, ValidationError):
            raise HTTPException(422, "TAREFA inválida") from None
        if tarefa.destino != "A2" or tarefa.acao != ACAO:
            raise HTTPException(422, "destino ou ação não atendidos pelo exemplo")
        modo, resultado = armazem.receber(tarefa, config.modo)
        if modo == "assincrono":
            return JSONResponse(
                {"aceita": True, "id_mensagem": str(tarefa.id_mensagem), "modo": "manual"}, status_code=202
            )
        return JSONResponse(json.loads(resultado))

    return app


def registrar(cliente: httpx.Client, config: Config, armazem: Armazem, codigo: str) -> str:
    resposta = cliente.post(
        "/agentes/registrar",
        json={
            "codigo_registro": codigo,
            "cartao": cartao(),
            "endereco": {"esquema": config.esquema, "host": config.host, "porta": config.porta},
        },
    )
    resposta.raise_for_status()
    dados = resposta.json()
    armazem.guardar_token(dados["token"])
    return dados["situacao"]


def cabecalho(armazem: Armazem) -> dict:
    token = armazem.token()
    if not token:
        raise ValueError("registre primeiro o agente")
    return {"Authorization": f"Bearer {token}"}


def sinal(cliente: httpx.Client, config: Config, armazem: Armazem) -> str:
    resposta = cliente.post(
        "/agentes/A2/sinal",
        headers=cabecalho(armazem),
        json={
            "versao": VERSAO,
            "modo": "manual" if config.modo == "assincrono" else "automatico",
            "tarefas_pendentes": armazem.pendentes(),
        },
    )
    resposta.raise_for_status()
    return resposta.json()["situacao"]


def enviar_callback(cliente: httpx.Client, armazem: Armazem, ident: UUID) -> None:
    resposta = cliente.post(
        "/agentes/resultados", headers=cabecalho(armazem), json=json.loads(armazem.callback(ident))
    )
    resposta.raise_for_status()
    if resposta.json().get("ok") is not True:
        raise ValueError("A0 não confirmou o recebimento")
    armazem.confirmar(ident)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    comandos = parser.add_subparsers(dest="comando", required=True)
    comandos.add_parser("registrar")
    sinais = comandos.add_parser("sinal")
    sinais.add_argument(
        "--intervalo", type=int, default=0, help="segundos entre sinais, ou 0 para um único sinal"
    )
    callback = comandos.add_parser("callback")
    callback.add_argument("id_tarefa", type=UUID)
    args = parser.parse_args()
    config = Config.ambiente()
    armazem = Armazem(config.banco)
    with httpx.Client(base_url=config.a0, timeout=15, follow_redirects=False) as cliente:
        try:
            if args.comando == "registrar":
                print(registrar(cliente, config, armazem, os.environ["AGENTE_CODIGO_REGISTRO"]))
            elif args.comando == "callback":
                enviar_callback(cliente, armazem, args.id_tarefa)
                print("RESULTADO recebido pelo A0")
            else:
                print(sinal(cliente, config, armazem), flush=True)
                while args.intervalo > 0:
                    time.sleep(args.intervalo)
                    print(sinal(cliente, config, armazem), flush=True)
        except httpx.HTTPStatusError as erro:
            raise SystemExit(f"A0 respondeu HTTP {erro.response.status_code}") from None
        except httpx.RequestError as erro:
            raise SystemExit(f"Falha de comunicação: {type(erro).__name__}") from None


if __name__ == "__main__":
    main()
