"""Aplicação FastAPI do A0 (Fase 0: página de boas-vindas e saúde)."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

BASE = Path(__file__).parent
app = FastAPI(title="SinergIA 2 — A0")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")


@app.get("/saude")
def saude():
    return {"ok": True, "servico": "a0"}


@app.get("/")
def inicio(request: Request):
    return templates.TemplateResponse(request, "ola.html")
