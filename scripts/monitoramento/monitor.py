"""Consultas de observação do SinergIA 2. Execute a partir da raiz do projeto."""

import argparse
import csv
import json
import re
import subprocess
import sys
import time
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

TRAFEGO = """
SELECT t.id_tarefa_agente, t.id_mensagem, t.acao, t.destino AS agente, t.id_caso,
       c.estado, t.status, t.modo, t.enviada_em, t.respondida_em, t.aplicada_em, t.expira_em, t.duracao_ms,
       jsonb_build_object('tipo', 'TAREFA', 'id_mensagem', t.id_mensagem, 'acao', t.acao,
                          'origem', 'A0', 'destino', t.destino, 'id_caso', t.id_caso) AS tarefa,
       CASE WHEN t.resultado IS NOT NULL THEN jsonb_strip_nulls(jsonb_build_object(
           'tipo', 'RESULTADO',
           'id_mensagem', CASE WHEN t.resultado->>'id_mensagem' ~
               '^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$' THEN t.resultado->>'id_mensagem' END,
           'em_resposta_a', t.id_mensagem,
           'status', CASE WHEN t.resultado->>'status' IN ('OK','PRECISA_HUMANO','ERRO') THEN t.resultado->>'status' END,
           'estado_proposto', CASE WHEN t.resultado->>'estado_proposto' IN
               ('NOVO','RECEBIDO','VALIDADO','EM_VALIDACAO_RH','SEM_PENDENCIAS','DIVERGENCIA',
                'ESCALADO','EM_ACOMPANHAMENTO','ENCERRADO') THEN t.resultado->>'estado_proposto' END,
           'eventos', (SELECT COALESCE(jsonb_agg(evento->>'tipo'),'[]'::jsonb)
               FROM jsonb_array_elements(CASE WHEN jsonb_typeof(t.resultado->'eventos') = 'array'
                     THEN t.resultado->'eventos' ELSE '[]'::jsonb END) AS e(evento)
               WHERE evento->>'tipo' IN ('atestado.registrado','atestado.em_validacao_rh',
                   'atestado.decisao_rh','atestado.invalido','atestado.baixa_registrada','solicitacao_epi.aberta',
                   'prazo_legal','alerta.sem_resposta','mensagem_rh.nova'))))
       END AS resultado
FROM orquestracao.tarefa_agente t
LEFT JOIN orquestracao.caso c ON c.id_caso = t.id_caso
"""
CASOS = """
SELECT tr.id_transicao, tr.id_caso, tr.de, tr.para, tr.quem_moveu AS agente,
       tr.aceita, tr.usou_llm, tr.ocorrido_em, c.estado
FROM orquestracao.caso_transicao tr JOIN orquestracao.caso c USING (id_caso)
"""
AGENTES = """
SELECT agente, situacao AS status, online, ultimo_sinal, modo, esquema
FROM configuracao.vw_agente
"""
CONVERSAS = """
SELECT m.id_mensagem, m.id_conversa, m.id_caso, m.tipo, m.autor, m.criada_em, c.tipo AS tipo_conversa,
       c.ativa, c.atualizada_em,
       CASE WHEN m.rastro #>> '{rota,como}' IN
         ('anexo','botao','palavra','llm','menu','llm_indisponivel','confirmacao')
         THEN m.rastro #>> '{rota,como}' END AS como
FROM orquestracao.mensagem m JOIN orquestracao.conversa c USING (id_conversa)
"""
HUMANAS = """
SELECT m.id_mensagem_humana, m.id_conversa_humana, c.id_caso, c.status,
       c.prioridade, m.do_rh, m.criada_em
FROM orquestracao.mensagem_humana m JOIN orquestracao.conversa_humana c USING (id_conversa_humana)
"""
ENTREGAS = """
SELECT id_entrega, id_caso, canal, tipo, status, tentativas, obrigatoria, sensivel,
       criada_em, agendar_para, enviada_em, entregue_em, lida_em
FROM orquestracao.entrega
"""
DECISOES = """
SELECT id_decisao, id_caso, tipo, usou_llm, criado_em
FROM orquestracao.decisao
"""
CHECKPOINTS = """
SELECT c.id_conversa, p.checkpoint_id, p.parent_checkpoint_id,
       CASE WHEN p.metadata->>'source' IN ('input','loop','update','fork') THEN p.metadata->>'source' END AS fonte,
       CASE WHEN p.metadata->>'step' ~ '^-?[0-9]{1,10}$' THEN (p.metadata->>'step')::bigint END AS passo
FROM langgraph.checkpoints p JOIN orquestracao.conversa c ON p.thread_id = c.thread_id
WHERE p.checkpoint_ns = ''
"""
# SQL, ordenação da janela, identificador e filtros permitidos, todos fixos no código.
CONSULTAS = {
    "trafego": (
        TRAFEGO,
        "id_tarefa_agente DESC",
        "id_tarefa_agente",
        ("agente", "acao", "estado", "status", "id_caso", "id_mensagem"),
    ),
    "casos": (CASOS, "id_transicao DESC", "id_transicao", ("agente", "estado", "id_caso")),
    "agentes": (AGENTES, "agente", "agente", ("agente", "status")),
    "conversas": (CONVERSAS, "id_mensagem DESC", "id_mensagem", ("id_conversa", "id_caso")),
    "humanas": (HUMANAS, "id_mensagem_humana DESC", "id_mensagem_humana", ("id_conversa_humana", "id_caso")),
    "entregas": (ENTREGAS, "id_entrega DESC", "id_entrega", ("id_caso", "status")),
    "decisoes": (DECISOES, "id_decisao DESC", "id_decisao", ("id_caso",)),
    "checkpoints": (CHECKPOINTS, "checkpoint_id DESC", "checkpoint_id", ("id_conversa",)),
}
LLM = re.compile(
    r"^(?P<quando>\S+) .*?\bLLM (?P<funcao>classificar_assunto|classificar_intencao_rh|decidir_excecao) "
    r"modelo=(?:\S+) falso=(?P<falso>True|False) tokens=(?P<tokens>None|\d+) "
    r"latencia=(?P<latencia_ms>\d+)ms erro=(?P<erro>.*)$"
)


