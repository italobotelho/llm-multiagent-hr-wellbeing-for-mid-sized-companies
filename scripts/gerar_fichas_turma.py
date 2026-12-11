"""Gera folhas A4 para impressão com 2 fichas individuais por folha (50 principais = 25 folhas; 10 reservas = 5).

Uso no ambiente do projeto (`reportlab` já incluído no extra `app`):
    uv run --locked --extra app python scripts/gerar_fichas_turma.py
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

URL_FORMULARIO_PADRAO = (
    "https://docs.google.com/forms/d/e/1FAIpQLSeWEjMQJNvRxTsmJzj16q-e5b_TSKwq6O8PdpxlN6aCGRbtYw/viewform"
)
CAMINHO_MATRICULAS_PADRAO = Path("docs/experimento_turma/MATRICULAS_TURMA.json")


@dataclass(frozen=True)
class FichaUsuario:
    ficha: int
    onda: str
    login: str
    turno: str
    reserva: bool = False


def carregar_fichas(
    caminho: Path = CAMINHO_MATRICULAS_PADRAO,
) -> tuple[list[FichaUsuario], list[FichaUsuario], str]:
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    senha = str(dados.get("senha_inicial_dev") or "1234")
    principais = [
        FichaUsuario(
            ficha=int(item["ficha"]),
            onda=str(item["onda"]),
            login=str(item["login"]),
            turno=str(item.get("turno") or ""),
            reserva=bool(item.get("reserva", False)),
        )
        for item in dados["participantes"]
    ]
    reservas = [
        FichaUsuario(
            ficha=int(item["ficha"]),
            onda=str(item["onda"]),
            login=str(item["login"]),
            turno=str(item.get("turno") or ""),
            reserva=bool(item.get("reserva", True)),
        )
        for item in dados.get("reservas") or []
    ]
    return principais, reservas, senha


def _desenhar_qr(c, url: str, x: float, y: float, tamanho: float) -> None:
    """Desenha o QR vetorial do Forms com o próprio ReportLab."""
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


def _desenhar_ficha(
    c,
    *,
    ficha: FichaUsuario,
    senha: str,
    y_base: float,
    largura: float,
    altura: float,
    link_formulario: str,
) -> None:
    from reportlab.lib import colors
    from reportlab.lib.units import mm

    margem_x = 12 * mm
    card_x = margem_x
    card_w = largura - 2 * margem_x
    box_y = y_base + 8 * mm
    box_h = altura - 16 * mm
    top_y = box_y + box_h
    roxo = colors.HexColor("#A21CAF")
    navy = colors.HexColor("#101828")
    texto = colors.HexColor("#344054")
    muted = colors.HexColor("#667085")
    verde_claro = colors.HexColor("#DCFCE7")
    linha = colors.HexColor("#D0D5DD")

    c.setFillColor(colors.white)
    c.setStrokeColor(linha)
    c.setLineWidth(0.8)
    c.roundRect(card_x, box_y, card_w, box_h, 4 * mm, stroke=1, fill=1)

    c.setFillColor(roxo)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(card_x + 7 * mm, top_y - 9 * mm, "SINERGIA 2  |  FICHA INDIVIDUAL")

    c.setFillColor(navy)
    c.setFont("Helvetica-Bold", 23)
    if ficha.reserva:
        rotulo = f"Ficha #{ficha.ficha:02d}  |  Reserva"
    else:
        rotulo = f"Ficha #{ficha.ficha:02d}  |  Onda {ficha.onda}"
    c.drawString(card_x + 7 * mm, top_y - 24 * mm, rotulo)
    c.setFillColor(muted)
    c.setFont("Helvetica", 10)
    c.drawString(card_x + 7 * mm, top_y - 32 * mm, "Seu acesso individual ao teste")

    cred_y = top_y - 67 * mm
    cred_h = 24 * mm
    gap = 5 * mm
    cred_w = (card_w - 14 * mm - gap) / 2
    cred_x = card_x + 7 * mm
    for x in (cred_x, cred_x + cred_w + gap):
        c.setFillColor(colors.HexColor("#F8F9FC"))
        c.setStrokeColor(linha)
        c.roundRect(x, cred_y, cred_w, cred_h, 2 * mm, stroke=1, fill=1)

    c.setFillColor(roxo)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(cred_x + 4 * mm, cred_y + 17 * mm, "MATRÍCULA / LOGIN")
    c.setFillColor(navy)
    c.setFont("Helvetica-Bold", 17)
    c.drawString(cred_x + 4 * mm, cred_y + 6 * mm, ficha.login)

    senha_x = cred_x + cred_w + gap
    c.setFillColor(roxo)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(senha_x + 4 * mm, cred_y + 17 * mm, "SENHA INICIAL")
    c.setFillColor(navy)
    c.setFont("Helvetica-Bold", 17)
    c.drawString(senha_x + 4 * mm, cred_y + 6 * mm, senha)

    c.setFillColor(texto)
    c.setFont("Helvetica", 11)
    c.drawString(card_x + 7 * mm, cred_y - 10 * mm, "Endereço do sistema: consulte o Slide 1.")
    c.drawString(
        card_x + 7 * mm, cred_y - 18 * mm, "Siga os passos do Slide 2 (atestado em /amostras-teste)."
    )

    qr_size = 33 * mm
    qr_x = card_x + card_w - 7 * mm - qr_size
    qr_y = box_y + 29 * mm
    _desenhar_qr(c, link_formulario, qr_x, qr_y, qr_size)
    c.setFillColor(roxo)
    c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(qr_x + qr_size / 2, qr_y - 5 * mm, "FORMULÁRIO")

    c.setFillColor(verde_claro)
    c.roundRect(card_x + 7 * mm, box_y + 8 * mm, card_w - 14 * mm, 11 * mm, 2 * mm, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#166534"))
    c.setFont("Helvetica-Bold", 8.5)
    c.drawCentredString(
        card_x + card_w / 2,
        box_y + 11.7 * mm,
        "Use apenas documentos fictícios. Não envie dados ou documentos reais.",
    )


def gerar_pdf_fichas(
    fichas: list[FichaUsuario],
    destino: Path,
    *,
    senha: str = "1234",
    link_formulario: str = URL_FORMULARIO_PADRAO,
) -> int:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    destino.parent.mkdir(parents=True, exist_ok=True)
    largura, altura = A4
    meia_alt = altura / 2.0
    c = canvas.Canvas(str(destino), pagesize=A4)
    c.setTitle("SinergIA 2 — Fichas Individuais de Teste")
    paginas = 0

    for idx in range(0, len(fichas), 2):
        paginas += 1
        par = fichas[idx : idx + 2]
        # Metade superior
        _desenhar_ficha(
            c,
            ficha=par[0],
            senha=senha,
            y_base=meia_alt,
            largura=largura,
            altura=meia_alt,
            link_formulario=link_formulario,
        )
        # Linha tracejada de corte ao meio
        c.saveState()
        c.setStrokeColor(colors.Color(0.45, 0.45, 0.45))
        c.setLineWidth(0.7)
        c.setDash(4, 4)
        c.line(10, meia_alt, largura - 10, meia_alt)
        c.setFont("Helvetica", 7)
        c.setFillColor(colors.Color(0.45, 0.45, 0.45))
        c.drawCentredString(largura / 2, meia_alt + 2, "- - - -  recortar aqui  - - - -")
        c.restoreState()

        # Metade inferior (se houver)
        if len(par) > 1:
            _desenhar_ficha(
                c,
                ficha=par[1],
                senha=senha,
                y_base=0.0,
                largura=largura,
                altura=meia_alt,
                link_formulario=link_formulario,
            )
        c.showPage()
    c.save()
    return paginas


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gera 25 folhas A4 (50 fichas) + 5 folhas reserva (10 fichas)."
    )
    parser.add_argument(
        "--matriculas", default=str(CAMINHO_MATRICULAS_PADRAO), help="JSON das matrículas validadas."
    )
    parser.add_argument(
        "--link-formulario", default=URL_FORMULARIO_PADRAO, help="URL do Google Forms Etapa 6."
    )
    parser.add_argument("--saida-dir", default="scratch/kit_sala", help="Diretório de saída dos PDFs.")
    args = parser.parse_args(argv)

    principais, reservas, senha = carregar_fichas(Path(args.matriculas))
    saida = Path(args.saida_dir)

    pdf_50 = saida / "fichas_50_usuarios_25_folhas.pdf"
    pags_50 = gerar_pdf_fichas(
        principais,
        pdf_50,
        senha=senha,
        link_formulario=args.link_formulario,
    )
    print(f"{pdf_50}: {pags_50} página(s), {len(principais)} ficha(s)")

    if reservas:
        pdf_res = saida / "fichas_reserva_5_folhas.pdf"
        pags_res = gerar_pdf_fichas(
            reservas,
            pdf_res,
            senha=senha,
            link_formulario=args.link_formulario,
        )
        print(f"{pdf_res}: {pags_res} página(s), {len(reservas)} ficha(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
