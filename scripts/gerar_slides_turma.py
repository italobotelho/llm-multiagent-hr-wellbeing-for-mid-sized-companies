"""Gera apresentação de 3 slides (16:9 widescreen, alto contraste) para projetor da sala.

Regenerável em ~2s na sala ao descobrir o IP real do servidor Linux:
    uv run --with reportlab --with qrcode --with pillow python scripts/gerar_slides_turma.py `
      --wifi-nome "SinergIA-Lab" --wifi-senha "senha" --url-portal "http://192.168.1.50:8000"
"""

from __future__ import annotations

import argparse
import io
import textwrap
from pathlib import Path

URL_FORMULARIO_PADRAO = (
    "https://docs.google.com/forms/d/e/1FAIpQLSeWEjMQJNvRxTsmJzj16q-e5b_TSKwq6O8PdpxlN6aCGRbtYw/viewform"
)


def _qr_image_reader(url: str):
    import qrcode
    from reportlab.lib.utils import ImageReader

    qr = qrcode.QRCode(border=1, box_size=10, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return ImageReader(buf)


def _barra_topo(c, w: float, h: float, titulo: str, subtitulo: str, pagina: int) -> None:
    from reportlab.lib import colors

    c.setFillColor(colors.Color(0.06, 0.09, 0.16))
    c.rect(0, h - 76, w, 76, stroke=0, fill=1)
    c.setFillColor(colors.Color(0.86, 0.15, 0.47))  # destaque SinergIA
    c.rect(0, h - 80, w, 4, stroke=0, fill=1)

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 24)
    c.drawString(36, h - 42, titulo)
    c.setFillColor(colors.Color(0.80, 0.85, 0.92))
    c.setFont("Helvetica", 13)
    c.drawString(36, h - 64, subtitulo)
    c.setFont("Helvetica-Bold", 12)
    c.drawRightString(w - 36, h - 45, f"Slide {pagina} / 3")


def _slide_1(c, w: float, h: float, horario: str) -> None:
    from reportlab.lib import colors

    _barra_topo(
        c,
        w,
        h,
        "SinergIA 2 — Experimento Presencial com a Turma",
        f"Contexto, Arquitetura em Estrela e Regra de Ouro LGPD  |  {horario}",
        1,
    )

    # Caixa esquerda: Arquitetura em estrela
    c.setFillColor(colors.Color(0.96, 0.97, 0.99))
    c.setStrokeColor(colors.Color(0.75, 0.80, 0.88))
    c.setLineWidth(1.5)
    c.roundRect(36, 130, 440, 310, 12, stroke=1, fill=1)

    c.setFillColor(colors.Color(0.06, 0.09, 0.16))
    c.setFont("Helvetica-Bold", 18)
    c.drawString(56, 410, "Arquitetura Multiagente em Estrela (sem P2P)")

    blocos = [
        ("A0 · Orquestrador", "Portal Web + LangGraph. Protege PII, roteia e une A1+A2."),
        ("A1 · Recepção/OCR", "Lê atestados sintéticos, checa divergência e escala ao RH."),
        ("A2 · Bem-Estar/RAG", "Férias, 13º, pausas NR-17 e EPIs citando fontes oficiais."),
        ("A3 + Observabilidade", "Monitoramento preventivo, Langfuse, Prometheus e Grafana."),
    ]
    y = 365
    for nome, desc in blocos:
        c.setFillColor(colors.Color(0.11, 0.16, 0.27))
        c.roundRect(56, y - 14, 155, 34, 6, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 12)
        c.drawCentredString(56 + 77.5, y - 1, nome)

        c.setFillColor(colors.Color(0.15, 0.20, 0.28))
        c.setFont("Helvetica", 11.5)
        linhas_wrap = textwrap.wrap(desc, width=38)
        for j, ln in enumerate(linhas_wrap[:2]):
            c.drawString(222, y + 3 - j * 15, ln)
        y -= 62

    # Caixa direita: O que vamos testar
    c.setFillColor(colors.Color(0.96, 0.97, 0.99))
    c.setStrokeColor(colors.Color(0.75, 0.80, 0.88))
    c.roundRect(496, 130, 428, 310, 12, stroke=1, fill=1)

    c.setFillColor(colors.Color(0.06, 0.09, 0.16))
    c.setFont("Helvetica-Bold", 18)
    c.drawString(516, 410, "O que vamos validar na prática hoje")

    pontos = [
        ("1. Uso realista (~50 pessoas):", "Fluxo humano guiado em 3 ondas, sem estresse artificial."),
        ("2. Explicabilidade:", "Fontes citadas (A2), blocos A1+A2 e recusas claras."),
        ("3. Resiliência LLM:", "Fallback em cascata automático caso haja limite 429."),
        ("4. Métricas médias:", "Latência P95, custo US$/R$, RAGAS offline e seu feedback."),
    ]
    y = 360
    for tit, sub in pontos:
        c.setFillColor(colors.Color(0.86, 0.15, 0.47))
        c.setFont("Helvetica-Bold", 13.5)
        c.drawString(516, y, tit)
        c.setFillColor(colors.Color(0.15, 0.20, 0.28))
        c.setFont("Helvetica", 12)
        c.drawString(530, y - 18, sub)
        y -= 58

    # Faixa LGPD no rodapé
    c.setFillColor(colors.Color(1.0, 0.95, 0.78))
    c.setStrokeColor(colors.Color(0.85, 0.47, 0.02))
    c.setLineWidth(2)
    c.roundRect(36, 36, w - 72, 72, 10, stroke=1, fill=1)
    c.setFillColor(colors.Color(0.45, 0.20, 0.0))
    c.setFont("Helvetica-Bold", 16)
    c.drawString(56, 78, "REGRA DE OURO (LGPD — AMBIENTE DE TESTES)")
    c.setFont("Helvetica", 13.5)
    c.drawString(
        56,
        52,
        "Use APENAS a matrícula fictícia da sua ficha impressa e os atestados sintéticos do Slide 3. Nunca envie documentos ou dados reais.",
    )
    c.showPage()


