"""API REST sinergia/1 para o A0. Usa SQLite local para cadastro e resultados recentes."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import secrets
import sqlite3
import time
from contextlib import asynccontextmanager, closing, contextmanager
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import Literal
from uuid import UUID

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, ValidationError
from sinergia_contratos import Tarefa
from sinergia_contratos.modelos import Correlacao
from starlette.concurrency import run_in_threadpool

from . import __version__
from .agente import PENDENTES, criar_agente_a2
from .config import RAIZ

log = logging.getLogger(__name__)
ACOES_A0 = {"a2.responder", "a2.orientar_epi", "a2.acompanhar_afastamento"} | PENDENTES


class ContextoA0(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_colaborador: int | None = None
    perfil: str
    canal: Literal["portal", "email", "painel"] = "portal"
    data_hora: datetime


class CorrelacaoA0(Correlacao):
    model_config = ConfigDict(extra="forbid")


class TarefaA0(Tarefa):
    model_config = ConfigDict(extra="forbid")

    contexto: ContextoA0
    correlacao: CorrelacaoA0 = CorrelacaoA0()
    protocolo: Literal["sinergia/1"] = "sinergia/1"
    tipo: Literal["TAREFA"] = "TAREFA"
    origem: Literal["A0"]
    destino: Literal["A2"]
    id_mensagem: UUID


def cartao() -> dict:
    return {
        "agente": "A2",
        "nome": "A2 — Bem-estar e orientação",
        "versao": __version__,
        "protocolo": "sinergia/1",
        "transporte": "REST",
        "simulado": False,
        "modo": "automatico",
        "acoes": ["a2.responder", "a2.orientar_epi", "a2.acompanhar_afastamento"],
    }


class Estado:
    def __init__(self, caminho: Path):
        caminho.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.close(os.open(caminho, os.O_CREAT | os.O_WRONLY, 0o600))
        self.caminho = caminho
        self.trava = Lock()
        self.trava_init = Lock()
        self.trava_exec = Lock()
        self._trava_msgs = Lock()
        self._travas_msg: dict[str, tuple[Lock, int]] = {}
        self.agente = None
        self.agente_teste = None
        self.pronto = False
        self.erro_carga: str | None = None
        with closing(sqlite3.connect(caminho)) as bd:
            bd.executescript("""
                CREATE TABLE IF NOT EXISTS cadastro (id INTEGER PRIMARY KEY CHECK (id = 1), token TEXT);
                CREATE TABLE IF NOT EXISTS respostas (
                    id TEXT PRIMARY KEY, assinatura TEXT NOT NULL, resultado TEXT NOT NULL, criado REAL NOT NULL
                );
            """)
            linha = bd.execute("SELECT token FROM cadastro WHERE id = 1").fetchone()
        self.token = linha[0] if linha else None
        self.situacao = "sem_contato" if self.token else "sem_cadastro"

    def carregar_agente(self) -> None:
        """Pré-carrega o agente (e embeddings locais) fora de self.trava."""
        with self.trava_init:
            try:
                if self.agente is None:
                    self.agente = criar_agente_a2()
                self.pronto = True
                self.erro_carga = None
            except Exception as exc:
                self.pronto = False
                self.erro_carga = type(exc).__name__
                raise

    def _obter_agente(self, teste: bool):
        with self.trava_init:
            if self.agente is None:
                self.agente = criar_agente_a2()
            self.pronto = True
            if not teste:
                return self.agente
            if self.agente_teste is None:
                from .config import ConfigA2
                from .demo import repositorio_demo

                config = ConfigA2()
                embedder = getattr(
                    getattr(getattr(self.agente, "dep", None), "recuperador", None), "embedder", None
                )
                self.agente_teste = criar_agente_a2(
                    config, embedder=embedder, registro=None, repositorio=repositorio_demo(config.fuso)
                )
            return self.agente_teste

    def salvar_token(self, token: str | None) -> None:
        with self.trava, closing(sqlite3.connect(self.caminho)) as bd, bd:
            bd.execute("INSERT OR REPLACE INTO cadastro VALUES (1, ?)", (token,))
        self.token = token

    @contextmanager
    def _trava_mensagem(self, chave: str):
        with self._trava_msgs:
            trava, em_uso = self._travas_msg.get(chave, (Lock(), 0))
            self._travas_msg[chave] = (trava, em_uso + 1)
        trava.acquire()
        try:
            yield
        finally:
            trava.release()
            with self._trava_msgs:
                atual, em_uso = self._travas_msg[chave]
                if em_uso <= 1:
                    del self._travas_msg[chave]
                else:
                    self._travas_msg[chave] = (atual, em_uso - 1)

    def _buscar_resposta_gravada(self, chave: str, assinatura: str, limpar: bool = False) -> dict | None:
        with self.trava, closing(sqlite3.connect(self.caminho)) as bd:
            if limpar:
                bd.execute("DELETE FROM respostas WHERE criado < ?", (time.time() - 86400,))
            anterior = bd.execute(
                "SELECT assinatura, resultado FROM respostas WHERE id = ?", (chave,)
            ).fetchone()
            if limpar:
                bd.commit()
        if not anterior:
            return None
        if anterior[0] != assinatura:
            raise HTTPException(409, "UUID já utilizado por outra tarefa")
        return json.loads(anterior[1])

    def responder(self, entrada: TarefaA0, teste: bool) -> dict:
        dados = entrada.model_dump(mode="json")
        assinatura = hashlib.sha256(json.dumps([teste, dados], sort_keys=True).encode()).hexdigest()
        chave = dados["id_mensagem"]
        with self._trava_mensagem(chave):
            anterior = self._buscar_resposta_gravada(chave, assinatura, limpar=True)
            if anterior is not None:
                return anterior

            agente = self._obter_agente(teste)
            # AgenteA2 compartilha estado mutável sem trava (_ja_respondidas, dep.cache, _bm25, SQLite),
            # portanto trava_exec serializa a execução mantendo trava_init isolada para o warm-up.
            with self.trava_exec:
                resultado = agente.executar(dados, origem="a0").model_dump(mode="json")
            for saida in resultado["saidas"]:
                saida["titulo"] = "Bem-estar e orientação"
                saida["fontes"] = [f"{fonte['titulo']} ({fonte['versao']})" for fonte in saida["fontes"]]
                if saida["para"]["perfil"] == "colaborador":
                    saida["para"]["perfil"] = entrada.contexto.perfil
            if resultado["payload"].get("encaminhar_para") == "RH":
                resultado["payload"]["encaminhar_rh"] = True
            if not (resultado["erro"] or {}).get("reprocessavel"):
                with self.trava, closing(sqlite3.connect(self.caminho)) as bd, bd:
                    bd.execute(
                        "INSERT OR IGNORE INTO respostas VALUES (?, ?, ?, ?)",
                        (chave, assinatura, json.dumps(resultado), time.time()),
                    )
                    gravada = bd.execute("SELECT resultado FROM respostas WHERE id = ?", (chave,)).fetchone()
                if gravada:
                    return json.loads(gravada[0])
            return resultado


async def manter_cadastro(estado: Estado, url: str, endereco: dict, codigo: str | None) -> None:
    async with httpx.AsyncClient(timeout=10) as cliente:
        while True:
            espera = 60
            try:
                if not estado.token and codigo:
                    r = await cliente.post(
                        f"{url}/agentes/registrar",
                        json={
                            "codigo_registro": codigo,
                            "cartao": cartao(),
                            "endereco": endereco,
                        },
                    )
                    r.raise_for_status()
                    dados = r.json()
                    estado.salvar_token(dados["token"])
                    estado.situacao = dados["situacao"]
                if estado.token:
                    r = await cliente.post(
                        f"{url}/agentes/A2/sinal",
                        headers={"Authorization": f"Bearer {estado.token}"},
                        json={"versao": __version__, "modo": "automatico", "tarefas_pendentes": 0},
                    )
                    if r.status_code in (401, 403, 404):
                        estado.salvar_token(None)
                        estado.situacao = "sem_cadastro"
                        espera = 10
                    else:
                        r.raise_for_status()
                        estado.situacao = r.json()["situacao"]
            except (httpx.HTTPError, ValueError, KeyError) as exc:
                estado.situacao = "sem_contato"
                log.warning("Falha de cadastro ou sinal ao A0 (%s)", type(exc).__name__)
                espera = 10
            await asyncio.sleep(espera)


@asynccontextmanager
async def ciclo(app: FastAPI):
    load_dotenv(RAIZ / ".env")
    estado = Estado(Path(os.getenv("A2_ESTADO_API", str(RAIZ / "dados" / "api_a0.sqlite3"))))
    app.state.protocolo = estado
    await run_in_threadpool(estado.carregar_agente)
    url = os.getenv("A0_URL")
    tarefa = None
    if url:
        endereco = {
            "host": os.environ["A2_HOST_PUBLICO"],
            "porta": int(os.getenv("A2_PORTA_PUBLICA", os.getenv("A2_PORTA_API", "8102"))),
            "esquema": os.getenv("A2_ESQUEMA_PUBLICO", "http"),
        }
        tarefa = asyncio.create_task(
            manter_cadastro(estado, url.rstrip("/"), endereco, os.getenv("CODIGO_REGISTRO"))
        )
    try:
        yield
    finally:
        if tarefa:
            tarefa.cancel()
            await asyncio.gather(tarefa, return_exceptions=True)


app = FastAPI(lifespan=ciclo, docs_url=None, redoc_url=None, openapi_url=None)
app.get("/cartao")(cartao)


@app.get("/saude")
def saude(request: Request):
    estado: Estado = request.app.state.protocolo
    corpo = {
        "ok": estado.pronto,
        "pronto": estado.pronto,
        "agente": "A2",
        "versao": __version__,
        "modo": "automatico",
        "tarefas_pendentes": 0,
        "situacao_cadastro": estado.situacao,
    }
    if not estado.pronto:
        if estado.erro_carga:
            corpo["erro"] = estado.erro_carga
        return JSONResponse(corpo, status_code=503)
    return corpo


@app.post("/tarefas")
async def receber(request: Request) -> dict:
    estado: Estado = request.app.state.protocolo
    enviado = request.headers.get("Authorization", "")
    if not estado.token or not secrets.compare_digest(enviado.encode(), f"Bearer {estado.token}".encode()):
        raise HTTPException(401, "Token do agente ausente ou inválido")
    try:
        entrada = TarefaA0.model_validate(await request.json())
    except (ValidationError, ValueError):
        raise HTTPException(422, "Envelope sinergia/1 inválido") from None
    if entrada.acao not in ACOES_A0:
        raise HTTPException(422, "Ação fora do catálogo A2 do A0")
    teste = request.headers.get("X-Sinergia-Teste") == "1" or (entrada.correlacao.thread_id or "").startswith(
        "teste:"
    )
    return await run_in_threadpool(estado.responder, entrada, teste)


def main() -> None:
    import uvicorn

    load_dotenv(RAIZ / ".env")
    uvicorn.run(
        app,
        host=os.getenv("A2_HOST_API", "127.0.0.1"),
        port=int(os.getenv("A2_PORTA_API", "8102")),
        workers=1,
    )


if __name__ == "__main__":
    main()
