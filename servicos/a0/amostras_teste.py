"""Gera documentos fictícios personalizados para a pessoa autenticada no A0."""

from __future__ import annotations

import re
from datetime import timedelta
from io import BytesIO
from pathlib import Path

import reportlab
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from sinergia_comum.tempo import hoje as hoje_sistema

_FONTES = Path(reportlab.__file__).parent / "fonts"
_FONTE_REGULAR = _FONTES / "Vera.ttf"
_FONTE_NEGRITO = _FONTES / "VeraBd.ttf"
pdfmetrics.registerFont(TTFont("SinergIA-Vera", str(_FONTE_REGULAR)))
pdfmetrics.registerFont(TTFont("SinergIA-Vera-Bold", str(_FONTE_NEGRITO)))


def _limpar(texto: str) -> str:
    return " ".join(re.sub(r"[\x00-\x1f\x7f]", " ", texto).split())[:120]


def _linhas_documento(nome: str, profissional: dict, clinica: str, divergente: bool) -> list[str]:
    hoje = hoje_sistema()
    inicio = hoje - timedelta(days=1)
    fim = inicio + timedelta(days=1)
    if divergente:
        return [
            "DOCUMENTO SINTÉTICO DE TESTE — SEM VALIDADE REAL",
            "ATESTADO MÉDICO — CENÁRIO DE CONFERÊNCIA HUMANA",
            "Clínica: ### [ILEGÍVEL] ###",
            f"Paciente: {nome}",
            f"Emissão: {hoje.isoformat()}",
            f"Período: {inicio.isoformat()} a {inicio + timedelta(days=14):%Y-%m-%d} (divergência intencional)",
            "Profissional: ### [ILEGÍVEL] ### — CRM sem número legível",
        ]
    return [
        "DOCUMENTO SINTÉTICO DE TESTE — SEM VALIDADE REAL",
        "ATESTADO MÉDICO — AMBIENTE DE TESTES SINERGIA 2",
        f"Clínica: {clinica}",
        f"Paciente (colaborador fictício): {nome}",
        f"Data de emissão: {hoje.isoformat()}",
        f"Período de afastamento: {inicio.isoformat()} a {fim.isoformat()} (2 dias)",
        "Motivo: repouso clínico para recuperação (uso exclusivo em laboratório).",
        f"Profissional: {_limpar(str(profissional['nome']))}",
        f"Registro profissional: CRM {profissional['numero']} - {profissional['uf']}",
    ]


def _pdf(linhas: list[str]) -> bytes:
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4, pageCompression=1)
    largura, altura = A4
    margem = 52
    pdf.setStrokeColorRGB(0.20, 0.27, 0.38)
    pdf.roundRect(30, 30, largura - 60, altura - 60, 10, stroke=1, fill=0)
    pdf.setFillColorRGB(0.89, 0.92, 0.96)
    pdf.rect(margem, altura - 112, largura - 2 * margem, 62, stroke=0, fill=1)
    pdf.setFillColorRGB(0.06, 0.09, 0.16)
    pdf.setFont("SinergIA-Vera-Bold", 17)
    pdf.drawString(margem + 10, altura - 76, "ATESTADO SINTÉTICO")
    pdf.setFont("SinergIA-Vera", 11)
    pdf.drawString(margem + 10, altura - 98, "AMOSTRA FICTÍCIA • SEM VALIDADE REAL")

    y = altura - 155
    largura_linha = largura - 2 * margem - 18
    for indice, texto in enumerate(linhas[1:]):
        fonte = "SinergIA-Vera-Bold" if indice == 0 else "SinergIA-Vera"
        tamanho = 11 if indice == 0 else 10.5
        pdf.setFont(fonte, tamanho)
        linha = ""
        for palavra in texto.split():
            candidata = f"{linha} {palavra}".strip()
            if linha and pdfmetrics.stringWidth(candidata, fonte, tamanho) > largura_linha:
                pdf.drawString(margem + 8, y, linha)
                y -= 19
                linha = palavra
            else:
                linha = candidata
        if linha:
            pdf.drawString(margem + 8, y, linha)
            y -= 31
    pdf.setStrokeColorRGB(0.39, 0.45, 0.55)
    pdf.line(margem + 8, 118, largura - margem - 8, 118)
    pdf.setFillColorRGB(0.20, 0.27, 0.38)
    pdf.setFont("SinergIA-Vera", 9)
    pdf.drawString(margem + 8, 98, "Documento sintético para teste. Não contém diagnóstico ou CID.")
    pdf.save()
    return buffer.getvalue()


def _quebrar(draw: ImageDraw.ImageDraw, texto: str, fonte: ImageFont.ImageFont, largura: int) -> list[str]:
    palavras = texto.split()
    linhas: list[str] = []
    atual = ""
    for palavra in palavras:
        tentativa = f"{atual} {palavra}".strip()
        if atual and draw.textbbox((0, 0), tentativa, font=fonte)[2] > largura:
            linhas.append(atual)
            atual = palavra
        else:
            atual = tentativa
    if atual:
        linhas.append(atual)
    return linhas


def _png(linhas: list[str], divergente: bool) -> bytes:
    largura, altura = 1500, 1900
    imagem = Image.new("RGB", (largura, altura), "white")
    draw = ImageDraw.Draw(imagem)
    fonte_titulo = ImageFont.truetype(str(_FONTE_NEGRITO), size=42)
    fonte = ImageFont.truetype(str(_FONTE_REGULAR), size=34)
    margem = 90
    draw.rounded_rectangle((45, 45, largura - 45, altura - 45), radius=20, outline="#334155", width=4)
    draw.rectangle((margem, margem, largura - margem, margem + 170), fill="#e2e8f0")
    draw.text((margem + 20, margem + 28), "ATESTADO SINTÉTICO", font=fonte_titulo, fill="#0f172a")
    draw.text((margem + 20, margem + 92), "AMOSTRA FICTÍCIA • SEM VALIDADE REAL", font=fonte, fill="#334155")
    y = margem + 230
    for indice, texto in enumerate(linhas):
        if indice == 0:
            continue
        if divergente and indice in (2, 6):
            texto = "[DADO ILEGÍVEL INTENCIONALMENTE]"
        for parte in _quebrar(draw, texto, fonte, largura - margem * 2 - 40):
            draw.text((margem + 20, y), parte, font=fonte, fill="#0f172a")
            y += 62
        y += 24
    draw.line((margem + 20, altura - 290, largura - margem - 20, altura - 290), fill="#64748b", width=3)
    draw.text(
        (margem + 20, altura - 245),
        "Documento sintético para teste. Não contém diagnóstico ou CID.",
        font=fonte,
        fill="#334155",
    )
    if divergente:
        imagem = imagem.filter(ImageFilter.GaussianBlur(radius=1.3))
    buffer = BytesIO()
    imagem.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def gerar(nome: str, profissional: dict, clinica: str, divergente: bool, formato: str) -> bytes:
    linhas = _linhas_documento(_limpar(nome), profissional, _limpar(clinica), divergente)
    if formato == "pdf":
        return _pdf(linhas)
    return _png(linhas, divergente)