def _slide_2(c, w: float, h: float, url_portal: str, wifi_nome: str, wifi_senha: str) -> None:
    from reportlab.lib import colors

    _barra_topo(
        c,
        w,
        h,
        "Como Participar — Wi-Fi, Acesso e 3 Ondas",
        "Pegue sua ficha impressa individual (Login 10XXX e Senha 1234) e aguarde a liberação da sua onda",
        2,
    )

    # Caixa esquerda: Wi-Fi + Portal + QR
    c.setFillColor(colors.Color(0.95, 0.97, 1.0))
    c.setStrokeColor(colors.Color(0.12, 0.25, 0.45))
    c.setLineWidth(2)
    c.roundRect(36, 175, 445, 265, 12, stroke=1, fill=1)

    c.setFillColor(colors.Color(0.06, 0.09, 0.16))
    c.setFont("Helvetica-Bold", 17)
    c.drawString(54, 412, "1. Conecte-se na Rede da Sala")
    c.setFont("Helvetica-Bold", 14)
    c.drawString(54, 384, f"Wi-Fi: {wifi_nome}")
    c.drawString(54, 362, f"Senha Wi-Fi: {wifi_senha}")

    c.setFont("Helvetica-Bold", 17)
    c.drawString(54, 322, "2. Acesse o Portal SinergIA 2")
    c.setFillColor(colors.Color(0.86, 0.15, 0.47))
    c.setFont("Helvetica-Bold", 15)
    c.drawString(54, 294, url_portal)

    c.setFillColor(colors.Color(0.15, 0.20, 0.28))
    c.setFont("Helvetica", 12)
    c.drawString(54, 254, "Use o Login (10XXX) e a Senha (1234)")
    c.drawString(54, 236, "escritos na sua ficha impressa.")
    c.drawString(54, 206, "Aceite o termo LGPD e abra /chat.")

    qr_portal = _qr_image_reader(url_portal if url_portal.startswith("http") else f"http://{url_portal}")
    c.drawImage(qr_portal, 338, 196, width=128, height=128)

    # Caixa direita: 6 passos
    c.setFillColor(colors.Color(0.97, 0.97, 0.99))
    c.setStrokeColor(colors.Color(0.75, 0.80, 0.88))
    c.setLineWidth(1.5)
    c.roundRect(500, 175, 424, 265, 12, stroke=1, fill=1)

    c.setFillColor(colors.Color(0.06, 0.09, 0.16))
    c.setFont("Helvetica-Bold", 17)
    c.drawString(520, 412, "Roteiro de 6 Interações (~10–15 min)")

    etapas = [
        "1. Entrar com sua ficha (10XXX / 1234) + aceitar LGPD.",
        "2. Pergunta normativa (ex.: férias, 13º, pausas, EPI) → ver fonte.",
        "3. Pergunta composta (ex.: atestado + férias) → 2 blocos.",
        "4. Baixar atestado sintético (Slide 3), enviar e confirmar.",
        '5. Testar pedido de colega ("atestado da Carla") → recusa.',
        "6. Preencher Forms oficial (QR no Slide 3 e na ficha).",
    ]
    y = 374
    c.setFont("Helvetica", 12.5)
    c.setFillColor(colors.Color(0.12, 0.16, 0.22))
    for item in etapas:
        c.drawString(520, y, item)
        y -= 34

    # Faixa inferior: 3 Ondas cadenciadas
    ondas = [
        ("Onda A · T = 0 min", "Fichas #01 a #17 (17 pessoas)", colors.Color(0.09, 0.38, 0.26)),
        ("Onda B · T + 5 min", "Fichas #18 a #34 (17 pessoas)", colors.Color(0.11, 0.28, 0.56)),
        ("Onda C · T + 10 min", "Fichas #35 a #50 (16 pessoas)", colors.Color(0.45, 0.18, 0.45)),
    ]
    x = 36
    card_w = (w - 72 - 24) / 3.0
    for tit, desc, cor in ondas:
        c.setFillColor(cor)
        c.roundRect(x, 36, card_w, 114, 10, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 17)
        c.drawCentredString(x + card_w / 2, 112, tit)
        c.setFont("Helvetica", 14)
        c.drawCentredString(x + card_w / 2, 82, desc)
        c.setFont("Helvetica", 10.5)
        c.drawCentredString(x + card_w / 2, 54, "Cadência protege a cota TPM da Groq")
        x += card_w + 12
    c.showPage()


