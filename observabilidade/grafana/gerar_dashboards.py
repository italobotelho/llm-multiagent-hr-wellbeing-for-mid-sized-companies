"""Gera os dashboards do Grafana do SinergIA 2 (JSON em observabilidade/grafana/dashboards/).

Uso: python3 observabilidade/grafana/gerar_dashboards.py   (só biblioteca padrão; o Grafana relê em até 60 s)
Edite aqui, não no JSON: os arquivos gerados são provisionados como somente leitura.
Quem chama: manutenção manual (tools-agent-ops.md). Não lê nem grava tabelas.

Convenções das consultas: requisições de healthcheck (rota /saude) ficam fora dos painéis HTTP; "componente"
(A0..A3) e "camada" vêm dos alvos do Prometheus; nenhum painel usa id de pessoa, conversa ou trace.
"""

from __future__ import annotations

import json
from pathlib import Path

DS = {"type": "prometheus", "uid": "prometheus-sinergia"}
SAIDA = Path(__file__).parent / "dashboards"
SEM_SAUDE = 'rota!="/saude"'


class Painel:
    def __init__(self) -> None:
        self.paineis: list[dict] = []
        self.y = 0
        self.id = 1

    def linha(self, titulo: str) -> None:
        self.paineis.append(
            {
                "type": "row",
                "title": titulo,
                "id": self.id,
                "collapsed": False,
                "gridPos": {"h": 1, "w": 24, "x": 0, "y": self.y},
                "panels": [],
            }
        )
        self.id += 1
        self.y += 1

    def add(
        self,
        tipo: str,
        titulo: str,
        alvos: list[tuple[str, str]],
        w: int,
        h: int,
        x: int,
        *,
        unidade: str = "short",
        descricao: str = "",
        opcoes: dict | None = None,
        campos: dict | None = None,
        instantaneo: bool = False,
        fim_da_linha: bool = False,
    ) -> None:
        defaults = {"unit": unidade, **(campos or {})}
        p = {
            "type": tipo,
            "title": titulo,
            "description": descricao,
            "id": self.id,
            "datasource": DS,
            "gridPos": {"h": h, "w": w, "x": x, "y": self.y},
            "targets": [
                {
                    "datasource": DS,
                    "expr": expr,
                    "legendFormat": legenda,
                    "refId": chr(65 + i),
                    **({"instant": True, "range": False, "format": "table"} if instantaneo else {}),
                }
                for i, (expr, legenda) in enumerate(alvos)
            ],
            "fieldConfig": {"defaults": defaults, "overrides": []},
            "options": opcoes or {},
        }
        self.paineis.append(p)
        self.id += 1
        if fim_da_linha:
            self.y += h


NO_AR = {
    "mappings": [
        {
            "type": "value",
            "options": {
                "1": {"text": "No ar", "color": "green", "index": 0},
                "0": {"text": "Fora do ar", "color": "red", "index": 1},
            },
        }
    ],
    "thresholds": {
        "mode": "absolute",
        "steps": [{"color": "red", "value": None}, {"color": "green", "value": 1}],
    },
    "color": {"mode": "thresholds"},
}
PCT_BOM_ALTO = {
    "min": 0,
    "max": 1,
    "decimals": 1,
    "color": {"mode": "thresholds"},
    "thresholds": {
        "mode": "absolute",
        "steps": [
            {"color": "red", "value": None},
            {"color": "orange", "value": 0.9},
            {"color": "green", "value": 0.99},
        ],
    },
}
PCT_BOM_BAIXO = {
    "min": 0,
    "max": 1,
    "decimals": 2,
    "color": {"mode": "thresholds"},
    "thresholds": {
        "mode": "absolute",
        "steps": [
            {"color": "green", "value": None},
            {"color": "orange", "value": 0.01},
            {"color": "red", "value": 0.05},
        ],
    },
}
STAT = {
    "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
    "colorMode": "background",
    "graphMode": "none",
    "textMode": "value_and_name",
    "justifyMode": "auto",
}
STAT_NUM = {**STAT, "colorMode": "value", "graphMode": "area", "textMode": "auto"}
SERIE = {
    "legend": {"displayMode": "table", "placement": "bottom", "calcs": ["mean", "max", "lastNotNull"]},
    "tooltip": {"mode": "multi", "sort": "desc"},
}
LINHA = {
    "custom": {
        "drawStyle": "line",
        "lineWidth": 2,
        "fillOpacity": 10,
        "showPoints": "never",
        "spanNulls": True,
    }
}
EMPILHADO = {
    "custom": {
        "drawStyle": "line",
        "lineWidth": 1,
        "fillOpacity": 40,
        "showPoints": "never",
        "stacking": {"mode": "normal", "group": "A"},
    }
}


