"""Publica os dashboards Sinergia no projeto das chaves da instalação local do Langfuse."""

import base64
import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

from dotenv import dotenv_values

PASTA = Path(__file__).resolve().parent
BASE = "http://127.0.0.1:3000/api/public/unstable"
CAMPOS_WIDGET = (
    "name",
    "description",
    "view",
    "dimensions",
    "metrics",
    "filters",
    "chartType",
    "chartConfig",
)


def chamar(caminho, auth, *, dados=None):
    corpo = json.dumps(dados).encode() if dados is not None else None
    req = Request(
        BASE + caminho,
        data=corpo,
        headers={
            "Authorization": auth,
            "Content-Type": "application/json",
        },
    )
    with urlopen(req, timeout=15) as resposta:
        return json.load(resposta)


def listar(caminho, auth):
    itens = []
    pagina = 1
    while True:
        resultado = chamar(f"{caminho}?page={pagina}&limit=100", auth)
        itens.extend(resultado["data"])
        if pagina >= resultado["meta"]["totalPages"]:
            return itens
        pagina += 1


def publicar(auth):
    existentes = {d["name"]: d for d in listar("/dashboards", auth)}
    widgets = listar("/dashboard-widgets", auth)
    for arquivo in sorted((PASTA / "dashboards").glob("*.json")):
        painel = json.loads(arquivo.read_text(encoding="utf-8"))
        posicoes = []
        for pos in painel["widgets"]:
            definicao = {k: pos["widget"][k] for k in CAMPOS_WIDGET}
            salvo = next((w for w in widgets if all(w.get(k) == v for k, v in definicao.items())), None)
            if salvo is None:
                salvo = chamar("/dashboard-widgets", auth, dados=definicao)
                widgets.append(salvo)
            posicoes.append(
                {
                    "type": "widget",
                    "id": str(uuid4()),
                    "widgetId": salvo["id"],
                    "x": pos["x"],
                    "y": pos["y"],
                    "width": pos["x_size"],
                    "height": pos["y_size"],
                }
            )
        anterior = existentes.get(painel["name"])
        if anterior is None:
            salvo = chamar(
                "/dashboards",
                auth,
                dados={
                    "name": painel["name"],
                    "description": painel["description"],
                    "definition": {"widgets": posicoes},
                    "filters": [],
                },
            )
        else:
            salvo = anterior
        confirmado = chamar(f"/dashboards/{salvo['id']}", auth)
        widgets_publicados = confirmado["definition"]["widgets"]
        campos_posicao = ("widgetId", "x", "y", "width", "height")
        if [tuple(p.get(k) for k in campos_posicao) for p in widgets_publicados] != [
            tuple(p[k] for k in campos_posicao) for p in posicoes
        ]:
            raise RuntimeError(f"Dashboard existente difere do arquivo: {painel['name']}")
        print(f"{painel['name']} | {len(widgets_publicados)} widgets | {salvo['id']}")


if __name__ == "__main__":
    cfg = dotenv_values(PASTA.parent / ".env.instrumentacao")
    chave, segredo = cfg.get("LANGFUSE_PUBLIC_KEY"), cfg.get("LANGFUSE_SECRET_KEY")
    if not chave or not segredo:
        sys.exit("Configure as chaves do projeto em observabilidade/.env.instrumentacao.")
    cabecalho = "Basic " + base64.b64encode(f"{chave}:{segredo}".encode()).decode()
    try:
        publicar(cabecalho)
    except HTTPError as exc:
        try:
            erro = json.load(exc)
        except (ValueError, TypeError):
            erro = {}
        mensagem = erro.get("message", "") if isinstance(erro, dict) else ""
        mensagem = str(mensagem).replace(chave, "[omitido]").replace(segredo, "[omitido]")
        detalhes = erro.get("error", erro.get("details", [])) if isinstance(erro, dict) else []
        if isinstance(detalhes, list):
            for detalhe in detalhes[:3]:
                if isinstance(detalhe, dict):
                    print(
                        {k: detalhe[k] for k in ("path", "code", "message") if k in detalhe}, file=sys.stderr
                    )
        sys.exit(f"O Langfuse rejeitou {exc.url.split('?')[0]} (HTTP {exc.code}). {mensagem[:200]}")