def _slide_3(c, w: float, h: float, link_atestados: str, link_formulario: str) -> None:
    from reportlab.lib import colors

    _barra_topo(
        c,
        w,
        h,
        "Atestados Sintéticos (Etapa 4) e Formulário Final (Etapa 6)",
        "Baixe os arquivos fictícios diretamente pela rede da sala e responda o Forms ao concluir",
        3,
    )

    # Caixa esquerda: Atestados sintéticos
    c.setFillColor(colors.Color(0.95, 0.98, 0.96))
    c.setStrokeColor(colors.Color(0.09, 0.45, 0.28))
    c.setLineWidth(2)
    c.roundRect(36, 98, 434, 342, 12, stroke=1, fill=1)

    c.setFillColor(colors.Color(0.06, 0.26, 0.16))
    c.setFont("Helvetica-Bold", 18)
    c.drawString(56, 410, "Etapa 4 — Onde baixar os atestados")

    c.setFillColor(colors.Color(0.06, 0.09, 0.16))
    c.setFont("Helvetica-Bold", 13)
    c.drawString(56, 378, link_atestados)

    qr_at = _qr_image_reader(link_atestados)
    c.drawImage(qr_at, 56, 212, width=148, height=148)

    c.setFont("Helvetica-Bold", 12.5)
    c.drawString(220, 336, "2 arquivos disponíveis na página:")
    c.setFont("Helvetica", 11.5)
    c.drawString(220, 310, "• atestado_turma_legivel.png / .pdf")
    c.drawString(230, 292, "(use este primeiro na Etapa 4)")
    c.drawString(220, 260, "• atestado_turma_ilegivel_divergente.png")
    c.drawString(230, 242, "(opcional: testa revisão humana)")

    c.setFillColor(colors.Color(0.72, 0.11, 0.11))
    c.setFont("Helvetica-Bold", 13.5)
    c.drawString(56, 170, "ATENÇÃO: NÃO USE FOTO DO SEU")
    c.drawString(56, 150, "PRÓPRIO CELULAR OU DOCUMENTO REAL!")
    c.setFillColor(colors.Color(0.20, 0.25, 0.30))
    c.setFont("Helvetica", 11.5)
    c.drawString(56, 120, "Acesse direto na LAN, sem precisar de internet.")

    # Caixa direita: Google Forms oficial
    c.setFillColor(colors.Color(0.97, 0.96, 1.0))
    c.setStrokeColor(colors.Color(0.32, 0.18, 0.62))
    c.setLineWidth(2)
    c.roundRect(490, 98, 434, 342, 12, stroke=1, fill=1)

    c.setFillColor(colors.Color(0.22, 0.12, 0.45))
    c.setFont("Helvetica-Bold", 18)
    c.drawString(510, 410, "Etapa 6 — Teste de Usabilidade – SinergIA")

    qr_fm = _qr_image_reader(link_formulario)
    c.drawImage(qr_fm, 510, 224, width=152, height=152)

    c.setFillColor(colors.Color(0.06, 0.09, 0.16))
    c.setFont("Helvetica-Bold", 13)
    c.drawString(678, 356, "O que preencher na Página 1:")
    c.setFont("Helvetica", 11.5)
    c.drawString(678, 330, "• Agente testado:")
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(686, 312, "A0 + A1 + A2 (Fluxo Integrado)")
    c.setFont("Helvetica", 11.5)
    c.drawString(678, 286, "• Tarefa realizada:")
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(686, 268, "Roteiro Completo (Etapas 1 a 5)")
    c.setFont("Helvetica", 11.5)
    c.drawString(678, 242, "• Data: 11/12/2026")
    c.drawString(678, 220, "• Participante (opcional):")
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(686, 202, "sua matrícula 10XXX (sem nome!)")

    c.setFillColor(colors.Color(0.25, 0.25, 0.35))
    c.setFont("Helvetica", 9)
    c.drawString(510, 140, f"Link curto/completo: {link_formulario[:58]}")
    c.drawString(510, 124, link_formulario[58:])

    # Rodapé
    c.setFillColor(colors.Color(0.12, 0.14, 0.18))
    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(
        w / 2,
        52,
        "Obrigado! Ao concluir o formulário, devolva ou guarde sua ficha — suas respostas ajudam na entrega final do SinergIA 2.",
    )
    c.showPage()


