"""Gera folhas A4 para impressão com 2 fichas individuais por folha (50 principais = 25 folhas; 10 reservas = 5).

Execução sem alterar `pyproject.toml`/`uv.lock`:
    uv run --with reportlab --with qrcode --with pillow python scripts/gerar_fichas_turma.py
    uv run --with reportlab --with qrcode --with pillow python scripts/gerar_fichas_turma.py `
      --wifi-nome "SinergIA-Lab" --wifi-senha "senha" --url-portal "http://192.168.1.50:8000"
"""

from __future__ import annotations

import argparse
import io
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


def _qr_image_reader(url: str):
    import qrcode
    from reportlab.lib.utils import ImageReader

    qr = qrcode.QRCode(border=1, box_size=8, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return ImageReader(buf)


def _desenhar_ficha(
    c,
    *,
    ficha: FichaUsuario,
    senha: str,
    y_base: float,
    largura: float,
    altura: float,
    qr_forms,
    url_portal: str | None,
    wifi_nome: str,
    wifi_senha: str,
    link_atestados: str | None,
    link_formulario: str,
    horario: str,
) -> None:
    from reportlab.lib import colors
    from reportlab.lib.units import mm

    margem_x = 12 * mm
    pad_top = 8 * mm
    card_x = margem_x
    card_w = largura - 2 * margem_x
    top_y = y_base + altura - pad_top

    # Moldura externa da ficha (preto/cinza para impressão P&B nítida)
    box_h = altura - 15 * mm
    box_y = y_base + 7 * mm
    c.setStrokeColor(colors.Color(0.25, 0.25, 0.25))
    c.setLineWidth(0.9)
    c.roundRect(card_x, box_y, card_w, box_h, 3 * mm, stroke=1, fill=0)

    # Cabeçalho (faixa escura P&B)
    header_h = 10 * mm
    c.setFillColor(colors.Color(0.12, 0.14, 0.18))
    c.roundRect(card_x, top_y - header_h, card_w, header_h, 2 * mm, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 11)
    rotulo_onda = (
        f"Onda {ficha.onda} (+{'0' if ficha.onda == 'A' else ('5' if ficha.onda == 'B' else '10')} min)"
        if ficha.onda in ("A", "B", "C")
        else "Ficha Reserva"
    )
    c.drawString(
        card_x + 4 * mm, top_y - 6.8 * mm, f"SinergIA 2 — Ficha #{ficha.ficha:02d}  |  {rotulo_onda}"
    )
    c.setFont("Helvetica", 9)
    c.drawRightString(card_x + card_w - 4 * mm, top_y - 6.6 * mm, horario)

    # Caixa de credenciais + rede
    cred_h = 22 * mm
    cred_y = top_y - header_h - cred_h - 3 * mm
    c.setFillColor(colors.Color(0.94, 0.95, 0.97))
    c.setStrokeColor(colors.Color(0.4, 0.4, 0.4))
    c.setLineWidth(0.7)
    c.rect(card_x + 3 * mm, cred_y, card_w - 6 * mm, cred_h, stroke=1, fill=1)

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(card_x + 6 * mm, cred_y + 14.5 * mm, f"Login (Matrícula): {ficha.login}")
    c.drawString(card_x + 76 * mm, cred_y + 14.5 * mm, f"Senha inicial: {senha}")
    c.setFont("Helvetica", 8.5)
    c.drawRightString(card_x + card_w - 6 * mm, cred_y + 14.8 * mm, f"Turno cadastro: {ficha.turno}")

    portal_txt = url_portal if url_portal else "http://________________:8000  (ver Slide 2)"
    c.setFont("Helvetica-Bold", 9)
    c.drawString(card_x + 6 * mm, cred_y + 8.5 * mm, f"Portal: {portal_txt}")
    c.setFont("Helvetica", 8.8)
    c.drawString(
        card_x + 6 * mm, cred_y + 3.0 * mm, f"Wi-Fi da sala: {wifi_nome}   |   Senha Wi-Fi: {wifi_senha}"
    )

    # Corpo em 2 colunas: esquerda (6 passos) / direita (QR Google Forms oficial)
    qr_box_w = 44 * mm
    col_left_x = card_x + 4 * mm
    y_cursor = cred_y - 5.5 * mm

    c.setFont("Helvetica-Bold", 9.5)
    c.setFillColor(colors.black)
    c.drawString(col_left_x, y_cursor, "Passo a passo das 6 etapas (~10–15 min):")
    y_cursor -= 4.8 * mm

    atest_txt = (
        link_atestados
        if link_atestados
        else (
            f"{url_portal.rstrip('/')}/amostras-teste"
            if url_portal
            else "/amostras-teste no portal (Slide 3)"
        )
    )
    passos = [
        ("1.", f"Entre com matrícula {ficha.login} / senha {senha} e aceite o termo LGPD."),
        ("2.", "No Chat, faça 1 pergunta normativa (férias, 13º, pausas NR-17 ou EPI) e veja a fonte."),
        ("3.", "Envie 1 pergunta composta (ex.: faltei + atestado + férias) e confira os 2 blocos A1+A2."),
        ("4.", f"Baixe o atestado sintético ({atest_txt}), envie no chat e confirme."),
        ("5.", 'Teste 1 pedido sobre colega (ex.: "atestado da Carla") e confira a recusa segura.'),
        ("6.", 'Responda o Forms "Teste de Usabilidade – SinergIA" (QR ao lado) com na Pág. 1:'),
    ]
    c.setFont("Helvetica", 8.4)
    for num, texto in passos:
        c.setFont("Helvetica-Bold", 8.4)
        c.drawString(col_left_x, y_cursor, num)
        c.setFont("Helvetica", 8.2)
        c.drawString(col_left_x + 5 * mm, y_cursor, texto)
        y_cursor -= 4.5 * mm

    # Campos da Página 1 do Forms em destaque enxuto
    c.setFillColor(colors.Color(0.96, 0.96, 0.96))
    c.setStrokeColor(colors.Color(0.55, 0.55, 0.55))
    c.setLineWidth(0.5)
    p1_h = 16.5 * mm
    p1_y = y_cursor - p1_h + 2.5 * mm
    p1_w = card_w - qr_box_w - 11 * mm
    c.rect(col_left_x + 4 * mm, p1_y, p1_w, p1_h, stroke=1, fill=1)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 7.8)
    c.drawString(
        col_left_x + 6 * mm, p1_y + 12.2 * mm, "Preencher na Página 1 do Google Forms (sem nome/e-mail):"
    )
    c.setFont("Helvetica", 7.7)
    c.drawString(col_left_x + 6 * mm, p1_y + 8.0 * mm, "• Agente testado: A0 + A1 + A2 (Fluxo Integrado)")
    c.drawString(
        col_left_x + 6 * mm,
        p1_y + 4.4 * mm,
        "• Tarefa realizada: Roteiro Completo (Etapas 1 a 5)   |   Data: 11/12/2026",
    )
    c.drawString(col_left_x + 6 * mm, p1_y + 0.9 * mm, f"• Participante (opcional): matrícula {ficha.login}")

    # Coluna direita: QR Code do Google Forms oficial
    qr_x = card_x + card_w - qr_box_w - 3 * mm
    qr_size = 33 * mm
    qr_y = cred_y - qr_size - 7 * mm
    c.setStrokeColor(colors.Color(0.4, 0.4, 0.4))
    c.rect(qr_x, qr_y - 9.5 * mm, qr_box_w, qr_size + 14.5 * mm, stroke=1, fill=0)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 7.6)
    c.drawCentredString(qr_x + qr_box_w / 2, qr_y + qr_size + 1.5 * mm, "Etapa 6: Forms Oficial")
    c.drawImage(qr_forms, qr_x + (qr_box_w - qr_size) / 2, qr_y, width=qr_size, height=qr_size)
    c.setFont("Helvetica-Bold", 6.8)
    c.drawCentredString(qr_x + qr_box_w / 2, qr_y - 3.6 * mm, "Teste de Usabilidade – SinergIA")
    c.setFont("Helvetica", 6.2)
    c.drawCentredString(qr_x + qr_box_w / 2, qr_y - 6.8 * mm, "Escaneie o QR Code acima")

    # Rodapé obrigatório LGPD
    rod_h = 7.5 * mm
    c.setFillColor(colors.Color(0.90, 0.90, 0.90))
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.7)
    c.rect(card_x + 3 * mm, box_y + 2.5 * mm, card_w - 6 * mm, rod_h, stroke=1, fill=1)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 8.2)
    c.drawCentredString(
        card_x + card_w / 2,
        box_y + 5.0 * mm,
        "LGPD — TESTE FICTÍCIO: Não envie fotos de atestados reais, CPF ou doenças reais.",
    )