def conectar():
    con = psycopg.connect(
        autocommit=True,
        connect_timeout=5,
        row_factory=dict_row,
        options="-c default_transaction_read_only=on -c statement_timeout=5000",
    )
    try:
        papel = con.execute("SELECT rolsuper FROM pg_roles WHERE rolname = current_user").fetchone()
        if papel["rolsuper"]:
            raise ValueError("use uma conta de leitura com privilégios delimitados")
    except BaseException:
        con.close()
        raise
    return con


def consultar(con, fonte, filtros, limite):
    sql, ordem, _, campos = CONSULTAS[fonte]
    where, valores = [], []
    for campo in campos:
        valor = filtros.get(campo)
        if valor is None:
            continue
        if campo == "id_mensagem":
            where.append("(id_mensagem = %s OR resultado->>'id_mensagem' = %s)")
            valores.extend((valor, str(valor)))
        else:
            where.append(f"{campo} = %s")
            valores.append(valor)
    predicado = " WHERE " + " AND ".join(where) if where else ""
    janela = " LIMIT %s" if limite is not None else ""
    if janela:
        valores.append(limite)
    return con.execute(
        f"SELECT * FROM ({sql}) AS dados{predicado} ORDER BY {ordem}{janela}", valores
    ).fetchall()


def historico(con, caso):
    with con.transaction():
        con.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        dados = con.execute(
            """
            SELECT id_caso, id_atestado, id_conversa, origem, estado, situacao_validacao,
                   aberto_em, atualizado_em, encerrado_em FROM orquestracao.caso WHERE id_caso = %s
        """,
            (caso,),
        ).fetchone()
        if not dados:
            raise ValueError("caso não encontrado")
        registro = {"caso": dados}
        for fonte in ("casos", "trafego", "entregas", "conversas", "humanas", "decisoes"):
            registro[fonte] = consultar(con, fonte, {"id_caso": caso}, None)[::-1]
        if dados["id_conversa"]:
            filtro = {"id_conversa": dados["id_conversa"]}
            registro["conversa_associada"] = consultar(con, "conversas", filtro, None)[::-1]
            registro["checkpoints"] = consultar(con, "checkpoints", filtro, None)[::-1]
        cronologia = []
        for fonte, id_campo, instantes in (
            ("casos", "id_transicao", ("ocorrido_em",)),
            ("trafego", "id_mensagem", ("enviada_em", "respondida_em", "aplicada_em")),
            ("entregas", "id_entrega", ("criada_em", "enviada_em", "entregue_em", "lida_em")),
            ("conversas", "id_mensagem", ("criada_em",)),
            ("humanas", "id_mensagem_humana", ("criada_em",)),
            ("decisoes", "id_decisao", ("criado_em",)),
        ):
            for linha in registro[fonte]:
                for instante in instantes:
                    if linha[instante]:
                        cronologia.append(
                            {
                                "quando": linha[instante],
                                "fonte": fonte,
                                "evento": instante,
                                "id": linha[id_campo],
                            }
                        )
        registro["linha_do_tempo"] = sorted(cronologia, key=lambda linha: linha["quando"])
        return registro