def dashboard(
    uid: str, titulo: str, descricao: str, paineis: list[dict], variaveis: list[dict] | None = None
) -> dict:
    return {
        "uid": uid,
        "title": titulo,
        "description": descricao,
        "tags": ["sinergia2", "agentops"],
        "timezone": "browser",
        "editable": False,
        "graphTooltip": 1,
        "refresh": "30s",
        "schemaVersion": 39,
        "time": {"from": "now-6h", "to": "now"},
        "panels": paineis,
        "templating": {"list": variaveis or []},
        "links": [
            {
                "title": "Dashboards SinergIA 2",
                "type": "dashboards",
                "tags": ["sinergia2"],
                "asDropdown": True,
            }
        ],
    }


def visao_geral() -> dict:
    d = Painel()
    d.linha("Status dos serviços")
    d.add(
        "stat",
        "Agentes e orquestrador",
        [('up{camada=~"nucleo|agente"}', "{{componente}}")],
        12,
        5,
        0,
        descricao="Resultado da última coleta do Prometheus em cada serviço (porta interna 9464).",
        campos=NO_AR,
        opcoes=STAT,
    )
    d.add(
        "stat",
        "Banco de dados",
        [('sinergia_dependencia_disponivel{dependencia="banco"}', "PostgreSQL")],
        4,
        5,
        12,
        descricao="SELECT 1 feito pelo A0 a cada coleta (tempo-limite 2 s).",
        campos=NO_AR,
        opcoes=STAT,
    )
    d.add(
        "stat",
        "Observabilidade",
        [('up{camada="observabilidade"}', "{{componente}}")],
        8,
        5,
        16,
        campos=NO_AR,
        opcoes=STAT,
        fim_da_linha=True,
    )
    d.add(
        "bargauge",
        "Disponibilidade no período",
        [('avg_over_time(up{camada=~"nucleo|agente"}[$__range])', "{{componente}}")],
        12,
        6,
        0,
        unidade="percentunit",
        campos=PCT_BOM_ALTO,
        descricao="Fração das coletas em que o serviço respondeu, no intervalo escolhido.",
        opcoes={
            "orientation": "horizontal",
            "displayMode": "gradient",
            "reduceOptions": {"calcs": ["lastNotNull"]},
        },
    )
    d.add(
        "table",
        "Serviços monitorados",
        [("up", "")],
        12,
        6,
        12,
        instantaneo=True,
        descricao="Todos os alvos do Prometheus (1 = no ar).",
        opcoes={"showHeader": True},
        fim_da_linha=True,
    )
    d.paineis[-1]["transformations"] = [
        {
            "id": "organize",
            "options": {
                "excludeByName": {"Time": True, "__name__": True},
                "renameByName": {"Value": "no ar", "instance": "endereço"},
            },
        }
    ]

    d.linha("Tráfego HTTP (sem healthchecks)")
    d.add(
        "stat",
        "Requisições no período",
        [(f"sum(increase(sinergia_http_requisicoes_total{{{SEM_SAUDE}}}[$__range]))", "total")],
        6,
        5,
        0,
        opcoes=STAT_NUM,
        campos={"decimals": 0},
    )
    d.add(
        "stat",
        "Taxa de erros (5xx) no período",
        [
            (
                f'(sum(increase(sinergia_http_requisicoes_total{{status=~"5..",{SEM_SAUDE}}}[$__range])) or vector(0)) / '
                f"sum(increase(sinergia_http_requisicoes_total{{{SEM_SAUDE}}}[$__range]))",
                "erros",
            )
        ],
        6,
        5,
        6,
        unidade="percentunit",
        campos=PCT_BOM_BAIXO,
        opcoes=STAT_NUM,
    )
    d.add(
        "stat",
        "Falhas de comunicação A0 → agentes",
        [("sum(increase(sinergia_agente_falhas_comunicacao_total[$__range])) or vector(0)", "falhas")],
        6,
        5,
        12,
        opcoes=STAT_NUM,
        campos={
            "decimals": 0,
            "color": {"mode": "thresholds"},
            "thresholds": {
                "mode": "absolute",
                "steps": [{"color": "green", "value": None}, {"color": "red", "value": 1}],
            },
        },
    )
    d.add(
        "stat",
        "Em processamento agora",
        [("sum(sinergia_http_em_andamento)", "requisições")],
        6,
        5,
        18,
        opcoes=STAT_NUM,
        fim_da_linha=True,
    )
    d.add(
        "timeseries",
        "Requisições por segundo",
        [
            (
                f"sum by (componente) (rate(sinergia_http_requisicoes_total{{{SEM_SAUDE}}}[$__rate_interval]))",
                "{{componente}}",
            )
        ],
        12,
        8,
        0,
        unidade="reqps",
        campos=LINHA,
        opcoes=SERIE,
    )
    d.add(
        "timeseries",
        "Códigos de resposta HTTP",
        [
            (
                f"sum by (status) (rate(sinergia_http_requisicoes_total{{{SEM_SAUDE}}}[$__rate_interval]))",
                "{{status}}",
            )
        ],
        12,
        8,
        12,
        unidade="reqps",
        campos=EMPILHADO,
        opcoes=SERIE,
        fim_da_linha=True,
    )
    d.add(
        "timeseries",
        "Latência média",
        [
            (
                f"sum by (componente) (rate(sinergia_http_duracao_segundos_sum{{{SEM_SAUDE}}}[$__rate_interval])) / "
                f"sum by (componente) (rate(sinergia_http_duracao_segundos_count{{{SEM_SAUDE}}}[$__rate_interval]))",
                "{{componente}}",
            )
        ],
        8,
        8,
        0,
        unidade="s",
        campos=LINHA,
        opcoes=SERIE,
    )
    d.add(
        "timeseries",
        "Latência P95",
        [
            (
                f"histogram_quantile(0.95, sum by (le, componente) (rate(sinergia_http_duracao_segundos_bucket{{{SEM_SAUDE}}}"
                "[$__rate_interval])))",
                "{{componente}}",
            )
        ],
        8,
        8,
        8,
        unidade="s",
        campos=LINHA,
        opcoes=SERIE,
    )
    d.add(
        "timeseries",
        "Latência P99",
        [
            (
                f"histogram_quantile(0.99, sum by (le, componente) (rate(sinergia_http_duracao_segundos_bucket{{{SEM_SAUDE}}}"
                "[$__rate_interval])))",
                "{{componente}}",
            )
        ],
        8,
        8,
        16,
        unidade="s",
        campos=LINHA,
        opcoes=SERIE,
        fim_da_linha=True,
    )
    d.add(
        "timeseries",
        "Taxa de erros (5xx) por serviço",
        [
            (
                f'(sum by (componente) (rate(sinergia_http_requisicoes_total{{status=~"5..",{SEM_SAUDE}}}[$__rate_interval])) '
                f"or 0 * sum by (componente) (rate(sinergia_http_requisicoes_total{{{SEM_SAUDE}}}[$__rate_interval]))) / "
                f"sum by (componente) (rate(sinergia_http_requisicoes_total{{{SEM_SAUDE}}}[$__rate_interval]))",
                "{{componente}}",
            )
        ],
        12,
        8,
        0,
        unidade="percentunit",
        campos=LINHA,
        opcoes=SERIE,
    )
    d.add(
        "timeseries",
        "Operações relevantes (P95)",
        [
            (
                "histogram_quantile(0.95, sum by (le, operacao) (rate(sinergia_operacao_duracao_segundos_bucket[$__rate_interval])))",
                "{{operacao}}",
            )
        ],
        12,
        8,
        12,
        unidade="s",
        campos=LINHA,
        opcoes=SERIE,
        descricao="Grafo da conversa, chat do RH, OCR e extração (A1), RAG e embeddings (A2).",
        fim_da_linha=True,
    )
    return dashboard(
        "sinergia-visao-geral",
        "SinergIA 2 — Visão geral",
        "Disponibilidade, tráfego, latência e erros do A0 e dos agentes A1, A2 e A3.",
        d.paineis,
    )


