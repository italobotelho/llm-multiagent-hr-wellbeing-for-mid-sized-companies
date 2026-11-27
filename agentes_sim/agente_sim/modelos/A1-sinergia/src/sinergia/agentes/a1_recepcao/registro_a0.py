"""Ações de registro do A1 usando o esquema de afastamento do SinergIA 2."""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timedelta

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field
from sinergia_contratos import Resultado, Tarefa, resultado_para

from .validador import calcular_prazo_entrega_fisica, nomes_compativeis

ACOES_REGISTRO = (
    "a1.confirmar",
    "a1.registrar_formulario",
    "a1.aplicar_decisao_rh",
    "a1.registrar_baixa_fisica",
)
TIPOS = {"ATESTADO_MEDICO", "ATESTADO_ODONTOLOGICO", "DECLARACAO_COMPARECIMENTO", "ACOMPANHAMENTO_FAMILIAR"}
DECISOES = {
    "validar": ("VALIDADO", "VALIDADO_RH"),
    "pedir_correcao": ("NOVO", "CORRECAO_PEDIDA"),
    "rejeitar": ("ENCERRADO", "REJEITADO"),
}


class Profissional(BaseModel):
    nome: str | None = None
    conselho: str | None = None
    numero: str | None = None
    uf: str | None = None


class DadosAtestado(BaseModel):
    tipo: str = "ATESTADO_MEDICO"
    inicio: date
    dias: int | None = Field(default=None, ge=1, le=365)
    fim: date | None = None
    data_emissao: date | None = None
    profissional: Profissional | None = None
    clinica: str | None = None
    nome_no_documento: str | None = None


def erro(t: Tarefa, codigo: str, mensagem: str, *, reprocessavel: bool = False) -> Resultado:
    return resultado_para(
        t,
        status="ERRO",
        erro={
            "codigo": codigo,
            "mensagem": mensagem,
            "reprocessavel": reprocessavel,
        },
    )


def resposta(t: Tarefa, *, estado=None, payload=None, eventos=(), texto=None) -> Resultado:
    return resultado_para(
        t,
        status="PRECISA_HUMANO" if estado == "EM_VALIDACAO_RH" else "OK",
        estado_proposto=estado,
        payload=payload or {},
        eventos=[{"tipo": tipo, "dados": dados} for tipo, dados in eventos],
        saidas=[
            {
                "titulo": "Recepção de atestados",
                "texto": texto,
                "para": {"perfil": t.contexto.perfil, "id_colaborador": t.contexto.id_colaborador},
            }
        ]
        if texto
        else [],
    )


def divergencia(tipo, campo, documento=None, informado=None) -> dict:
    return {"tipo": tipo, "campo": campo, "valor_documento": documento, "valor_informado": informado}


def texto_opcional(valor):
    return str(valor) if valor is not None else None


