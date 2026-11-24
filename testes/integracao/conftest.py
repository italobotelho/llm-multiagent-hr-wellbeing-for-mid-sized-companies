"""Fixtures de integração: falam com o A0 (localhost:8000) e os agentes (8101–8103) que estão no ar.

Rode `make up && make agentes` antes. Os agentes são aprovados aqui se ainda não estiverem.
"""

import re
import time

import httpx
import pytest

A0 = "http://localhost:8000"
AGENTES = {"A1": "http://localhost:8101", "A2": "http://localhost:8102", "A3": "http://localhost:8103"}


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
    """Garante A1, A2 e A3 aprovados e em modo automático, sem atraso, com as variantes padrão."""
    for ag in AGENTES:
        esperar(lambda ag=ag: httpx.get(f"{AGENTES[ag]}/api/estado", timeout=5).json()["tem_token"], 30)
        admin.post(f"/admin/agentes/{ag}/aprovar")
        config_agente(ag, modo="automatico", atraso=0, variantes={})
    for ag in AGENTES:  # o sinal de vida leva a aprovação ao agente
        httpx.post(f"{AGENTES[ag]}/parcial/modo", data={"modo": "automatico"}, timeout=5)
    yield
    for ag in AGENTES:
        config_agente(ag, modo="automatico", atraso=0)
