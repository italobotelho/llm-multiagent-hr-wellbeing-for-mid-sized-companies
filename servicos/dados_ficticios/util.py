"""Funções de apoio do gerador: calendário (feriados, dias úteis), CPF fictício, textos."""

from __future__ import annotations

import random
import unicodedata
from datetime import date, timedelta


def pascoa(ano: int) -> date:
    """Domingo de Páscoa (algoritmo de Meeus/Jones/Butcher)."""
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    mes = (h + m - 7 * n + 114) // 31
    dia = ((h + m - 7 * n + 114) % 31) + 1
    return date(ano, mes, dia)


def feriados(ano: int) -> list[tuple[date, str, str]]:
    p = pascoa(ano)
    return [
        (date(ano, 1, 1), "Confraternização Universal", "NACIONAL"),
        (p - timedelta(days=2), "Sexta-feira Santa", "NACIONAL"),
        (date(ano, 4, 21), "Tiradentes", "NACIONAL"),
        (date(ano, 5, 1), "Dia do Trabalho", "NACIONAL"),
        (p + timedelta(days=60), "Corpus Christi", "MUNICIPAL"),
        (date(ano, 7, 9), "Revolução Constitucionalista", "ESTADUAL"),
        (date(ano, 9, 7), "Independência do Brasil", "NACIONAL"),
        (date(ano, 10, 12), "Nossa Senhora Aparecida", "NACIONAL"),
        (date(ano, 11, 2), "Finados", "NACIONAL"),
        (date(ano, 11, 15), "Proclamação da República", "NACIONAL"),
        (date(ano, 11, 20), "Dia Nacional de Zumbi e da Consciência Negra", "NACIONAL"),
        (date(ano, 12, 8), "Nossa Senhora da Conceição (Campinas)", "MUNICIPAL"),
        (date(ano, 12, 25), "Natal", "NACIONAL"),
    ]


class Calendario:
    def __init__(self, anos: range):
        self.lista = [f for ano in anos for f in feriados(ano)]
        self.datas = {f[0] for f in self.lista}

    def util(self, d: date) -> bool:
        return d.weekday() < 5 and d not in self.datas

    def somar_uteis(self, d: date, n: int) -> date:
        while n > 0:
            d += timedelta(days=1)
            if self.util(d):
                n -= 1
        return d

    def proximo_util(self, d: date) -> date:
        while not self.util(d):
            d += timedelta(days=1)
        return d

    def anterior_util(self, d: date) -> date:
        while not self.util(d):
            d -= timedelta(days=1)
        return d


def cpf_ficticio(rng: random.Random) -> str:
    """CPF com dígitos verificadores válidos (formato), gerado ao acaso — fictício."""
    base = [rng.randint(0, 9) for _ in range(9)]
    if len(set(base)) == 1:
        base[0] = (base[0] + 1) % 10
    for peso_ini in (10, 11):
        soma = sum(v * p for v, p in zip(base, range(peso_ini, 1, -1), strict=False))
        dig = (soma * 10) % 11
        base.append(0 if dig == 10 else dig)
    return "".join(map(str, base))


def cpf_valido(cpf: str) -> bool:
    if len(cpf) != 11 or not cpf.isdigit() or len(set(cpf)) == 1:
        return False
    nums = list(map(int, cpf))
    for n in (9, 10):
        soma = sum(v * p for v, p in zip(nums[:n], range(n + 1, 1, -1), strict=False))
        if (soma * 10) % 11 % 10 != nums[n]:
            return False
    return True


def sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def slug(texto: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in sem_acento(texto).lower()).strip("-").replace("--", "-")


def somar_anos(d: date, anos: int) -> date:
    try:
        return d.replace(year=d.year + anos)
    except ValueError:  # 29/02
        return d.replace(year=d.year + anos, day=28)


def somar_meses(d: date, meses: int) -> date:
    m = d.month - 1 + meses
    ano, mes = d.year + m // 12, m % 12 + 1
    dia = min(
        d.day,
        [
            31,
            29 if ano % 4 == 0 and (ano % 100 != 0 or ano % 400 == 0) else 28,
            31,
            30,
            31,
            30,
            31,
            31,
            30,
            31,
            30,
            31,
        ][mes - 1],
    )
    return date(ano, mes, dia)


def br(d: date) -> str:
    return d.strftime("%d/%m/%Y")
