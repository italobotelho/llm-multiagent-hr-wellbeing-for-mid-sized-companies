"""Fixtures de integração: falam com o A0 e os agentes no ar (padrão localhost:8000 / 8101–8103).

Rode `make up && make agentes` antes (ou aponte SINERGIA_A0_URL / SINERGIA_A*_URL para o laboratório).
Os agentes são aprovados aqui se ainda não estiverem.
"""

import os
import re
import time

import httpx
import pytest

A0 = os.getenv("SINERGIA_A0_URL", "http://localhost:8000").rstrip("/")
AGENTES = {
    "A1": os.getenv("SINERGIA_A1_URL", "http://localhost:8101").rstrip("/"),
    "A2": os.getenv("SINERGIA_A2_URL", "http://localhost:8102").rstrip("/"),
    "A3": os.getenv("SINERGIA_A3_URL", "http://localhost:8103").rstrip("/"),
}
_CACHE_SIMULADO: dict[str, bool] = {}


def _eh_simulado(agente: str) -> bool:
    if agente not in _CACHE_SIMULADO:
        url = AGENTES[agente]
        try:
            r = httpx.get(f"{url}/cartao", timeout=3)
            if r.status_code == 200 and "simulado" in r.json():
                _CACHE_SIMULADO[agente] = bool(r.json()["simulado"])
            else:
                _CACHE_SIMULADO[agente] = httpx.get(f"{url}/api/estado", timeout=3).status_code == 200
        except httpx.HTTPError:
            _CACHE_SIMULADO[agente] = False
    return _CACHE_SIMULADO[agente]


class Sessao:
    def __init__(self, login: str, senha: str = "1234"):
        self.c = httpx.Client(base_url=A0, follow_redirects=False, timeout=60)
        r = self.c.get("/entrar")
        token = self.c.cookies.get("sinergia_csrf")
        r = self.c.post("/entrar", data={"login": login, "senha": senha, "csrf": token, "proximo": "/"})
        self.status_login = r.status_code
        self.csrf = None
        if r.status_code == 303:
            pagina = self.c.get(r.headers["location"], follow_redirects=True).text
            m = re.search(r'name="csrf-token" content="([^"]+)"', pagina)
            self.csrf = m.group(1) if m else None

    def get(self, url, **kw):
        return self.c.get(url, **kw)

    def post(self, url, data=None, files=None, hx=True, **kw):
        headers = {"X-CSRF-Token": self.csrf or ""}
        if hx:
            headers["HX-Request"] = "true"
        return self.c.post(url, data=data, files=files, headers=headers, **kw)


def config_agente(agente: str, **cfg):
    if not _eh_simulado(agente):
        pytest.skip(f"{agente} em execução real (sem endpoint /api/config de simulador)")
    return httpx.post(f"{AGENTES[agente]}/api/config", json=cfg, timeout=10).json()


def esperar(cond, segundos=15, passo=0.3):
    fim = time.time() + segundos
    while time.time() < fim:
        v = cond()
        if v:
            return v
        time.sleep(passo)
    return cond()


@pytest.fixture(scope="session")
def no_ar():
    try:
        httpx.get(f"{A0}/saude", timeout=3).raise_for_status()
        for url in AGENTES.values():
            if url:
                httpx.get(f"{url}/saude", timeout=3).raise_for_status()
    except httpx.HTTPError:
        pytest.skip("núcleo ou agentes fora do ar: rode `make up && make agentes`")


@pytest.fixture(scope="session")
def admin(no_ar):
    s = Sessao("admin")
    assert s.status_login == 303
    return s


@pytest.fixture(scope="session")
def agentes_aprovados(admin):
    """Garante A1, A2 e A3 aprovados e, nos simulados, em modo automático sem atraso."""
    from a0 import bd

    for ag in AGENTES:
        if _eh_simulado(ag):
            esperar(lambda ag=ag: httpx.get(f"{AGENTES[ag]}/api/estado", timeout=5).json()["tem_token"], 30)
            admin.post(f"/admin/agentes/{ag}/aprovar")
            config_agente(ag, modo="automatico", atraso=0, variantes={})
        else:
            esperar(
                lambda ag=ag: bd.valor("SELECT 1 FROM configuracao.agente WHERE agente = :a", a=ag),
                30,
            )
            admin.post(f"/admin/agentes/{ag}/aprovar")
    for ag in AGENTES:  # o sinal de vida leva a aprovação ao agente simulado
        if _eh_simulado(ag):
            httpx.post(f"{AGENTES[ag]}/parcial/modo", data={"modo": "automatico"}, timeout=5)
    yield
    for ag in AGENTES:
        if _eh_simulado(ag):
            config_agente(ag, modo="automatico", atraso=0)