def agentes() -> dict:
    filtro = 'agente=~"$agente"'
    comp = 'componente=~"$agente"'
    d = Painel()
    d.linha("Visão do orquestrador (A0 → agente)")
    d.add(
        "stat",
        "Agentes no ar",
        [(f'up{{camada="agente",{comp}}}', "{{componente}}")],
        8,
        5,
        0,
        campos=NO_AR,
        opcoes=STAT,
    )
    d.add(
        "stat",
        "TAREFAS no período",
        [(f"sum by (agente) (increase(sinergia_agente_tarefas_total{{{filtro}}}[$__range]))", "{{agente}}")],
        8,
        5,
        8,
        opcoes={**STAT_NUM, "textMode": "value_and_name"},
        campos={"decimals": 0},
    )
    d.add(
        "stat",
        "Em andamento agora",
        [(f"sum by (agente) (sinergia_agente_tarefas_em_andamento{{{filtro}}})", "{{agente}}")],
        8,
        5,
        16,
        opcoes={**STAT_NUM, "textMode": "value_and_name"},
        fim_da_linha=True,
    )
    d.add(
        "bargauge",
        "Taxa de sucesso por agente",
        [
            (
                f'sum by (agente) (increase(sinergia_agente_tarefas_total{{resultado=~"ok|aguardando",{filtro}}}[$__range])) / '
                f"sum by (agente) (increase(sinergia_agente_tarefas_total{{{filtro}}}[$__range]))",
                "{{agente}}",
            )
        ],
        8,
        7,
        0,
        unidade="percentunit",
        campos=PCT_BOM_ALTO,
        descricao="ok = RESULTADO sem erro; aguardando = aceito para resposta assíncrona.",
        opcoes={"orientation": "horizontal", "displayMode": "gradient"},
    )
    d.add(
        "bargauge",
        "Taxa de erros por agente",
        [
            (
                f'(sum by (agente) (increase(sinergia_agente_tarefas_total{{resultado=~"erro_agente|falha",{filtro}}}[$__range])) '
                f"or 0 * sum by (agente) (increase(sinergia_agente_tarefas_total{{{filtro}}}[$__range]))) / "
                f"sum by (agente) (increase(sinergia_agente_tarefas_total{{{filtro}}}[$__range]))",
                "{{agente}}",
            )
        ],
        8,
        7,
        8,
        unidade="percentunit",
        campos=PCT_BOM_BAIXO,
        descricao="erro_agente = o agente respondeu com status ERRO; falha = não houve RESULTADO válido.",
        opcoes={"orientation": "horizontal", "displayMode": "gradient"},
    )
    d.add(
        "bargauge",
        "Comparação: latência média por agente",
        [
            (
                f"sum by (agente) (increase(sinergia_agente_tarefa_duracao_segundos_sum{{{filtro}}}[$__range])) / "
                f"sum by (agente) (increase(sinergia_agente_tarefa_duracao_segundos_count{{{filtro}}}[$__range]))",
                "{{agente}}",
            )
        ],
        8,
        7,
        16,
        unidade="s",
        opcoes={"orientation": "horizontal", "displayMode": "gradient"},
        fim_da_linha=True,
    )
    d.add(
        "timeseries",
        "TAREFAS por minuto",
        [
            (
                f"sum by (agente) (rate(sinergia_agente_tarefas_total{{{filtro}}}[$__rate_interval])) * 60",
                "{{agente}}",
            )
        ],
        12,
        8,
        0,
        unidade="short",
        campos=LINHA,
        opcoes=SERIE,
    )
    d.add(
        "timeseries",
        "Resultado das TAREFAS",
        [
            (
                f"sum by (resultado) (increase(sinergia_agente_tarefas_total{{{filtro}}}[$__rate_interval]))",
                "{{resultado}}",
            )
        ],
        12,
        8,
        12,
        campos={**EMPILHADO, "custom": {**EMPILHADO["custom"], "drawStyle": "bars"}},
        opcoes=SERIE,
        fim_da_linha=True,
    )
    d.add(
        "timeseries",
        "Latência por agente (P50 e P95)",
        [
            (
                f"histogram_quantile(0.5, sum by (le, agente) (rate(sinergia_agente_tarefa_duracao_segundos_bucket{{{filtro}}}"
                "[$__rate_interval])))",
                "{{agente}} P50",
            ),
            (
                f"histogram_quantile(0.95, sum by (le, agente) (rate(sinergia_agente_tarefa_duracao_segundos_bucket{{{filtro}}}"
                "[$__rate_interval])))",
                "{{agente}} P95",
            ),
        ],
        12,
        8,
        0,
        unidade="s",
        campos=LINHA,
        opcoes=SERIE,
    )
    d.add(
        "timeseries",
        "Falhas de comunicação por motivo",
        [
            (
                f"sum by (agente, motivo) (increase(sinergia_agente_falhas_comunicacao_total{{{filtro}}}[$__rate_interval]))",
                "{{agente}} · {{motivo}}",
            )
        ],
        12,
        8,
        12,
        campos={
            **EMPILHADO,
            "custom": {**EMPILHADO["custom"], "drawStyle": "bars"},
            "noValue": "0 (nenhuma falha)",
        },
        descricao="nao_cadastrado, nao_aprovado, rede (sem contato), http (status ≠ 200/202), resultado_invalido.",
        opcoes=SERIE,
        fim_da_linha=True,
    )
    d.add(
        "table",
        "TAREFAS por ação no período",
        [
            (
                f"sum by (agente, acao, resultado) (increase(sinergia_agente_tarefas_total{{{filtro}}}[$__range])) > 0",
                "",
            )
        ],
        24,
        7,
        0,
        instantaneo=True,
        campos={"decimals": 0},
        fim_da_linha=True,
    )
    d.paineis[-1]["transformations"] = [
        {
            "id": "organize",
            "options": {"excludeByName": {"Time": True}, "renameByName": {"Value": "quantidade"}},
        }
    ]

    d.linha("Visão de dentro de cada agente")
    d.add(
        "timeseries",
        "POST /tarefas recebidos por segundo",
        [
            (
                f'sum by (componente) (rate(sinergia_http_requisicoes_total{{rota="/tarefas",camada="agente",{comp}}}'
                "[$__rate_interval]))",
                "{{componente}}",
            )
        ],
        8,
        8,
        0,
        unidade="reqps",
        campos=LINHA,
        opcoes=SERIE,
    )
    d.add(
        "timeseries",
        "POST /tarefas — latência P95 no agente",
        [
            (
                f'histogram_quantile(0.95, sum by (le, componente) (rate(sinergia_http_duracao_segundos_bucket{{rota="/tarefas",'
                f'camada="agente",{comp}}}[$__rate_interval])))',
                "{{componente}}",
            )
        ],
        8,
        8,
        8,
        unidade="s",
        campos=LINHA,
        opcoes=SERIE,
    )
    d.add(
        "timeseries",
        "Operações internas (P95)",
        [
            (
                f'histogram_quantile(0.95, sum by (le, operacao) (rate(sinergia_operacao_duracao_segundos_bucket{{camada="agente",{comp}}}'
                "[$__rate_interval])))",
                "{{operacao}}",
            )
        ],
        8,
        8,
        16,
        unidade="s",
        campos=LINHA,
        opcoes=SERIE,
        descricao="A1: OCR, extração, análise da conversa; A2: execução, RAG e embedding.",
        fim_da_linha=True,
    )
    variaveis = [
        {
            "name": "agente",
            "label": "Agente",
            "type": "query",
            "datasource": DS,
            "query": {"query": 'label_values(up{camada="agente"}, componente)', "refId": "agentes"},
            "definition": 'label_values(up{camada="agente"}, componente)',
            "includeAll": True,
            "multi": True,
            "allValue": "A.*",
            "refresh": 2,
            "sort": 1,
            "current": {"selected": True, "text": ["All"], "value": ["$__all"]},
        }
    ]
    return dashboard(
        "sinergia-agentes",
        "SinergIA 2 — Desempenho dos agentes",
        "Requisições, latência, sucesso, erros e falhas de comunicação por agente.",
        d.paineis,
        variaveis,
    )


