"""Gera os dashboards para validação antes do provisionamento no Grafana ativo."""

import json
from pathlib import Path

from gerar_dashboards import DS, NO_AR, STAT, STAT_NUM, Painel, dashboard

PG = {"type": "grafana-postgresql-datasource", "uid": "postgres-sinergia"}
DESTINO = Path(__file__).parent / "candidatos"
HTTP = 'componente=~"$agente",rota!="/saude"'
REQ = "sinergia_http_requisicoes_total"
LAT = "sinergia_http_duracao_segundos"
CONTAINER = 'name=~"$container",container_label_com_docker_compose_service=~"$servico",container_label_com_docker_compose_project=~"sinergia2.*"'
AUMENTO = "[$__range]"
TAXA = "[$__rate_interval]"


def variavel(nome, consulta):
    return {
        "name": nome,
        "type": "query",
        "datasource": DS,
        "query": consulta,
        "refresh": 1,
        "multi": True,
        "includeAll": True,
        "allValue": ".*",
        "current": {"text": "All", "value": "$__all", "selected": True},
    }


def texto(paineis, titulo, mensagem):
    paineis.add(
        "text", titulo, [], 24, 3, 0, fim_da_linha=True, opcoes={"mode": "markdown", "content": mensagem}
    )


def operacional():
    p = Painel()

    def serie(titulo, expr, unidade="short", legenda="{{componente}}"):
        p.add(
            "timeseries",
            titulo,
            [(expr, legenda)],
            24,
            7,
            0,
            unidade=unidade,
            campos={"noValue": "Indisponível"},
            fim_da_linha=True,
        )

    def taxa(metrica, filtro=HTTP):
        return f"rate({metrica}{{{filtro}}}{TAXA})"

    def percentil(quantil, grupos):
        return f"histogram_quantile({quantil}, sum by ({grupos}) ({taxa(LAT + '_bucket')}))"

    p.linha("Visão geral")
    prob = 'probe_success{job="sinergia-saude",componente=~"$agente"}'
    volume = f"sum(increase({REQ}{{{HTTP}}}{AUMENTO}))"
    erro = taxa(REQ, HTTP + ',status=~"5.."')
    req = taxa(REQ)
    for i, (titulo, expr, unidade) in enumerate(
        [
            ("Agentes ativos", f"sum({prob})", "short"),
            ("Agentes indisponíveis", f"sum(1 - {prob})", "short"),
            ("Requisições no período", volume, "short"),
            ("Requisições por segundo", f"sum({req})", "reqps"),
            ("Respostas 5xx", f"(sum({erro}) or 0 * sum({req})) / sum({req})", "percentunit"),
            ("Latência P95", percentil(0.95, "le"), "s"),
        ]
    ):
        p.add(
            "stat",
            titulo,
            [(expr, "")],
            4,
            5,
            i * 4,
            unidade=unidade,
            instantaneo=True,
            opcoes=STAT_NUM,
            fim_da_linha=i == 5,
        )

    p.linha("Agentes")
    texto(
        p,
        "Implantação",
        "A0 é o orquestrador. A1 e A2 são integrações. A3 é simulado. "
        "A saúde HTTP verifica a rota /saude. Timeouts são falhas finais de despacho A0 → agente após as tentativas.",
    )
    p.add(
        "stat",
        "Saúde HTTP",
        [(prob, "{{componente}}")],
        12,
        5,
        0,
        campos=NO_AR,
        opcoes=STAT,
        instantaneo=True,
    )
    p.add(
        "stat",
        "Coleta de métricas",
        [('up{camada=~"nucleo|agente",componente=~"$agente"}', "{{componente}}")],
        12,
        5,
        12,
        campos=NO_AR,
        opcoes=STAT,
        instantaneo=True,
        fim_da_linha=True,
    )
    serie(
        "Requisições no período por código",
        f"sum by (componente,status) (increase({REQ}{{{HTTP}}}{AUMENTO}))",
        legenda="{{componente}} · {{status}}",
    )
    serie("Requisições por segundo", f"sum by (componente) ({req})", "reqps")
    serie(
        "Latência HTTP média",
        f"sum by (componente) ({taxa(LAT + '_sum')}) / sum by (componente) ({taxa(LAT + '_count')})",
        "s",
    )
    p.add(
        "timeseries",
        "Percentis HTTP",
        [
            (percentil(q, "componente, le"), "{{componente}} · " + nome)
            for q, nome in [(0.5, "P50"), (0.95, "P95"), (0.99, "P99")]
        ],
        24,
        8,
        0,
        unidade="s",
        fim_da_linha=True,
    )
    soma = f"sum by (componente) ({req})"
    serie("Taxa de HTTP 5xx", f"(sum by (componente) ({erro}) or 0 * {soma}) / {soma}", "percentunit")
    serie(
        "Requisições simultâneas", 'sum by (componente) (sinergia_http_em_andamento{componente=~"$agente"})'
    )
    serie(
        "Falhas de despacho e timeouts por segundo",
        'sum by (agente,motivo) (rate(sinergia_agente_falhas_comunicacao_total{agente=~"$agente"}[$__rate_interval]))',
        legenda="{{agente}} · {{motivo}}",
    )

    p.linha("Infraestrutura Docker")

    def cont(metrica):
        return f"container_{metrica}{{{CONTAINER}}}"

    for titulo, expr, unidade in [
        (
            "CPU · 100% equivale a um núcleo",
            f"sum by (name) (rate({cont('cpu_usage_seconds_total')}{TAXA}))",
            "percentunit",
        ),
        ("Memória em uso", f"max by (name) ({cont('memory_working_set_bytes')})", "bytes"),
        (
            "Memória · fração do limite do contêiner",
            f"max by (name) ({cont('memory_working_set_bytes')}) / (max by (name) ({cont('spec_memory_limit_bytes')}) > 0)",
            "percentunit",
        ),
        (
            "Contêiner visto nos últimos 90 segundos",
            f"time() - max by (name) ({cont('last_seen')}) < bool 90",
            "short",
        ),
        ("Tempo desde o início do contêiner", f"time() - max by (name) ({cont('start_time_seconds')})", "s"),
    ]:
        serie(titulo, expr, unidade, "{{name}}")
    for titulo, metricas, unidade in [
        (
            "Rede por contêiner",
            [("network_receive_bytes_total", "Entrada"), ("network_transmit_bytes_total", "Saída")],
            "Bps",
        ),
        (
            "Operações de disco por contêiner",
            [("fs_reads_total", "Leituras"), ("fs_writes_total", "Escritas")],
            "ops",
        ),
    ]:
        p.add(
            "timeseries",
            titulo,
            [
                (f"sum by (name) (rate({cont(metrica)}{TAXA}))", "{{name}} · " + legenda)
                for metrica, legenda in metricas
            ],
            24,
            7,
            0,
            unidade=unidade,
            fim_da_linha=True,
        )
    texto(
        p,
        "Reinicializações",
        "Contagem indisponível sem uma fonte que preserve o histórico entre recriações.",
    )

    p.linha("Recursos do servidor")
    serie(
        "CPU total",
        f'1 - avg by (instance) (rate(node_cpu_seconds_total{{mode="idle"}}{TAXA}))',
        "percentunit",
        "{{instance}}",
    )
    for titulo, expressoes in [
        (
            "Memória do servidor",
            [
                ("node_memory_MemAvailable_bytes", "Disponível"),
                ("node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes", "Em uso"),
            ],
        ),
        (
            "Disco raiz",
            [
                ('node_filesystem_avail_bytes{mountpoint="/"}', "Disponível"),
                (
                    'node_filesystem_size_bytes{mountpoint="/"} - node_filesystem_free_bytes{mountpoint="/"}',
                    "Em uso",
                ),
            ],
        ),
    ]:
        p.add("timeseries", titulo, expressoes, 24, 7, 0, unidade="bytes", fim_da_linha=True)
    serie("Carga média em 1 minuto", "node_load1", legenda="{{instance}}")
    p.add(
        "timeseries",
        "Rede do servidor",
        [
            (
                f'sum(rate(container_network_{direcao}_bytes_total{{id="/",interface!~"lo|docker.*|br-.*|veth.*"}}{TAXA}))',
                legenda,
            )
            for direcao, legenda in [("receive", "Entrada"), ("transmit", "Saída")]
        ],
        24,
        7,
        0,
        unidade="Bps",
        fim_da_linha=True,
        descricao="Interfaces da raiz do cAdvisor, excluindo loopback e interfaces Docker usuais.",
    )
    p.linha("Alertas operacionais")
    p.add(
        "table",
        "Alertas pendentes e ativos",
        [('ALERTS{alertname=~"Sinergia.*"}', "")],
        24,
        7,
        0,
        instantaneo=True,
        fim_da_linha=True,
    )
    for painel in p.paineis:
        if painel["type"] == "stat":
            for alvo in painel["targets"]:
                alvo["format"] = "time_series"
    return dashboard(
        "sinergia-operacional",
        "SINERGIA — MONITORAMENTO OPERACIONAL",
        "Saúde HTTP, métricas operacionais e infraestrutura.",
        p.paineis,
        [
            variavel("agente", 'label_values(up{camada=~"nucleo|agente"}, componente)'),
            variavel(
                "servico", "label_values(container_last_seen, container_label_com_docker_compose_service)"
            ),
            variavel("container", "label_values(container_last_seen, name)"),
        ],
    )