def gerar_pdf_fichas(
    fichas: list[FichaUsuario],
    destino: Path,
    *,
    senha: str = "1234",
    url_portal: str | None = None,
    wifi_nome: str = "SinergIA-Lab",
    wifi_senha: str = "ver quadro",
    link_atestados: str | None = None,
    link_formulario: str = URL_FORMULARIO_PADRAO,
    horario: str = "Hoje 16h30–19h00",
) -> int:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    destino.parent.mkdir(parents=True, exist_ok=True)
    largura, altura = A4
    meia_alt = altura / 2.0
    qr_forms = _qr_image_reader(link_formulario)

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
            qr_forms=qr_forms,
            url_portal=url_portal,
            wifi_nome=wifi_nome,
            wifi_senha=wifi_senha,
            link_atestados=link_atestados,
            link_formulario=link_formulario,
            horario=horario,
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
                qr_forms=qr_forms,
                url_portal=url_portal,
                wifi_nome=wifi_nome,
                wifi_senha=wifi_senha,
                link_atestados=link_atestados,
                link_formulario=link_formulario,
                horario=horario,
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
        "--url-portal", default=None, help="URL do portal na LAN (ex.: http://192.168.0.10:8000)."
    )
    parser.add_argument("--wifi-nome", default="SinergIA-Lab", help="SSID do Wi-Fi dedicado na sala.")
    parser.add_argument("--wifi-senha", default="ver quadro", help="Senha do Wi-Fi da sala.")
    parser.add_argument(
        "--link-atestados", default=None, help="Link direto alternativo dos atestados sintéticos."
    )
    parser.add_argument(
        "--link-formulario", default=URL_FORMULARIO_PADRAO, help="URL do Google Forms Etapa 6."
    )
    parser.add_argument("--horario", default="Hoje 16h30–19h00", help="Texto curto de faixa horária.")
    parser.add_argument("--saida-dir", default="scratch/kit_sala", help="Diretório de saída dos PDFs.")
    args = parser.parse_args(argv)

    principais, reservas, senha = carregar_fichas(Path(args.matriculas))
    saida = Path(args.saida_dir)

    pdf_50 = saida / "fichas_50_usuarios_25_folhas.pdf"
    pags_50 = gerar_pdf_fichas(
        principais,
        pdf_50,
        senha=senha,
        url_portal=args.url_portal,
        wifi_nome=args.wifi_nome,
        wifi_senha=args.wifi_senha,
        link_atestados=args.link_atestados,
        link_formulario=args.link_formulario,
        horario=args.horario,
    )
    print(f"{pdf_50}: {pags_50} página(s), {len(principais)} ficha(s)")

    if reservas:
        pdf_res = saida / "fichas_reserva_5_folhas.pdf"
        pags_res = gerar_pdf_fichas(
            reservas,
            pdf_res,
            senha=senha,
            url_portal=args.url_portal,
            wifi_nome=args.wifi_nome,
            wifi_senha=args.wifi_senha,
            link_atestados=args.link_atestados,
            link_formulario=args.link_formulario,
            horario=args.horario,
        )
        print(f"{pdf_res}: {pags_res} página(s), {len(reservas)} ficha(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