class RegistroA0:
    def __init__(self, dsn: str, senha: str | None, prazo_dias: int):
        self.dsn = dsn
        self.senha = senha
        self.prazo_dias = prazo_dias

    def executar(self, t: Tarefa, avaliar_anexo) -> Resultado:
        id_caso = t.correlacao.id_caso
        if not id_caso or not t.contexto.id_colaborador:
            return erro(t, "CASO_OBRIGATORIO", "Informe o caso e o colaborador.")
        dados = t.model_dump(mode="json")
        # O link assinado pode ser renovado ao repetir a mesma tarefa.
        arquivo = dados["payload"].get("arquivo")
        if isinstance(arquivo, dict):
            arquivo.pop("url", None)
        assinatura = hashlib.sha256(json.dumps(dados, sort_keys=True).encode()).hexdigest()
        opcoes = {"password": self.senha} if self.senha is not None else {}
        with psycopg.connect(self.dsn, row_factory=dict_row, connect_timeout=5, **opcoes) as con:
            con.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (str(t.id_mensagem),))
            anterior = con.execute(
                "SELECT assinatura, resultado FROM afastamento.resultado_a1 WHERE id_mensagem = %s",
                (t.id_mensagem,),
            ).fetchone()
            if anterior:
                if anterior["assinatura"] != assinatura:
                    return erro(t, "MENSAGEM_REUTILIZADA", "Esta mensagem já identifica outra tarefa.")
                return Resultado.model_validate(anterior["resultado"])
            con.execute("SELECT pg_advisory_xact_lock(18301, %s)", (id_caso,))
            if t.acao in ("a1.confirmar", "a1.registrar_formulario"):
                resultado = self.registrar(con, t, avaliar_anexo)
            else:
                resultado = self.aplicar_acao_rh(con, t)
            con.execute(
                "INSERT INTO afastamento.resultado_a1 VALUES (%s, %s, %s)",
                (t.id_mensagem, assinatura, Jsonb(resultado.model_dump(mode="json"))),
            )
            return resultado

    def registrar(self, con, t: Tarefa, avaliar_anexo) -> Resultado:
        formulario = t.acao == "a1.registrar_formulario"
        origem = "FORMULARIO" if formulario else "CHAT"
        campos = t.payload.get("formulario" if formulario else "atestado_confirmado") or {}
        dados = DadosAtestado.model_validate(campos)
        emissao = dados.data_emissao or dados.inicio
        fim = dados.inicio + timedelta(days=dados.dias - 1) if dados.dias is not None else dados.fim
        if dados.tipo not in TIPOS or fim is None or not 1 <= (fim - dados.inicio).days + 1 <= 365:
            return erro(t, "DADOS_INVALIDOS", "Confira o tipo e o período do atestado.")
        if (formulario and dados.fim and dados.fim != fim) or emissao > t.contexto.data_hora.date():
            return erro(t, "DADOS_INVALIDOS", "Confira as datas do atestado.")
        atual = con.execute(
            "SELECT id_atestado, id_colaborador, situacao_validacao FROM afastamento.atestado WHERE id_caso_a0 = %s FOR UPDATE",
            (t.correlacao.id_caso,),
        ).fetchone()
        if atual and (
            atual["id_colaborador"] != t.contexto.id_colaborador
            or atual["situacao_validacao"] != "CORRECAO_PEDIDA"
        ):
            return erro(t, "CASO_JA_REGISTRADO", "Já existe um registro para este caso.")
        pessoa = con.execute(
            "SELECT nome, data_admissao, data_desligamento FROM cadastro.colaborador WHERE id_colaborador = %s",
            (t.contexto.id_colaborador,),
        ).fetchone()
        if pessoa is None:
            return erro(t, "COLABORADOR_INEXISTENTE", "Colaborador não localizado no cadastro.")
        divergencias = []
        if pessoa["data_admissao"] > dados.inicio or (
            pessoa["data_desligamento"] and pessoa["data_desligamento"] < fim
        ):
            divergencias.append(divergencia("COLABORADOR_INATIVO", "periodo"))
        profissional = dados.profissional or Profissional()
        referencia = con.execute(
            """SELECT id_profissional FROM cadastro.profissional_saude
               WHERE conselho = %s AND numero = %s AND uf = %s AND ativo""",
            (profissional.conselho, profissional.numero, profissional.uf),
        ).fetchone()
        if referencia is None:
            divergencias.append(divergencia("PROFISSIONAL_FORA_DA_LISTA", "profissional"))
        if (
            dados.clinica
            and not con.execute(
                "SELECT 1 FROM cadastro.clinica WHERE lower(nome) = lower(%s) AND ativo",
                (dados.clinica,),
            ).fetchone()
        ):
            divergencias.append(divergencia("CLINICA_DESCONHECIDA", "clinica", dados.clinica))
        lido = (
            avaliar_anexo()
            if formulario and t.payload.get("arquivo")
            else t.payload.get("atestado_extraido", {})
        )
        nome = lido.get("nome_no_documento") or dados.nome_no_documento
        if nome and not nomes_compativeis(nome, pessoa["nome"]):
            divergencias.append(divergencia("NOME_DIFERENTE", "nome_no_documento", nome, pessoa["nome"]))
        publico = dados.model_dump(mode="json") | {
            "fim": fim.isoformat(),
            "dias": (fim - dados.inicio).days + 1,
            "data_emissao": emissao.isoformat(),
            "nome_no_documento": nome,
        }
        comparar = ("tipo", "inicio", "dias", "data_emissao")
        for campo in comparar:
            if lido.get(campo) and lido[campo] != publico[campo]:
                divergencias.append(
                    divergencia("VALOR_CONFIRMADO_DIFERE", campo, lido[campo], publico[campo])
                )
        if formulario and t.payload.get("arquivo") and not lido.get("inicio"):
            divergencias.append(divergencia("BAIXA_CONFIANCA_CORRIGIDA", "documento"))
        for campo in ("conselho", "numero", "uf"):
            valor_lido = (lido.get("profissional") or {}).get(campo)
            informado = getattr(profissional, campo)
            if valor_lido and valor_lido != informado:
                divergencias.append(
                    divergencia("VALOR_CONFIRMADO_DIFERE", f"profissional.{campo}", valor_lido, informado)
                )

        situacao = "EM_VALIDACAO_RH" if divergencias else "VALIDADO_AUTOMATICO"
        estado = "EM_VALIDACAO_RH" if divergencias else "VALIDADO"
        prazo = calcular_prazo_entrega_fisica(fim, self.prazo_dias)
        descricao = " ".join(
            x for x in (profissional.nome, profissional.conselho, profissional.uf, profissional.numero) if x
        )
        linha = con.execute(
            """INSERT INTO afastamento.atestado
               (id_caso_a0, id_colaborador, tipo, data_emissao, inicio, fim, dias, id_profissional,
                profissional_texto, clinica_texto, origem_registro, situacao_validacao, prazo_entrega_original)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT (id_caso_a0) DO UPDATE SET
                 tipo=excluded.tipo, data_emissao=excluded.data_emissao, inicio=excluded.inicio,
                 fim=excluded.fim, dias=excluded.dias, id_profissional=excluded.id_profissional,
                 profissional_texto=excluded.profissional_texto, clinica_texto=excluded.clinica_texto,
                 situacao_validacao=excluded.situacao_validacao, prazo_entrega_original=excluded.prazo_entrega_original
               RETURNING id_atestado""",
            (
                t.correlacao.id_caso,
                t.contexto.id_colaborador,
                dados.tipo,
                emissao,
                dados.inicio,
                fim,
                publico["dias"],
                (referencia or {}).get("id_profissional"),
                descricao or None,
                dados.clinica,
                origem,
                situacao,
                prazo,
            ),
        ).fetchone()
        id_atestado = linha["id_atestado"]
        con.execute(
            "DELETE FROM afastamento.atestado_divergencia WHERE id_atestado = %s AND resolvida_em IS NULL",
            (id_atestado,),
        )
        for item in divergencias:
            con.execute(
                """INSERT INTO afastamento.atestado_divergencia
                   (id_atestado, tipo, campo, valor_documento, valor_informado) VALUES (%s,%s,%s,%s,%s)""",
                (
                    id_atestado,
                    item["tipo"],
                    item["campo"],
                    texto_opcional(item["valor_documento"]),
                    texto_opcional(item["valor_informado"]),
                ),
            )
        evento = {"id_atestado": id_atestado}
        eventos = [("atestado.registrado", evento)]
        if divergencias:
            eventos.append(("atestado.em_validacao_rh", evento))
        return resposta(
            t,
            estado=estado,
            eventos=eventos,
            payload={
                **evento,
                "atestado": publico,
                "situacao_validacao": situacao,
                "prazos": {"entrega_original": prazo.isoformat()},
                "divergencias": divergencias,
            },
            texto="Atestado enviado para revisão do RH." if divergencias else "Atestado registrado.",
        )

    def aplicar_acao_rh(self, con, t: Tarefa) -> Resultado:
        if t.contexto.perfil.upper() not in {"RH", "ADMIN"}:
            return erro(t, "NAO_AUTORIZADO", "Esta ação é reservada ao RH.")
        p = t.payload
        linha = con.execute(
            """SELECT id_atestado, situacao_validacao FROM afastamento.atestado
               WHERE id_caso_a0 = %s AND id_colaborador = %s AND id_atestado = %s FOR UPDATE""",
            (t.correlacao.id_caso, t.contexto.id_colaborador, p.get("id_atestado")),
        ).fetchone()
        if linha is None:
            return erro(t, "ATESTADO_INEXISTENTE", "Atestado não localizado para este caso.")
        evento = {"id_atestado": linha["id_atestado"]}
        if t.acao == "a1.aplicar_decisao_rh":
            decisao = p.get("decisao")
            if decisao not in DECISOES or linha["situacao_validacao"] != "EM_VALIDACAO_RH":
                return erro(t, "DECISAO_INVALIDA", "Confira se o caso ainda aguarda revisão.")
            estado, situacao = DECISOES[decisao]
            con.execute(
                "UPDATE afastamento.atestado SET situacao_validacao = %s WHERE id_atestado = %s",
                (situacao, linha["id_atestado"]),
            )
            con.execute(
                """UPDATE afastamento.atestado_divergencia SET resolvida_por = %s, resolvida_em = now()
                   WHERE id_atestado = %s AND resolvida_em IS NULL""",
                (p.get("decidido_por") or t.contexto.perfil, linha["id_atestado"]),
            )
            return resposta(
                t,
                estado=estado,
                payload={**evento, "situacao_validacao": situacao},
                eventos=[("atestado.decisao_rh", {**evento, "decisao": decisao, "motivo": p.get("motivo")})],
            )
        recebido_por = p.get("recebido_por")
        if linha["situacao_validacao"] not in {"VALIDADO_AUTOMATICO", "VALIDADO_RH"} or not recebido_por:
            return erro(t, "BAIXA_INVALIDA", "A baixa exige um atestado validado e um responsável.")
        recebido_em = datetime.fromisoformat(p.get("data_hora") or t.contexto.data_hora.isoformat())
        baixa = con.execute(
            """INSERT INTO afastamento.baixa_fisica VALUES (%s,%s,%s)
               ON CONFLICT (id_atestado) DO NOTHING RETURNING recebido_em""",
            (linha["id_atestado"], recebido_em, recebido_por),
        ).fetchone()
        if baixa is None:
            baixa = con.execute(
                "SELECT recebido_em FROM afastamento.baixa_fisica WHERE id_atestado = %s",
                (linha["id_atestado"],),
            ).fetchone()
        return resposta(
            t,
            payload={**evento, "data_hora": baixa["recebido_em"].isoformat()},
            eventos=[("atestado.baixa_registrada", evento)],
        )