def painel_sql(p, titulo, consulta, tipo="table", unidade="short", descricao=""):
    p.add(tipo, titulo, [], 24, 7, 0, unidade=unidade, descricao=descricao, fim_da_linha=True)
    painel = p.paineis[-1]
    painel["datasource"] = PG
    painel["fieldConfig"]["defaults"]["noValue"] = "Indisponível"
    painel["targets"] = [
        {
            "refId": "A",
            "datasource": PG,
            "rawQuery": True,
            "editorMode": "code",
            "rawSql": consulta,
            "format": "time_series" if tipo == "timeseries" else "table",
        }
    ]


def negocio():
    p = Painel()
    origem = "grafana_indicadores"

    def sql(titulo, consulta, tipo="table", unidade="short", descricao=""):
        painel_sql(p, titulo, consulta, tipo, unidade, descricao)

    def periodo(view, colunas, filtro="TRUE", ordem="periodo", tipo="table", descricao=""):
        sql(
            view[0],
            f"SELECT {colunas} FROM {origem}.{view[1]} WHERE $__timeFilter(periodo) AND {filtro} ORDER BY {ordem}",
            tipo,
            descricao=descricao,
        )

    p.linha("Colaboradores")
    sql("Quadro cadastrado", f"SELECT total, ativos, desligados FROM {origem}.colaboradores", "stat")
    periodo(
        ("Admissões e quadro estimado no fim do mês", "quadro_mensal"),
        'periodo AS "time", admissoes, quadro',
        tipo="timeseries",
        descricao="Usa admissão e desligamento. A data de cadastro do colaborador não é registrada.",
    )
    sql(
        "Distribuição por área, setor e cargo",
        f"SELECT dimensao, categoria, total FROM {origem}.distribuicao_colaboradores "
        "WHERE dimensao = ANY(ARRAY[${dimensao:sqlstring}]::text[]) AND categoria = ANY(ARRAY[${unidade:sqlstring}]::text[]) "
        "ORDER BY dimensao, total DESC",
    )

    p.linha("Utilização")
    sql(
        "Utilização acumulada",
        f"SELECT usuarios, mensagens_por_usuario, adesao_pct FROM {origem}.utilizacao",
        descricao="Adesão expressa em percentual. Mensagens de pessoas são a unidade de atividade.",
    )
    periodo(
        ("Usuários e mensagens no período", "atividade_periodica"),
        'periodo AS "time", usuarios, mensagens, novos',
        "granularidade = ${granularidade:sqlstring}",
        tipo="timeseries",
    )
    sql(
        "Horários, dias da semana e tipo de conversa",
        f"SELECT dimensao, faixa, mensagens FROM {origem}.padroes_uso ORDER BY dimensao, faixa",
    )

    sql(
        "Frequência de uso acumulada",
        f"SELECT faixa AS mensagens_por_usuario, usuarios FROM {origem}.frequencia_uso ORDER BY usuarios DESC",
        "barchart",
    )

    p.linha("Atendimentos")
    filtro = "destino = ANY(ARRAY[${agente:sqlstring}]::text[]) AND acao = ANY(ARRAY[${categoria:sqlstring}]::text[])"
    sql(
        "Distribuição de tarefas publicáveis",
        f"SELECT destino, sum(total) AS tarefas, round(100.0 * sum(total) / NULLIF(sum(sum(total)) OVER (), 0), 1) AS percentual "
        f"FROM {origem}.tarefas WHERE $__timeFilter(periodo) AND {filtro} GROUP BY destino ORDER BY tarefas DESC",
    )
    periodo(
        ("Tarefas mensais por agente", "tarefas"),
        'periodo AS "time", destino, sum(total) AS tarefas',
        filtro + " GROUP BY periodo, destino",
        tipo="timeseries",
        descricao="Tarefas vinculadas a casos em grupos publicáveis de cinco ou mais colaboradores.",
    )
    periodo(("Tarefas por ação e estado", "tarefas"), "periodo, destino, acao, status, total", filtro)
    periodo(
        ("Casos do A0 por canal e estado", "fluxos"),
        "periodo, categoria, estado, total",
        "indicador = 'Casos A0'",
    )

    p.linha("Processamento documental")
    periodo(
        ("Anexos e atestados por tipo e situação", "fluxos"),
        "periodo, indicador, categoria, estado, total",
        "indicador IN ('Atestados', 'Anexos recebidos')",
    )
    texto(
        p,
        "Cobertura documental",
        "As situações são as registradas no atestado. O banco não oferece um histórico uniforme de execuções OCR.",
    )

    p.linha("Base de conhecimento e RAG")
    texto(
        p,
        "Fonte indisponível",
        "O banco principal não tem schema RAG. Contagem de documentos, fragmentos e consultas depende de uma fonte PostgreSQL confirmada.",
    )

    p.linha("RH e bem-estar")
    periodo(
        ("Férias, benefícios e bem-estar", "fluxos"),
        "periodo, indicador, categoria, estado, total",
        "indicador IN ('Férias registradas','Adesões a benefícios','Lembretes gerados','Recomendações')",
    )
    texto(
        p,
        "Privacidade e cobertura",
        "Grupos abaixo de cinco são suprimidos. "
        "As férias são registros de programação e gozo. Solicitações administrativas e categorias de dúvidas aguardam uma fonte persistida e validada.",
    )
    consultas = [
        ("unidade", f"SELECT DISTINCT categoria FROM {origem}.distribuicao_colaboradores ORDER BY 1"),
        ("agente", f"SELECT DISTINCT destino FROM {origem}.tarefas ORDER BY 1"),
        ("categoria", f"SELECT DISTINCT acao FROM {origem}.tarefas ORDER BY 1"),
    ]
    variaveis = [
        {
            "name": "granularidade",
            "type": "custom",
            "query": "day,week,month,year",
            "current": {"text": "month", "value": "month"},
        },
        {
            "name": "dimensao",
            "type": "custom",
            "query": "Área,Setor,Cargo",
            "multi": True,
            "includeAll": True,
            "current": {"text": "All", "value": "$__all"},
        },
    ]
    for nome, consulta in consultas:
        variaveis.append(
            {
                "name": nome,
                "type": "query",
                "datasource": PG,
                "query": consulta,
                "definition": consulta,
                "multi": True,
                "includeAll": True,
                "refresh": 1,
                "current": {"text": "All", "value": "$__all"},
            }
        )
    resultado = dashboard(
        "sinergia-negocio",
        "SINERGIA — INDICADORES DE NEGÓCIO",
        "Agregados do PostgreSQL com supressão de grupos pequenos.",
        p.paineis,
        variaveis,
    )
    resultado.update(refresh="5m", time={"from": "now-12M/M", "to": "now"}, timezone="America/Sao_Paulo")
    return resultado


