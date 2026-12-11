"""Gera slides claros para conduzir o experimento presencial do SinergIA 2.

Uso:
    uv run --locked --extra app python scripts/gerar_slides_turma.py --ip-sistema "192.168.1.50"
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

URL_FORMULARIO_PADRAO = (
    "https://docs.google.com/forms/d/e/1FAIpQLSeWEjMQJNvRxTsmJzj16q-e5b_TSKwq6O8PdpxlN6aCGRbtYw/viewform"
)

LARGURA = 960.0
ALTURA = 540.0
MARGEM = 56.0
NAVY = "#101828"
TEXTO = "#344054"
MUTED = "#667085"
FUNDO = "#F8F9FC"
ROXO = "#A21CAF"
ROSA_CLARO = "#FCE7F3"
VERDE = "#166534"
VERDE_CLARO = "#DCFCE7"
LINHA = "#D0D5DD"


def _cor(valor: str):
    from reportlab.lib.colors import HexColor

    return HexColor(valor)


def _desenhar_qr(c, url: str, x: float, y: float, tamanho: float) -> None:
    """Desenha QR vetorial usando os módulos já incluídos no ReportLab."""
    from reportlab.graphics import renderPDF
    from reportlab.graphics.barcode.qr import QrCodeWidget
    from reportlab.graphics.shapes import Drawing, Group

    codigo = QrCodeWidget(url)
    x0, y0, x1, y1 = codigo.getBounds()
    escala = tamanho / max(x1 - x0, y1 - y0)
    grupo = Group()
    grupo.add(codigo)
    grupo.scale(escala, escala)
    desenho = Drawing(tamanho, tamanho)
    desenho.add(grupo)
    renderPDF.draw(desenho, c, x, y)


def _fundo(c) -> None:
    c.setFillColor(_cor(FUNDO))
    c.rect(0, 0, LARGURA, ALTURA, stroke=0, fill=1)


def _cabecalho(c, secao: str, titulo: str, subtitulo: str, pagina: int) -> None:
    c.setFillColor(_cor(ROXO))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(MARGEM, 502, secao.upper())
    c.setFillColor(_cor(MUTED))
    c.setFont("Helvetica", 11)
    c.drawRightString(LARGURA - MARGEM, 502, f"{pagina} / 2")

    c.setFillColor(_cor(NAVY))
    c.setFont("Helvetica-Bold", 29)
    c.drawString(MARGEM, 460, titulo)
    c.setFillColor(_cor(TEXTO))
    c.setFont("Helvetica", 16)
    c.drawString(MARGEM, 430, subtitulo)
    c.setStrokeColor(_cor(LINHA))
    c.setLineWidth(1)
    c.line(MARGEM, 410, LARGURA - MARGEM, 410)


def _rodape(c, pagina: int) -> None:
    c.setStrokeColor(_cor(LINHA))
    c.setLineWidth(0.8)
    c.line(MARGEM, 34, LARGURA - MARGEM, 34)
    c.setFillColor(_cor(MUTED))
    c.setFont("Helvetica", 10.5)
    c.drawString(MARGEM, 17, "SinergIA 2  |  Use somente dados e documentos fictícios")
    c.drawRightString(LARGURA - MARGEM, 17, f"{pagina}")


def _quebrar_linha(texto: str, fonte: str, tamanho: float, largura: float) -> list[str]:
    from reportlab.pdfbase import pdfmetrics

    linhas: list[str] = []
    atual = ""
    for palavra in texto.split():
        candidata = f"{atual} {palavra}".strip()
        if atual and pdfmetrics.stringWidth(candidata, fonte, tamanho) > largura:
            linhas.append(atual)
            atual = palavra
        else:
            atual = candidata
    if atual:
        linhas.append(atual)
    return linhas


def _texto(
    c,
    texto: str,
    x: float,
    y: float,
    largura: float,
    *,
    tamanho: float = 16,
    entrelinha: float | None = None,
    fonte: str = "Helvetica",
    cor: str = TEXTO,
) -> float:
    entrelinha = entrelinha or tamanho * 1.35
    c.setFillColor(_cor(cor))
    c.setFont(fonte, tamanho)
    for linha in _quebrar_linha(texto, fonte, tamanho, largura):
        c.drawString(x, y, linha)
        y -= entrelinha
    return y


def _rotulo(c, texto: str, x: float, y: float, *, cor: str = ROXO) -> None:
    c.setFillColor(_cor(cor))
    c.setFont("Helvetica-Bold", 12)
    c.drawString(x, y, texto.upper())


def _passo(c, numero: str, titulo: str, descricao: str, x: float, y: float, largura: float) -> None:
    c.setFillColor(_cor(ROSA_CLARO))
    c.circle(x + 17, y + 1, 17, stroke=0, fill=1)
    c.setFillColor(_cor(ROXO))
    c.setFont("Helvetica-Bold", 15)
    c.drawCentredString(x + 17, y - 4, numero)
    c.setFillColor(_cor(NAVY))
    c.setFont("Helvetica-Bold", 18)
    c.drawString(x + 47, y + 5, titulo)
    _texto(c, descricao, x + 47, y - 17, largura - 47, tamanho=14.5, entrelinha=18)


def _url_portal(ip_sistema: str) -> str:
    bruto = (ip_sistema or "<IP_SISTEMA>").strip().rstrip("/")
    if bruto.startswith(("http://", "https://")):
        return bruto
    return f"http://{bruto}" if ":" in bruto else f"http://{bruto}:8000"


def _slide_1(c, ip_sistema: str) -> None:
    _fundo(c)
    _cabecalho(
        c,
        "Experimento presencial",
        "Do pedido à revisão, com você no controle",
        "Teste se é fácil pedir ajuda, entender a resposta e conferir um documento.",
        1,
    )

    etapas = [
        ("01", "Perguntar", "A2 responde dúvidas de trabalho e mostra a fonte."),
        ("02", "Enviar", "A1 lê um atestado fictício e organiza os dados para revisão."),
        ("03", "Avaliar", "Você confere o resultado e conta como foi a experiência."),
    ]
    xs = [MARGEM, 354, 652]
    larguras = [250, 260, 250]
    for (numero, titulo, descricao), x, largura in zip(etapas, xs, larguras, strict=True):
        c.setFillColor(_cor(ROSA_CLARO))
        c.circle(x + 25, 340, 25, stroke=0, fill=1)
        c.setFillColor(_cor(ROXO))
        c.setFont("Helvetica-Bold", 16)
        c.drawCentredString(x + 25, 335, numero)
        c.setFillColor(_cor(NAVY))
        c.setFont("Helvetica-Bold", 21)
        c.drawString(x, 292, titulo)
        _texto(c, descricao, x, 263, largura, tamanho=16, entrelinha=22)

    c.setStrokeColor(_cor(ROXO))
    c.setLineWidth(2)
    c.line(178, 340, 342, 340)
    c.line(477, 340, 640, 340)

    url_portal = _url_portal(ip_sistema)
    c.setFillColor(_cor("#FFFFFF"))
    c.roundRect(MARGEM, 105, 410, 82, 7, stroke=0, fill=1)
    c.roundRect(494, 105, 410, 82, 7, stroke=0, fill=1)
    _rotulo(c, "Endereço do sistema", MARGEM + 18, 162)
    _texto(
        c,
        url_portal,
        MARGEM + 18,
        133,
        374,
        tamanho=17.5,
        fonte="Helvetica-Bold",
        cor=NAVY,
    )
    _rotulo(c, "Atestado fictício (após login)", 512, 162, cor=VERDE)
    _texto(
        c,
        'Menu: "Gerar atestado de teste"',
        512,
        140,
        374,
        tamanho=15,
        fonte="Helvetica-Bold",
        cor=NAVY,
    )
    _texto(
        c,
        f"{url_portal}/amostras-teste",
        512,
        118,
        374,
        tamanho=12.5,
        fonte="Helvetica",
        cor=TEXTO,
    )

    c.setFillColor(_cor(VERDE_CLARO))
    c.roundRect(MARGEM, 60, LARGURA - 2 * MARGEM, 30, 5, stroke=0, fill=1)
    c.setFillColor(_cor(VERDE))
    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(
        LARGURA / 2, 70, "Use a ficha e os documentos fictícios. Não envie dados ou documentos reais."
    )
    _rodape(c, 1)
    c.showPage()


def _slide_2(c, link_formulario: str, data_sessao: str) -> None:
    _fundo(c)
    _cabecalho(
        c,
        "Sua sessão",
        "Siga os quatro passos e avalie a experiência",
        "Entre pelo IP do sistema no slide anterior. Termine respondendo ao formulário.",
        2,
    )

    _passo(c, "1", "Acesse", "Entre com a matrícula da ficha e aceite o termo de privacidade.", 68, 366, 570)
    _passo(
        c,
        "2",
        "Pergunte",
        "Faça uma pergunta sobre férias, 13º, pausas ou EPI. Confira a fonte.",
        68,
        284,
        570,
    )
    _passo(
        c,
        "3",
        "Envie a amostra",
        "Abra /amostras-teste, baixe o PDF fictício e revise os campos antes de confirmar.",
        68,
        202,
        570,
    )
    _passo(
        c,
        "4",
        "Teste os limites",
        "Combine atestado e férias; peça dado de colega e confira se o sistema recusa.",
        68,
        120,
        570,
    )

    c.setStrokeColor(_cor(LINHA))
    c.line(665, 94, 665, 380)
    _rotulo(c, "Formulário final", 676, 370)
    _desenhar_qr(c, link_formulario, 701, 202, 165)
    _texto(
        c,
        "Teste de Usabilidade – SinergIA",
        676,
        180,
        236,
        tamanho=14,
        entrelinha=18,
        fonte="Helvetica-Bold",
        cor=ROXO,
    )
    _texto(c, "Agente: A0 + A1 + A2 (Fluxo Integrado)", 676, 145, 236, tamanho=12.5, entrelinha=15)
    _texto(c, "Tarefa: Roteiro Completo (Etapas 1 a 5)", 676, 124, 236, tamanho=12.5, entrelinha=15)
    _texto(c, f"Data: {data_sessao}", 676, 103, 236, tamanho=12.5, entrelinha=15)

    c.setFillColor(_cor(VERDE_CLARO))
    c.roundRect(68, 57, 854, 27, 5, stroke=0, fill=1)
    c.setFillColor(_cor(VERDE))
    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(495, 66, "Use somente sua matrícula fictícia e documentos sintéticos")
    _rodape(c, 2)
    c.showPage()


def gerar_slides_pdf(
    destino: Path,
    *,
    ip_sistema: str = "<IP_SISTEMA>",
    link_formulario: str = URL_FORMULARIO_PADRAO,
    data_sessao: str | None = None,
) -> int:
    """Gera dois slides 16:9 para projeção na sala."""
    from reportlab.pdfgen import canvas

    destino.parent.mkdir(parents=True, exist_ok=True)
    data = data_sessao or date.today().strftime("%d/%m/%Y")

    c = canvas.Canvas(str(destino), pagesize=(LARGURA, ALTURA), pageCompression=1)
    c.setTitle("SinergIA 2 | Roteiro do teste presencial")
    c.setAuthor("Equipe SinergIA 2")
    _slide_1(c, ip_sistema)
    _slide_2(c, link_formulario, data)
    c.save()
    return 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gera dois slides 16:9 para o teste presencial do SinergIA 2."
    )
    parser.add_argument("--ip-sistema", default="<IP_SISTEMA>", help="IP/host do A0 (porta 8000).")
    parser.add_argument("--link-formulario", default=URL_FORMULARIO_PADRAO, help="URL do formulário oficial.")
    parser.add_argument(
        "--data-sessao", default=None, help="Data usada no formulário (padrão: data de geração)."
    )
    parser.add_argument(
        "--saida",
        default="docs/experimento_turma/SLIDES_TURMA.pdf",
        help="Caminho do PDF de slides.",
    )
    args = parser.parse_args(argv)

    paginas = gerar_slides_pdf(
        Path(args.saida),
        ip_sistema=args.ip_sistema,
        link_formulario=args.link_formulario,
        data_sessao=args.data_sessao,
    )
    print(f"{args.saida}: {paginas} slides")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
