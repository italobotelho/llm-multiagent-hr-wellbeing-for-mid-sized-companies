"""Histórico do A0 para as telas não começarem vazias (seção 7.1, última linha).

Gera ~30 casos em estados variados (5 em EM_VALIDACAO_RH, 3 ESCALADO), as transições, o
tráfego com os agentes (tarefa_agente), conversas do chat, anexos fictícios (SVG), a caixa de
mensagens do RH, ~200 entregas e alguns registros de acesso. Grava em memória no Gerador.
"""

from __future__ import annotations

import hashlib
import os
import uuid
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from .util import br

if TYPE_CHECKING:
    from .gerador import Gerador

ESTADOS_ATESTADO = {"EM_VALIDACAO_RH", "ESCALADO", "VALIDADO", "EM_ACOMPANHAMENTO", "ENCERRADO", "NOVO"}

TEXTO_DIVERGENCIA = {
    "PROFISSIONAL_FORA_DA_LISTA": "O profissional não está na lista de referência do RH.",
    "CLINICA_DESCONHECIDA": "A clínica não está na lista de referência do RH.",
    "NOME_DIFERENTE": "O nome no documento é diferente do nome do colaborador.",
    "VALOR_CONFIRMADO_DIFERE": "O funcionário confirmou um número de dias diferente do lido no documento.",
    "BAIXA_CONFIANCA_CORRIGIDA": "A data de início foi lida com baixa confiança e corrigida pelo funcionário.",
}


def svg_atestado(nome: str, inicio: str, dias: int, profissional: str, clinica: str, numero: int) -> bytes:
    """Imagem fictícia de atestado (sem doença, sem CID) para o anexo dos casos do histórico."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 600 800">
<rect width="600" height="800" fill="#fffef8"/><rect x="20" y="20" width="560" height="760" fill="none" stroke="#94a3b8" stroke-width="2"/>
<text x="300" y="80" font-family="serif" font-size="22" text-anchor="middle" fill="#0f172a">{clinica}</text>
<text x="300" y="140" font-family="serif" font-size="34" font-weight="bold" text-anchor="middle" fill="#0f172a">ATESTADO</text>
<text x="60" y="230" font-family="serif" font-size="20" fill="#0f172a">Atesto que {nome}</text>
<text x="60" y="270" font-family="serif" font-size="20" fill="#0f172a">esteve sob meus cuidados e necessita de {dias} dia(s)</text>
<text x="60" y="310" font-family="serif" font-size="20" fill="#0f172a">de afastamento a partir de {inicio}.</text>
<text x="60" y="600" font-family="serif" font-size="18" fill="#0f172a">{profissional}</text>
<line x1="60" y1="570" x2="400" y2="570" stroke="#0f172a"/>
<text x="300" y="740" font-family="sans-serif" font-size="14" text-anchor="middle" fill="#dc2626">DOCUMENTO FICTÍCIO — SinergIA (demonstração) — nº {numero}</text>
</svg>""".encode()