def usuarios():
    p = Painel()
    origem = "grafana_indicadores"
    p.linha("Contas cadastradas")
    painel_sql(
        p,
        "Contas cadastradas, habilitadas e desabilitadas",
        f"SELECT total, habilitadas, desabilitadas FROM {origem}.contas_usuario",
        "stat",
        descricao="Status cadastral atual, independente do período selecionado.",
    )
    painel_sql(
        p,
        "Quantidade atual por perfil",
        f"SELECT perfil, contas FROM {origem}.contas_por_perfil ORDER BY perfil",
        "table",
        descricao="ADMIN, RH, COLABORADOR, GESTOR, TST e AUDITOR. Grupos protegidos aparecem sem contagem.",
    )
    painel_sql(
        p,
        "Cadastros por mês",
        f'SELECT periodo AS "time", contas_criadas FROM {origem}.cadastros_usuario_mensais '
        "WHERE $__timeFilter(periodo) ORDER BY periodo",
        "timeseries",
    )

    p.linha("Acesso e frequência de uso")
    painel_sql(
        p,
        "Logins bem-sucedidos e contas distintas por mês",
        f'SELECT periodo AS "time", logins, usuarios FROM {origem}.logins_mensais '
        "WHERE $__timeFilter(periodo) ORDER BY periodo",
        "timeseries",
        descricao="Contagem de LOGIN_OK da auditoria. Cada conta pode fazer vários logins.",
    )
    painel_sql(
        p,
        "Usuários distintos e mensagens por período",
        f'SELECT periodo AS "time", usuarios, mensagens FROM {origem}.atividade_periodica '
        "WHERE $__timeFilter(periodo) AND granularidade = ${granularidade:sqlstring} ORDER BY periodo",
        "timeseries",
        descricao="Atividade de chat medida por mensagens enviadas por pessoas.",
    )
    painel_sql(
        p,
        "Frequência de uso no histórico do chat",
        f"""SELECT faixa AS mensagens_por_conta, usuarios FROM {origem}.frequencia_uso
               ORDER BY CASE faixa WHEN '1' THEN 1 WHEN '2–5' THEN 2 WHEN '6–20' THEN 3 ELSE 4 END""",
        "barchart",
        descricao="Quantidade de contas em cada faixa de mensagens no histórico disponível.",
    )
    texto(
        p,
        "Como interpretar",
        "Conta habilitada é uma condição do cadastro. Usuário de chat é quem enviou "
        "mensagem no período. Os grupos com menos de cinco contas ficam protegidos e, quando necessário, "
        "outra contagem também é ocultada para que o total não revele o grupo pequeno.",
    )
    resultado = dashboard(
        "sinergia-usuarios",
        "SINERGIA — USUÁRIOS E FREQUÊNCIA DE USO",
        "Cadastro de contas, perfis, logins e atividade de chat.",
        p.paineis,
        [
            {
                "name": "granularidade",
                "type": "custom",
                "query": "day,week,month",
                "current": {"text": "month", "value": "month"},
            },
        ],
    )
    resultado.update(refresh="5m", time={"from": "now-12M/M", "to": "now"}, timezone="America/Sao_Paulo")
    return resultado


if __name__ == "__main__":
    for grupo, dados in (("operacional", operacional()), ("negocio", negocio()), ("negocio", usuarios())):
        pasta = DESTINO / grupo
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / (dados["uid"] + ".json")).write_text(
            json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