def emitir(linhas, formato):
    if formato == "json":
        print(json.dumps(linhas, ensure_ascii=False, indent=2, default=str))
    elif formato == "jsonl":
        for linha in linhas:
            print(json.dumps(linha, ensure_ascii=False, default=str), flush=True)
    elif linhas:
        writer = csv.DictWriter(sys.stdout, fieldnames=list(linhas[0]))
        writer.writeheader()
        for linha in linhas:
            writer.writerow(
                {
                    k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v
                    for k, v in linha.items()
                }
            )


def observar(con, args, filtros):
    fonte = args.fonte
    anterior = {}
    while True:
        linhas = consultar(con, fonte, filtros, args.limite)
        if not args.seguir:
            emitir(linhas, args.formato)
            return
        chave = CONSULTAS[fonte][2]
        emitir([linha for linha in reversed(linhas) if anterior.get(linha[chave]) != linha], "jsonl")
        anterior = {linha[chave]: linha for linha in linhas}
        time.sleep(args.intervalo)


def ler_llm(args):
    cmd = [
        "docker",
        "compose",
        "logs",
        "--no-color",
        "--no-log-prefix",
        "--timestamps",
        "--tail",
        str(args.limite),
    ]
    if args.seguir:
        cmd.append("--follow")
    with subprocess.Popen([*cmd, "a0"], stdout=subprocess.PIPE, text=True) as processo:
        try:
            encontrados = []
            for linha in processo.stdout:
                match = LLM.match(linha)
                if not match:
                    continue
                dados = match.groupdict()
                dados["erro"] = dados["erro"] != "None"
                dados["falso"] = dados["falso"] == "True"
                dados["latencia_ms"] = int(dados["latencia_ms"])
                dados["tokens"] = None if dados["tokens"] == "None" else int(dados["tokens"])
                if args.seguir:
                    emitir([dados], "jsonl")
                else:
                    encontrados.append(dados)
            if processo.wait():
                raise ValueError("consulta dos logs do A0 falhou")
            if not args.seguir:
                emitir(encontrados, args.formato)
        finally:
            if processo.poll() is None:
                processo.terminate()


def argumentos():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="fonte", required=True)
    for fonte in (*CONSULTAS, "llm"):
        cmd = sub.add_parser(fonte)
        cmd.add_argument("--limite", type=int, default=50)
        cmd.add_argument("--intervalo", type=float, default=2)
        cmd.add_argument("--seguir", action="store_true")
        cmd.add_argument("--formato", choices=["json", "jsonl", "csv"])
        campos = CONSULTAS[fonte][3] if fonte in CONSULTAS else ()
        for campo in campos:
            nome = {"id_caso": "caso", "id_conversa": "conversa", "id_mensagem": "mensagem"}.get(
                campo, campo.replace("_", "-")
            )
            tipo = UUID if campo == "id_mensagem" else int if campo.startswith("id_") else str
            cmd.add_argument(f"--{nome}", dest=campo, type=tipo)
    rastrear = sub.add_parser("historico")
    rastrear.add_argument("--caso", type=int, required=True)
    args = parser.parse_args()
    if args.fonte != "historico":
        if not 1 <= args.limite <= 1000 or not 0.25 <= args.intervalo <= 3600:
            parser.error("limite deve estar entre 1 e 1000 e intervalo entre 0,25 e 3600 s")
        if args.seguir and args.formato not in (None, "jsonl"):
            parser.error("--seguir usa JSON por linha")
        args.formato = args.formato or ("jsonl" if args.seguir else "json")
    return args


def main():
    args = argumentos()
    try:
        if args.fonte == "llm":
            ler_llm(args)
            return
        with conectar() as con:
            if args.fonte == "historico":
                print(json.dumps(historico(con, args.caso), ensure_ascii=False, indent=2, default=str))
            else:
                observar(con, args, vars(args))
    except KeyboardInterrupt:
        pass
    except (psycopg.Error, OSError, ValueError) as erro:
        detalhe = (
            str(erro)
            if isinstance(erro, ValueError)
            else (getattr(erro, "sqlstate", None) or type(erro).__name__)
        )
        raise SystemExit(f"Monitor: {detalhe}") from None


if __name__ == "__main__":
    main()