def infraestrutura() -> dict:
    sel = 'name=~"$conteiner"'
    d = Painel()
    d.linha("Recursos por contêiner (cAdvisor)")
    d.add(
        "timeseries",
        "CPU por contêiner (% de 1 núcleo)",
        [
            (
                f"sum by (name) (rate(container_cpu_usage_seconds_total{{{sel}}}[$__rate_interval])) * 100",
                "{{name}}",
            )
        ],
        12,
        9,
        0,
        unidade="percent",
        campos=LINHA,
        opcoes=SERIE,
    )
    d.add(
        "timeseries",
        "Memória por contêiner (working set)",
        [(f"sum by (name) (container_memory_working_set_bytes{{{sel}}})", "{{name}}")],
        12,
        9,
        12,
        unidade="bytes",
        campos=LINHA,
        opcoes=SERIE,
        fim_da_linha=True,
    )
    d.add(
        "timeseries",
        "Rede — recebido",
        [
            (
                f"sum by (name) (rate(container_network_receive_bytes_total{{{sel}}}[$__rate_interval]))",
                "{{name}}",
            )
        ],
        12,
        8,
        0,
        unidade="Bps",
        campos=LINHA,
        opcoes=SERIE,
    )
    d.add(
        "timeseries",
        "Rede — enviado",
        [
            (
                f"sum by (name) (rate(container_network_transmit_bytes_total{{{sel}}}[$__rate_interval]))",
                "{{name}}",
            )
        ],
        12,
        8,
        12,
        unidade="Bps",
        campos=LINHA,
        opcoes=SERIE,
        fim_da_linha=True,
    )
    d.linha("Utilização da máquina")
    d.add(
        "gauge",
        "CPU usada pelos contêineres selecionados",
        [
            (
                f"sum(rate(container_cpu_usage_seconds_total{{{sel}}}[$__rate_interval])) / max(machine_cpu_cores)",
                "CPU",
            )
        ],
        6,
        7,
        0,
        unidade="percentunit",
        campos={"min": 0, "max": 1},
    )
    d.add(
        "gauge",
        "Memória usada pelos contêineres selecionados",
        [(f"sum(container_memory_working_set_bytes{{{sel}}}) / max(machine_memory_bytes)", "memória")],
        6,
        7,
        6,
        unidade="percentunit",
        campos={"min": 0, "max": 1},
    )
    d.add(
        "table",
        "Contêineres vistos (últimos 60 s)",
        [
            (
                f"count by (container_label_com_docker_compose_project, container_label_com_docker_compose_service, name) "
                f"(time() - container_last_seen{{{sel}}} < 60)",
                "",
            )
        ],
        12,
        7,
        12,
        instantaneo=True,
        fim_da_linha=True,
    )
    d.paineis[-1]["transformations"] = [
        {
            "id": "organize",
            "options": {
                "excludeByName": {"Time": True, "Value": True},
                "renameByName": {
                    "container_label_com_docker_compose_project": "projeto",
                    "container_label_com_docker_compose_service": "serviço",
                    "name": "contêiner",
                },
            },
        }
    ]
    variaveis = [
        {
            "name": "conteiner",
            "label": "Contêiner",
            "type": "query",
            "datasource": DS,
            "query": {
                "query": 'label_values(container_last_seen{name=~"sinergia2.*"}, name)',
                "refId": "conteineres",
            },
            "definition": 'label_values(container_last_seen{name=~"sinergia2.*"}, name)',
            "includeAll": True,
            "multi": True,
            "allValue": "sinergia2.*",
            "refresh": 2,
            "sort": 1,
            "current": {"selected": True, "text": ["All"], "value": ["$__all"]},
        }
    ]
    return dashboard(
        "sinergia-infraestrutura",
        "SinergIA 2 — Infraestrutura (contêineres)",
        "CPU, memória e rede por contêiner (cAdvisor).",
        d.paineis,
        variaveis,
    )


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    for nome, fn in [
        ("sinergia-visao-geral", visao_geral),
        ("sinergia-agentes", agentes),
        ("sinergia-infraestrutura", infraestrutura),
    ]:
        (SAIDA / f"{nome}.json").write_text(
            json.dumps(fn(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"gerado {nome}.json")


if __name__ == "__main__":
    main()