def gerar_slides_pdf(
    destino: Path,
    *,
    url_portal: str = "http://<SEU_IP_LAN>:8000",
    wifi_nome: str = "SinergIA-Lab",
    wifi_senha: str = "ver quadro",
    link_atestados: str | None = None,
    link_formulario: str = URL_FORMULARIO_PADRAO,
    horario: str = "Hoje 16h30–19h00",
) -> int:
    from reportlab.pdfgen import canvas

    destino.parent.mkdir(parents=True, exist_ok=True)
    # 16:9 widescreen (960 x 540 pt)
    w, h = 960.0, 540.0
    url_at = link_atestados or f"{url_portal.rstrip('/')}/amostras-teste"

    c = canvas.Canvas(str(destino), pagesize=(w, h))
    c.setTitle("SinergIA 2 — Apresentação do Experimento em Sala (3 Slides)")
    _slide_1(c, w, h, horario)
    _slide_2(c, w, h, url_portal, wifi_nome, wifi_senha)
    _slide_3(c, w, h, url_at, link_formulario)
    c.save()
    return 3


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gera apresentação em PDF (3 slides 16:9) para a sala.")
    parser.add_argument("--url-portal", default="http://<SEU_IP_LAN>:8000", help="URL do A0 na LAN.")
    parser.add_argument("--wifi-nome", default="SinergIA-Lab", help="Nome (SSID) do Wi-Fi.")
    parser.add_argument("--wifi-senha", default="ver quadro", help="Senha do Wi-Fi.")
    parser.add_argument("--link-atestados", default=None, help="URL alternativa dos atestados.")
    parser.add_argument(
        "--link-formulario", default=URL_FORMULARIO_PADRAO, help="URL do Google Forms Etapa 6."
    )
    parser.add_argument("--horario", default="Hoje 16h30–19h00", help="Faixa horária da sessão.")
    parser.add_argument(
        "--saida",
        default="scratch/kit_sala/slides_experimento_3pags.pdf",
        help="Caminho do PDF de 3 páginas.",
    )
    args = parser.parse_args(argv)

    pags = gerar_slides_pdf(
        Path(args.saida),
        url_portal=args.url_portal,
        wifi_nome=args.wifi_nome,
        wifi_senha=args.wifi_senha,
        link_atestados=args.link_atestados,
        link_formulario=args.link_formulario,
        horario=args.horario,
    )
    print(f"{args.saida}: {pags} slide(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
