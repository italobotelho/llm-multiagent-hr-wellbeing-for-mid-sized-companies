"""Envelope `sinergia/1` (seção 8.1) em Pydantic v2.

TAREFA vai do A0 ao agente; RESULTADO volta do agente ao A0. Campos extras são recusados
(extra="forbid") para que erros de digitação apareçam logo, com mensagem clara.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .catalogo import ACOES, EVENTOS

Agente = Literal["A0", "A1", "A2", "A3"]
Estado = Literal[
    "NOVO",
    "RECEBIDO",
    "VALIDADO",
    "EM_VALIDACAO_RH",
    "SEM_PENDENCIAS",
    "DIVERGENCIA",
    "ESCALADO",
    "EM_ACOMPANHAMENTO",
    "ENCERRADO",
]


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Correlacao(_Base):
    id_caso: int | None = None
    thread_id: str | None = None
    id_tarefa: str | None = None


class Contexto(_Base):
    id_colaborador: int | None = None
    perfil: str
    canal: Literal["portal", "email", "painel"] = "portal"
    data_hora: datetime


class Para(_Base):
    perfil: str
    id_colaborador: int | None = None


class Saida(_Base):
    tipo: Literal["mensagem", "lembrete", "aviso", "alerta"] = "mensagem"
    para: Para
    nivel_detalhe: Literal["individual", "pseudonimizado", "agregado"] = "individual"
    titulo: str
    texto: str
    fontes: list[Any] = Field(default_factory=list)
    canais_sugeridos: list[Literal["painel", "email"]] = Field(default_factory=lambda: ["painel"])
    agendar_para: datetime | None = None
    sensivel: bool = False


class Evento(_Base):
    tipo: str
    dados: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _tipo_conhecido(self):
        if self.tipo not in EVENTOS:
            raise ValueError(f"evento desconhecido: {self.tipo!r} (conhecidos: {', '.join(EVENTOS)})")
        return self


class Decisao(_Base):
    motivo: str | None = None
    usou_llm: bool = False
    confianca: float | None = None
    modelo: str | None = None


class Erro(_Base):
    codigo: str
    mensagem: str
    reprocessavel: bool = False


class _Envelope(_Base):
    protocolo: Literal["sinergia/1"] = "sinergia/1"
    id_mensagem: uuid.UUID = Field(default_factory=uuid.uuid4)
    acao: str
    origem: Agente
    destino: Agente
    correlacao: Correlacao = Field(default_factory=Correlacao)
    payload: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _acao_conhecida(self):
        if self.acao not in ACOES:
            raise ValueError(f"ação desconhecida: {self.acao!r}")
        return self


class Tarefa(_Envelope):
    tipo: Literal["TAREFA"] = "TAREFA"
    contexto: Contexto
    registro_inicial: dict[str, Any] | None = None

    @model_validator(mode="after")
    def _destino_certo(self):
        agente = ACOES[self.acao][0]
        if self.destino != agente:
            raise ValueError(f"a ação {self.acao} é do {agente}, não do {self.destino}")
        if self.origem != "A0":
            raise ValueError("toda TAREFA sai do A0")
        return self


class Resultado(_Envelope):
    tipo: Literal["RESULTADO"] = "RESULTADO"
    em_resposta_a: uuid.UUID
    status: Literal["OK", "PRECISA_HUMANO", "ERRO"]
    estado_proposto: Estado | None = None
    saidas: list[Saida] = Field(default_factory=list)
    eventos: list[Evento] = Field(default_factory=list)
    decisao: Decisao | None = None
    erro: Erro | None = None

    @model_validator(mode="after")
    def _coerente(self):
        if self.status == "ERRO" and self.erro is None:
            raise ValueError("status ERRO exige o campo erro {codigo, mensagem, reprocessavel}")
        if self.destino != "A0":
            raise ValueError("todo RESULTADO volta para o A0")
        if self.origem != ACOES[self.acao][0]:
            raise ValueError(f"a ação {self.acao} é do {ACOES[self.acao][0]}, não do {self.origem}")
        return self


def nova_tarefa(
    acao: str,
    *,
    contexto: Contexto,
    payload: dict | None = None,
    id_caso: int | None = None,
    thread_id: str | None = None,
    registro_inicial: dict | None = None,
) -> Tarefa:
    id_msg = uuid.uuid4()
    return Tarefa(
        id_mensagem=id_msg,
        acao=acao,
        origem="A0",
        destino=ACOES[acao][0],
        contexto=contexto,
        correlacao=Correlacao(id_caso=id_caso, thread_id=thread_id, id_tarefa=str(id_msg)),
        registro_inicial=registro_inicial,
        payload=payload or {},
    )


def resultado_para(tarefa: Tarefa, *, status: str = "OK", **campos) -> Resultado:
    return Resultado(
        acao=tarefa.acao,
        origem=tarefa.destino,
        destino="A0",
        correlacao=tarefa.correlacao,
        em_resposta_a=tarefa.id_mensagem,
        status=status,
        **campos,
    )