class HistoricoA0:
    def __init__(self, g: Gerador, pasta_arquivos: str | None):
        self.g = g
        self.pasta = pasta_arquivos if pasta_arquivos and os.access(pasta_arquivos, os.W_OK) else None
        self.rng = g.rng

    def uid(self) -> str:
        return str(uuid.UUID(int=self.rng.getrandbits(128), version=4))

    # ------------------------------------------------------------------ envelopes
    def tarefa(
        self,
        caso: dict,
        acao: str,
        destino: str,
        quando: datetime,
        payload: dict,
        *,
        estado=None,
        eventos=(),
        saidas=(),
        status="OK",
        resultado_payload=None,
        modo="SINCRONO",
    ) -> dict:
        g = self.g
        id_t, id_r = self.uid(), self.uid()
        corr = {"id_caso": caso["id_caso"], "thread_id": caso.get("_thread"), "id_tarefa": id_t}
        tarefa = {
            "protocolo": "sinergia/1",
            "id_mensagem": id_t,
            "tipo": "TAREFA",
            "acao": acao,
            "origem": "A0",
            "destino": destino,
            "correlacao": corr,
            "contexto": {
                "id_colaborador": caso["id_colaborador"],
                "perfil": "COLABORADOR",
                "canal": "portal",
                "data_hora": quando.isoformat(),
            },
            "registro_inicial": caso["registro_inicial"],
            "payload": payload,
        }
        dur = self.rng.randint(80, 1800) if modo == "SINCRONO" else self.rng.randint(20000, 300000)
        resposta = quando + timedelta(milliseconds=dur)
        resultado = {
            "protocolo": "sinergia/1",
            "id_mensagem": id_r,
            "tipo": "RESULTADO",
            "acao": acao,
            "origem": destino,
            "destino": "A0",
            "correlacao": corr,
            "em_resposta_a": id_t,
            "status": status,
            "estado_proposto": estado,
            "saidas": list(saidas),
            "eventos": list(eventos),
            "payload": resultado_payload or {},
            "decisao": {
                "motivo": "Resposta do agente simulado (histórico de demonstração)",
                "usou_llm": False,
                "confianca": 1.0,
                "modelo": None,
            },
        }
        g.add(
            "orquestracao.tarefa_agente",
            id_tarefa_agente=g.novo_id("tarefa"),
            id_mensagem=id_t,
            acao=acao,
            destino=destino,
            id_caso=caso["id_caso"],
            thread_id=caso.get("_thread"),
            modo=modo,
            status="RESPONDIDA",
            tarefa=tarefa,
            resultado=resultado,
            enviada_em=quando,
            respondida_em=resposta,
            duracao_ms=dur,
            erro=None,
            aplicada_em=resposta,
            expira_em=None,
        )
        return resultado

    def saida(self, titulo: str, texto: str, idc: int, tipo="mensagem") -> dict:
        return {
            "tipo": tipo,
            "para": {"perfil": "COLABORADOR", "id_colaborador": idc},
            "nivel_detalhe": "individual",
            "titulo": titulo,
            "texto": texto,
            "fontes": [],
            "canais_sugeridos": ["painel", "email"],
            "agendar_para": None,
            "sensivel": False,
        }

    def entregar(
        self, caso: dict, saida: dict, quando: datetime, origem: str, autor: str, obrigatoria=False
    ) -> None:
        g = self.g
        idc = saida["para"]["id_colaborador"]
        c = g.colab[idc]
        lida = self.rng.random() < 0.6
        g.add(
            "orquestracao.entrega",
            id_entrega=g.novo_id("entrega"),
            destinatario=idc,
            canal="PAINEL",
            tipo=saida["tipo"],
            titulo=saida["titulo"],
            texto=saida["texto"],
            status="LIDA" if lida else "ENTREGUE",
            motivo_espera=None,
            tentativas=1,
            agendar_para=quando,
            enviada_em=quando,
            entregue_em=quando,
            lida_em=quando + timedelta(hours=2) if lida else None,
            id_saida_origem=origem,
            id_caso=caso["id_caso"] if caso else None,
            obrigatoria=obrigatoria,
            sensivel=False,
            autor=autor,
            erro=None,
            criada_em=quando,
        )
        if c["preferencia_aviso"] == "PAINEL_EMAIL" and c["email_confirmado_em"]:
            st = self.rng.choices(["ENVIADA", "LIDA", "ERRO"], [0.6, 0.35, 0.05])[0]
            g.add(
                "orquestracao.entrega",
                id_entrega=g.novo_id("entrega"),
                destinatario=idc,
                canal="EMAIL",
                tipo=saida["tipo"],
                titulo=saida["titulo"],
                texto=saida["texto"],
                status=st,
                motivo_espera=None,
                tentativas=3 if st == "ERRO" else 1,
                agendar_para=quando,
                enviada_em=None if st == "ERRO" else quando,
                entregue_em=None,
                lida_em=quando + timedelta(hours=5) if st == "LIDA" else None,
                id_saida_origem=origem,
                id_caso=caso["id_caso"] if caso else None,
                obrigatoria=obrigatoria,
                sensivel=False,
                autor=autor,
                erro="Tempo esgotado ao conectar no SMTP" if st == "ERRO" else None,
                criada_em=quando,
            )

    # ------------------------------------------------------------------ casos
    def gerar(self) -> None:
        from .gerador import CASOS_A0

        for idc, estado, origem, detalhe in CASOS_A0:
            self.caso(idc, estado, origem, detalhe)
        self.caixa_rh()
        self.entregas_avulsas()
        self.acessos()

    def caso(self, idc: int, estado: str, origem: str, detalhe: str) -> None:
        g, r = self.g, self.rng
        R, agora = g.R, g.agora
        c = g.colab[idc]
        id_caso = g.novo_id("caso")
        # Quando o caso foi aberto
        recuo_h = {
            "EM_VALIDACAO_RH": r.randint(20, 80),
            "NOVO": 2 if detalhe == "pediu_foto" else 50,
            "RECEBIDO": 1 if detalhe == "recente" else 30,
            "VALIDADO": 1,
            "EM_ACOMPANHAMENTO": r.randint(30, 120),
            "ENCERRADO": r.randint(300, 450),
            "ESCALADO": 100,
        }[estado]
        aberto = agora - timedelta(hours=recuo_h, minutes=r.randint(0, 59))
        tipo = "ATESTADO_MEDICO" if r.random() < 0.8 else "ATESTADO_ODONTOLOGICO"
        atestado = None
        if detalhe == "divergencia_ponto":  # usa o atestado plantado do A3.1
            ida = g.plantado["A3.1"][[21, 22, 23].index(idc)]
            atestado = next(a for a in g.t["afastamento.atestado"] if a["id_atestado"] == ida)
            aberto = datetime.combine(
                atestado["data_emissao"], datetime.min.time(), tzinfo=agora.tzinfo
            ) + timedelta(hours=10)
            tipo = atestado["tipo"]
        inicio_doc = aberto.date() - timedelta(days=r.randint(0, 1))
        dias = r.choice([1, 2, 3])
        if estado == "EM_ACOMPANHAMENTO":
            dias = (R - inicio_doc).days + r.randint(1, 5)
        if estado == "ENCERRADO" and detalhe == "retorno":
            dias = r.randint(2, 6)
        situacao = {
            "EM_VALIDACAO_RH": "EM_VALIDACAO_RH",
            "VALIDADO": "VALIDADO_AUTOMATICO",
            "EM_ACOMPANHAMENTO": "VALIDADO_AUTOMATICO",
            "ESCALADO": "VALIDADO_AUTOMATICO",
        }.get(estado)
        if detalhe == "rejeitado":
            situacao = "REJEITADO"
        elif detalhe == "correcao_pedida":
            situacao = "CORRECAO_PEDIDA"
        elif estado == "ENCERRADO":
            situacao = r.choice(["VALIDADO_AUTOMATICO", "VALIDADO_RH"])
        if detalhe == "sem_conferencia":
            situacao = None
        if estado in ("RECEBIDO",) or detalhe in ("pediu_foto", "sem_conferencia"):
            situacao = None
        precisa_atestado = situacao is not None and atestado is None
        fora = detalhe in ("PROFISSIONAL_FORA_DA_LISTA",) or detalhe in ("rejeitado", "correcao_pedida")
        if precisa_atestado:
            atestado = g.novo_atestado(
                idc,
                tipo,
                inicio_doc,
                dias,
                situacao=situacao,
                origem=origem,
                fora=fora,
                clinica_fora=detalhe == "CLINICA_DESCONHECIDA",
                emissao=inicio_doc,
                baixa=False if situacao == "EM_VALIDACAO_RH" else None,
            )
        if atestado:
            atestado["id_caso_a0"] = id_caso
        prof = (
            atestado["_prof"]
            if atestado
            else {
                "nome": "Dra. " + g.fake.first_name_female() + " " + g.fake.last_name(),
                "conselho": "CRM",
                "numero": str(r.randint(20000, 199999)),
                "uf": "SP",
            }
        )
        clinica = atestado["clinica_texto"] if atestado else g._clinica(tipo)
        a_inicio = atestado["inicio"] if atestado else inicio_doc
        a_dias = atestado["dias"] if atestado else dias
        dados = {
            "tipo": tipo,
            "nome_no_documento": c["nome"],
            "inicio": a_inicio.isoformat(),
            "fim": (a_inicio + timedelta(days=a_dias - 1)).isoformat(),
            "dias": a_dias,
            "data_emissao": a_inicio.isoformat(),
            "profissional": prof,
            "clinica": clinica,
        }
        divergencias = []
        if detalhe in TEXTO_DIVERGENCIA:
            div = {"tipo": detalhe, "descricao": TEXTO_DIVERGENCIA[detalhe]}
            if detalhe == "PROFISSIONAL_FORA_DA_LISTA":
                div.update(
                    campo="profissional",
                    valor_documento=f"{prof['nome']} {prof['conselho']}-{prof['uf']} {prof['numero']}",
                )
            elif detalhe == "CLINICA_DESCONHECIDA":
                div.update(campo="clinica", valor_documento=clinica)
            elif detalhe == "NOME_DIFERENTE":
                outro = c["nome"].split()[0] + " " + g.fake.last_name()
                dados["nome_no_documento"] = outro
                div.update(campo="nome", valor_documento=outro, valor_informado=c["nome"])
            elif detalhe == "VALOR_CONFIRMADO_DIFERE":
                div.update(campo="dias", valor_documento=str(a_dias + 1), valor_informado=str(a_dias))
            elif detalhe == "BAIXA_CONFIANCA_CORRIGIDA":
                errada = a_inicio - timedelta(days=10)
                div.update(
                    campo="inicio", valor_documento=errada.isoformat(), valor_informado=a_inicio.isoformat()
                )
            divergencias.append(div)
            if atestado and detalhe != "PROFISSIONAL_FORA_DA_LISTA":
                g.add(
                    "afastamento.atestado_divergencia",
                    id_divergencia=g.novo_id("div"),
                    id_atestado=atestado["id_atestado"],
                    tipo=detalhe,
                    campo=div.get("campo"),
                    valor_documento=div.get("valor_documento"),
                    valor_informado=div.get("valor_informado"),
                    resolvida_por=None,
                    resolvida_em=None,
                )
        if fora and detalhe != "PROFISSIONAL_FORA_DA_LISTA":
            divergencias.append(
                {
                    "tipo": "PROFISSIONAL_FORA_DA_LISTA",
                    "descricao": TEXTO_DIVERGENCIA["PROFISSIONAL_FORA_DA_LISTA"],
                    "campo": "profissional",
                }
            )

        thread = f"seed-caso-{id_caso}" if origem == "CHAT" else None
        id_conversa = None
        if origem == "CHAT":
            id_conversa = g.novo_id("conversa")
            g.add(
                "orquestracao.conversa",
                id_conversa=id_conversa,
                tipo="FUNCIONARIO",
                id_usuario=idc,
                thread_id=thread,
                titulo="Envio de atestado",
                ativa=False,
                criada_em=aberto,
                atualizada_em=aberto,
            )
        id_arquivo = None
        tem_doc = origem == "CHAT" and detalhe != "pediu_foto"
        if tem_doc:
            conteudo = svg_atestado(
                dados["nome_no_documento"],
                br(a_inicio),
                a_dias,
                f"{prof['nome']} — {prof['conselho']}-{prof['uf']} {prof['numero']}",
                clinica,
                id_caso,
            )
            sha = hashlib.sha256(conteudo).hexdigest()
            caminho = f"seed/atestado_caso_{id_caso}.svg"
            if self.pasta:
                os.makedirs(os.path.join(self.pasta, "seed"), exist_ok=True)
                with open(os.path.join(self.pasta, caminho), "wb") as f:
                    f.write(conteudo)
                id_arquivo = g.novo_id("arquivo")
                g.add(
                    "orquestracao.arquivo",
                    id_arquivo=id_arquivo,
                    caminho=caminho,
                    nome_original=f"atestado_{id_caso}.svg",
                    mime="image/svg+xml",
                    tamanho=len(conteudo),
                    sha256=sha,
                    enviado_por=idc,
                    enviado_em=aberto + timedelta(minutes=1),
                )
            if atestado:
                g.add(
                    "afastamento.atestado_arquivo",
                    id_atestado_arquivo=g.novo_id("at_arq"),
                    id_atestado=atestado["id_atestado"],
                    caminho=f"a1/{caminho}",
                    mime="image/svg+xml",
                    sha256=sha,
                )
        registro = {
            "canal": "portal",
            "origem": origem,
            "tipo_informado": tipo,
            "inicio_informado": a_inicio.isoformat(),
            "dias_informados": a_dias,
            "aberto_por": "colaborador",
        }
        caso = g.add(
            "orquestracao.caso",
            id_caso=id_caso,
            id_colaborador=idc,
            tipo="ATESTADO",
            origem=origem,
            estado=estado,
            registro_inicial=registro,
            dados_atestado=dados if (tem_doc or origem == "FORMULARIO") else None,
            divergencias=divergencias,
            situacao_validacao=situacao,
            id_atestado=atestado["id_atestado"] if atestado else None,
            id_arquivo=id_arquivo,
            id_conversa=id_conversa,
            motivo_decisao_rh="Profissional não identificado no conselho"
            if detalhe == "rejeitado"
            else (
                "Envie a foto do atestado inteiro, com a assinatura" if detalhe == "correcao_pedida" else None
            ),
            aberto_em=aberto,
            atualizado_em=aberto,
            encerrado_em=None,
        )
        caso["_thread"] = thread
        self.percorrer(caso, c, estado, origem, detalhe, aberto, atestado, dados, divergencias)
        if id_conversa:
            self.conversa(caso, c, estado, detalhe, aberto, dados, id_conversa, id_arquivo)

    def percorrer(self, caso, c, estado, origem, detalhe, t, atestado, dados, divergencias) -> None:
        """Escreve as transições e o tráfego do caminho até o estado final."""
        g, r = self.g, self.rng
        idc = c["id_colaborador"]
        nome = c["nome"].split()[0]
        n_at = atestado["id_atestado"] if atestado else None

        def trans(de, para, quem, motivo, usou_llm=False):
            nonlocal t
            t = t + timedelta(minutes=r.randint(1, 4))
            g.add(
                "orquestracao.caso_transicao",
                id_transicao=g.novo_id("transicao"),
                id_caso=caso["id_caso"],
                de=de,
                para=para,
                quem_moveu=quem,
                motivo=motivo,
                usou_llm=usou_llm,
                aceita=True,
                ocorrido_em=t,
            )
            caso["atualizado_em"] = t
            if para == "ENCERRADO":
                caso["encerrado_em"] = t

        def registrado(situacao_final):
            nonlocal t
            s = self.saida(
                f"Recebemos seu atestado nº {n_at}",
                f"Olá, {nome}! Recebemos seu atestado nº {n_at}. Entregue o original ao RH até "
                f"{br(atestado['prazo_entrega_original'])}.",
                idc,
            )
            res = self.tarefa(
                caso,
                "a3.abrir_acompanhamento",
                "A3",
                t + timedelta(seconds=5),
                {
                    "id_caso": caso["id_caso"],
                    "id_atestado": n_at,
                    "origem": origem,
                    "situacao_validacao": situacao_final,
                    "periodo": {"inicio": dados["inicio"], "fim": dados["fim"]},
                },
                saidas=[s],
                resultado_payload={
                    "prazos": {"entrega_original": atestado["prazo_entrega_original"].isoformat()}
                },
            )
            self.entregar(
                caso, s, t + timedelta(seconds=6), f"{res['id_mensagem']}:0", "A3", obrigatoria=True
            )

        trans(None, "NOVO", "A0", "Caso aberto pelo " + ("chat" if origem == "CHAT" else "formulário"))
        if detalhe == "pediu_foto":
            self.tarefa(
                caso,
                "a1.conversar",
                "A1",
                t,
                {"texto": "Preciso enviar um atestado", "historico_resumo": ""},
                estado="NOVO",
                resultado_payload={"faltando": ["foto"]},
                saidas=[self.saida("Envie a foto", "Pode me mandar uma foto do atestado?", idc)],
            )
            return
        if origem == "CHAT":
            self.tarefa(
                caso,
                "a1.processar_documento",
                "A1",
                t,
                {"arquivo": {"url": "(link temporário)", "mime": "image/svg+xml"}},
                estado="RECEBIDO",
                status="PRECISA_HUMANO",
                resultado_payload={"atestado_extraido": dados, "divergencias": []},
            )
            trans("NOVO", "RECEBIDO", "A1", "Documento lido; aguardando a conferência do funcionário")
            if estado == "RECEBIDO":
                return
            if detalhe == "sem_conferencia":
                trans("RECEBIDO", "ESCALADO", "AGENDADOR", "Sem conferência em 72 h")
                return
        acao = "a1.confirmar" if origem == "CHAT" else "a1.registrar_formulario"
        de = "RECEBIDO" if origem == "CHAT" else "NOVO"
        com_div = bool(divergencias)
        sit = "EM_VALIDACAO_RH" if com_div else "VALIDADO_AUTOMATICO"
        eventos = [{"tipo": "atestado.registrado", "dados": {"id_atestado": n_at}}]
        if com_div:
            eventos.append({"tipo": "atestado.em_validacao_rh", "dados": {"id_atestado": n_at}})
        self.tarefa(
            caso,
            acao,
            "A1",
            t,
            {"atestado_confirmado": dados},
            estado="EM_VALIDACAO_RH" if com_div else "VALIDADO",
            eventos=eventos,
            resultado_payload={"id_atestado": n_at, "situacao_validacao": sit, "divergencias": divergencias},
        )
        if com_div:
            trans(de, "EM_VALIDACAO_RH", "A1", "Atestado com divergência: vai para a validação do RH")
            registrado(sit)
            s = self.saida(
                "Seu atestado está em análise",
                f"{nome}, seu atestado nº {n_at} está em análise pelo RH.",
                idc,
            )
            res = self.tarefa(
                caso,
                "a3.avisar_evento",
                "A3",
                t + timedelta(seconds=8),
                {"tipo": "em_analise", "id_caso": caso["id_caso"], "id_atestado": n_at},
                saidas=[s],
            )
            self.entregar(caso, s, t + timedelta(seconds=9), f"{res['id_mensagem']}:0", "A3")
            if estado == "EM_VALIDACAO_RH":
                return
            decisao = {"rejeitado": "rejeitar", "correcao_pedida": "pedir_correcao"}[detalhe]
            t = t + timedelta(hours=r.randint(3, 20))
            para = "ENCERRADO" if decisao == "rejeitar" else "NOVO"
            self.tarefa(
                caso,
                "a1.aplicar_decisao_rh",
                "A1",
                t,
                {"id_atestado": n_at, "decisao": decisao, "motivo": caso["motivo_decisao_rh"]},
                estado=para,
                eventos=[{"tipo": "atestado.decisao_rh", "dados": {"decisao": decisao}}],
            )
            trans(
                "EM_VALIDACAO_RH",
                para,
                "A1",
                "RH " + ("rejeitou" if decisao == "rejeitar" else "pediu correção"),
            )
            titulo = "Atestado rejeitado" if decisao == "rejeitar" else "Correção pedida no atestado"
            s = self.saida(
                titulo, f"{nome}, {titulo.lower()} nº {n_at}. Motivo: {caso['motivo_decisao_rh']}.", idc
            )
            res = self.tarefa(
                caso,
                "a3.avisar_evento",
                "A3",
                t + timedelta(seconds=4),
                {
                    "tipo": decisao,
                    "id_caso": caso["id_caso"],
                    "id_atestado": n_at,
                    "motivo": caso["motivo_decisao_rh"],
                },
                saidas=[s],
            )
            self.entregar(caso, s, t + timedelta(seconds=5), f"{res['id_mensagem']}:0", "A3")
            return
        trans(de, "VALIDADO", "A1", "Conferido sem divergência")
        registrado(sit)
        if estado == "VALIDADO":
            return
        ponto = detalhe == "divergencia_ponto"
        self.tarefa(
            caso,
            "a3.verificar_caso",
            "A3",
            t + timedelta(seconds=10),
            {
                "id_caso": caso["id_caso"],
                "id_colaborador": idc,
                "periodo": {"inicio": dados["inicio"], "fim": dados["fim"]},
            },
            estado="DIVERGENCIA" if ponto else "SEM_PENDENCIAS",
            resultado_payload={"alertas": [{"codigo": "A3.1"}] if ponto else []},
        )
        if ponto:
            trans("VALIDADO", "DIVERGENCIA", "A3", "Ponto marcado durante o período do atestado")
            trans("DIVERGENCIA", "ESCALADO", "A0", "Regra de reserva: ponto no período sempre vai ao RH")
            g.add(
                "orquestracao.decisao",
                id_decisao=g.novo_id("decisao"),
                id_caso=caso["id_caso"],
                tipo="divergencia_ponto",
                entrada={"marcacoes": 3, "dias_atestado": dados["dias"]},
                resultado="ESCALAR",
                justificativa="Ponto registrado em todos os dias do atestado; o RH precisa conferir.",
                modelo=None,
                usou_llm=False,
                criado_em=t,
            )
            return
        trans("VALIDADO", "SEM_PENDENCIAS", "A3", "Ponto sem marcações no período")
        trans("SEM_PENDENCIAS", "EM_ACOMPANHAMENTO", "A0", "Regra: acompanhar até o retorno")
        if estado == "ENCERRADO":
            fim = datetime.fromisoformat(dados["fim"]).replace(tzinfo=g.agora.tzinfo) + timedelta(
                days=1, hours=7
            )
            t = fim
            trans("EM_ACOMPANHAMENTO", "ENCERRADO", "AGENDADOR", "Retorno do afastamento")

    def conversa(self, caso, c, estado, detalhe, t, dados, id_conversa, id_arquivo) -> None:
        g = self.g
        nome = c["nome"].split()[0]

        def msg(autor, conteudo, tipo="TEXTO", dados_msg=None):
            nonlocal t
            t = t + timedelta(seconds=40)
            g.add(
                "orquestracao.mensagem",
                id_mensagem=g.novo_id("mensagem"),
                id_conversa=id_conversa,
                autor=autor,
                tipo=tipo,
                conteudo=conteudo,
                dados=dados_msg,
                rastro=None,
                id_caso=caso["id_caso"],
                criada_em=t,
            )

        msg("PESSOA", "Oi, preciso enviar meu atestado")
        msg("A1", f"Olá, {nome}! Pode me mandar uma foto do atestado?")
        if detalhe == "pediu_foto":
            return
        msg("PESSOA", "atestado.jpg", "ANEXO", {"id_arquivo": id_arquivo})
        msg(
            "A1",
            "Li estes dados no documento. Está tudo certo?",
            "CAMPOS",
            {
                "campos": {
                    "inicio": dados["inicio"],
                    "dias": dados["dias"],
                    "profissional": dados["profissional"]["nome"],
                    "clinica": dados["clinica"],
                }
            },
        )
        if estado == "RECEBIDO" or detalhe == "sem_conferencia":
            return
        msg("PESSOA", "Confirmo")
        if caso["divergencias"]:
            msg(
                "A1",
                "Obrigado! Seu atestado foi registrado e o RH vai conferir um detalhe. Você recebe um aviso quando terminar.",
            )
        else:
            msg("A1", f"Pronto, {nome}! Atestado nº {caso['id_atestado']} registrado.")
        msg("A0", "Posso ajudar em mais alguma coisa?", "BOTOES", {"menu": True})

    # ------------------------------------------------------------------ caixa do RH
    def caixa_rh(self) -> None:
        g, r = self.g, self.rng
        agora = g.agora
        esp = g.usuario_especial
        conversas = [
            (
                131,
                "Preciso de ajuda",
                "ALTA",
                "ABERTA",
                "SENSIVEL",
                False,
                [
                    (
                        False,
                        'Mensagem recebida no chat do SinergIA: "não aguento mais a pressão no setor, ando muito mal". '
                        "O SinergIA respondeu com a mensagem de acolhimento e abriu esta conversa.",
                    )
                ],
            ),
            (
                132,
                "Dúvida sobre o holerite de outubro",
                "NORMAL",
                "ABERTA",
                "PESSOA",
                False,
                [
                    (
                        False,
                        "Bom dia, o desconto do vale-transporte veio diferente no holerite. Podem verificar?",
                    )
                ],
            ),
            (
                133,
                "Holerite com horas extras",
                "NORMAL",
                "RESPONDIDA",
                "PESSOA",
                True,
                [
                    (False, "As horas extras de sábado não apareceram no holerite."),
                    (True, "Olá! Elas entram na folha do próximo mês, porque o fechamento foi dia 20."),
                ],
            ),
            (
                134,
                "Banco de horas",
                "NORMAL",
                "FECHADA",
                "PESSOA",
                True,
                [
                    (False, "Quantas horas tenho no banco?"),
                    (True, "Você tem 12 horas positivas. Qualquer dúvida, é só chamar."),
                ],
            ),
            (
                esp["gestor"],
                "Escala de férias da equipe",
                "NORMAL",
                "ABERTA",
                "PESSOA",
                False,
                [(False, "Preciso conferir quem está de férias em dezembro na Montagem e Pintura.")],
            ),
            (
                esp["tst"],
                "Solicitações de EPI paradas",
                "NORMAL",
                "RESPONDIDA",
                "PESSOA",
                True,
                [
                    (
                        False,
                        "Há solicitações de luva abertas há dois dias. O almoxarifado já recebeu o lote?",
                    ),
                    (True, "Recebemos ontem; a entrega sai hoje à tarde."),
                ],
            ),
            (
                esp["auditor"],
                "Relatório de absenteísmo do trimestre",
                "NORMAL",
                "ABERTA",
                "PESSOA",
                True,
                [(False, "Podem me enviar o consolidado do absenteísmo por área do último trimestre?")],
            ),
            (
                135,
                "Correção de dados cadastrais",
                "NORMAL",
                "ABERTA",
                "PESSOA",
                False,
                [(False, "Meu cargo está errado na ficha do SinergIA. Podem corrigir?")],
            ),
            (
                136,
                "Plano de saúde para dependente",
                "NORMAL",
                "FECHADA",
                "PESSOA",
                True,
                [
                    (False, "Como incluo meu filho no plano?"),
                    (True, "Traga a certidão de nascimento ao RH; a inclusão é imediata."),
                ],
            ),
            (
                137,
                "Documento pendente",
                "NORMAL",
                "ABERTA",
                "RH",
                True,
                [
                    (
                        True,
                        "Olá! Falta a cópia do comprovante de endereço atualizado. Pode enviar esta semana?",
                    )
                ],
            ),
        ]
        for k, (id_usuario, assunto, prio, status, origem, lida_rh, msgs) in enumerate(conversas):
            idch = g.novo_id("conversa_humana")
            t = agora - timedelta(hours=[3, 20, 50, 200, 6, 30, 70, 10, 300, 26][k])
            g.add(
                "orquestracao.conversa_humana",
                id_conversa_humana=idch,
                id_solicitante=id_usuario,
                assunto=assunto,
                prioridade=prio,
                status=status,
                origem=origem,
                id_caso=None,
                lida_rh=lida_rh,
                lida_solicitante=not (msgs[-1][0] and status != "FECHADA"),
                criada_em=t,
                atualizada_em=t + timedelta(hours=len(msgs)),
            )
            for do_rh, texto in msgs:
                autor = esp["rh"] if do_rh else (None if origem == "SENSIVEL" else id_usuario)
                g.add(
                    "orquestracao.mensagem_humana",
                    id_mensagem_humana=g.novo_id("msg_humana"),
                    id_conversa_humana=idch,
                    id_autor=autor,
                    do_rh=do_rh,
                    texto=texto,
                    criada_em=t,
                )
                t += timedelta(hours=1)
            if msgs[-1][0] and id_usuario <= 400:
                s = self.saida(
                    "Nova mensagem do RH", f'Você tem uma nova mensagem do RH: "{assunto}".', id_usuario
                )
                self.entregar(None, s, t, f"seed-rh-{idch}", "A3")
        _ = r

    def entregas_avulsas(self) -> None:
        g, r = self.g, self.rng
        agora = g.agora
        tipos = [
            ("aviso", "Seu exame periódico vence em breve", "Agende seu exame periódico no SESMT."),
            ("aviso", "Hora de trocar o protetor auricular", "Retire um novo protetor no almoxarifado."),
            ("lembrete", "Hora da pausa", "Que tal alongar braços e costas por 5 minutos?"),
            (
                "aviso",
                "Campanha de vacinação",
                "A vacinação contra a gripe acontece no ambulatório nesta semana.",
            ),
        ]
        candidatos = [c for c in g.ativos if c["id_colaborador"] > 140]
        for k in range(125):
            c = r.choice(candidatos)
            tipo, titulo, texto = r.choice(tipos)
            quando = agora - timedelta(hours=r.randint(1, 400))
            status = r.choices(["LIDA", "ENTREGUE", "ENFILEIRADA"], [0.5, 0.38, 0.12])[0]
            espera = (
                "Fora da jornada: entrega no início do próximo turno" if status == "ENFILEIRADA" else None
            )
            agendar = agora + timedelta(hours=r.randint(1, 10)) if status == "ENFILEIRADA" else quando
            g.add(
                "orquestracao.entrega",
                id_entrega=g.novo_id("entrega"),
                destinatario=c["id_colaborador"],
                canal="PAINEL",
                tipo=tipo,
                titulo=titulo,
                texto=texto,
                status=status,
                motivo_espera=espera,
                tentativas=0 if status == "ENFILEIRADA" else 1,
                agendar_para=agendar,
                enviada_em=None if status == "ENFILEIRADA" else quando,
                entregue_em=None if status == "ENFILEIRADA" else quando,
                lida_em=quando + timedelta(hours=1) if status == "LIDA" else None,
                id_saida_origem=f"seed-avulsa-{k}",
                id_caso=None,
                obrigatoria=False,
                sensivel=False,
                autor="A2" if tipo == "lembrete" else "A3",
                erro=None,
                criada_em=quando,
            )
        # Boas-vindas para o funcionário do roteiro (aparece em "avisos recentes").
        s = self.saida(
            "Bem-vindo ao SinergIA",
            "Aqui você registra ausências, tira dúvidas e recebe avisos. Bom trabalho!",
            2,
            "aviso",
        )
        self.entregar(None, s, agora - timedelta(days=3), "seed-boas-vindas-2", "A0")

    def acessos(self) -> None:
        g, r = self.g, self.rng
        agora = g.agora
        esp = g.usuario_especial
        for k in range(30):
            quem = r.choice(["admin", "rh", "rh", "gestor", "tst"])
            g.add(
                "orquestracao.log_acesso",
                id_log=g.novo_id("log"),
                id_usuario=esp[quem],
                login=quem,
                evento="LOGIN_OK",
                detalhe=None,
                ip="172.20.0.1",
                ocorrido_em=agora - timedelta(hours=k * 7 + r.randint(0, 5)),
            )
        g.add(
            "orquestracao.log_acesso",
            id_log=g.novo_id("log"),
            id_usuario=None,
            login="10999",
            evento="LOGIN_FALHA",
            detalhe={"motivo": "credenciais inválidas"},
            ip="172.20.0.1",
            ocorrido_em=agora - timedelta(hours=30),
        )
