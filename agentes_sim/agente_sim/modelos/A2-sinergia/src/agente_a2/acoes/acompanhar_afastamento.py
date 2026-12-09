"""a2.acompanhar_afastamento — F7: contato de cuidado no marco de retorno.

Restrito ao marco exclusivo de retorno (`marco="retorno"`), com texto por modelo
fixo e sem LLM: mensagem de cuidado a quem retorna de afastamento precisa de tom
previsível e não pode tocar em saúde. Orientações legais só aparecem quando
``prazos_legais`` indica (ou duração >= 30 dias), e sempre com fonte:

* ``exame_retorno`` (30 dias ou mais)  -> SO-Q010

F7 é a exceção à regra "não falar com quem está afastado" (relatório 12.7).
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel
from sinergia_contratos import Decisao, Saida, Tarefa

from .comum import Dependencias, Parcial, agora, fontes_de, iso, no_horario, para_colaborador, primeiro_nome


class Periodo(BaseModel):
    inicio: date
    fim: date


class PayloadAcompanhar(BaseModel):
    id_caso: int
    marco: Literal["retorno"]
    dias: int | None = None
    prazos_legais: list[str] = []
    periodo: Periodo | None = None  # opcional; se ausente, vem do registro_inicial


def executar(tarefa: Tarefa, dep: Dependencias) -> Parcial:
    cfg = dep.config
    p = PayloadAcompanhar.model_validate(tarefa.payload)
    ri = tarefa.registro_inicial or {}
    momento = agora(tarefa, cfg.fuso)
    hoje = momento.date()
    nome = primeiro_nome(ri.get("nome"))

    ids: list[str] = []
    bem_vindo = f"Que bom ter você de volta, {nome}!" if nome else "Que bom ter você de volta!"
    texto = f"{bem_vindo} Lembre-se de entregar o original do atestado ao RH."
    if "exame_retorno" in p.prazos_legais or (p.dias or 0) >= 30:
        texto += (
            " Como o afastamento foi de 30 dias ou mais, o exame de retorno ao trabalho é feito antes de "
            "você voltar às suas funções; o serviço de saúde vai orientar o agendamento."
        )
        ids.append("SO-Q010")
    texto += " Qualquer dúvida, estou por aqui."

    # Mensagem de cuidado sai às 10h do dia do marco (ou já, se passou desse horário).
    alvo = no_horario(hoje, "10:00", cfg.fuso)
    agendar = iso(alvo) if momento < alvo else None
    trechos = dep.recuperador.por_ids(ids, hoje) if ids else []

    return Parcial(
        payload={"id_caso": p.id_caso, "marco": p.marco, "ids_trechos": ids},
        saidas=[
            Saida(
                tipo="mensagem",
                para=para_colaborador(tarefa, ri.get("id_colaborador")),
                texto=texto,
                fontes=fontes_de(trechos),
                agendar_para=agendar,
            )
        ],
        telemetria={"modo": "fixo_f7"},
        decisao=Decisao(motivo=f"modelo fixo F7 (marco {p.marco})", usou_llm=False, confianca=1.0),
    )
