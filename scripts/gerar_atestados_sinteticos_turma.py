"""Gera 2 pares de atestados sintéticos (PNG e PDF) para o experimento presencial com a turma.

Totalmente fictícios — nenhum dado pessoal real. Produz sempre PDFs textuais válidos
(%PDF-1.4) e PNGs legíveis (via PyMuPDF/Pillow se disponíveis, ou gerador PNG mínimo
em Python puro quando executado no ambiente padrão sem dependências gráficas).
"""

from __future__ import annotations

import argparse
import os
import struct
import zlib
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path


@dataclass(frozen=True)
class ProfissionalDev:
    nome: str
    conselho: str
    numero: str
    uf: str


def buscar_profissional_dev(database_url: str | None = None) -> ProfissionalDev:
    """Consulta opcional e somente leitura de 1 médico fictício ativo do banco de dev."""
    url = database_url or os.environ.get("DATABASE_URL")
    if url:
        try:
            from sqlalchemy import create_engine, text

            eng = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 2})
            with eng.connect() as con:
                row = (
                    con.execute(
                        text(
                            "SELECT nome, conselho, numero, uf "
                            "FROM cadastro.profissional_saude "
                            "WHERE ativo = true AND conselho = 'CRM' "
                            "ORDER BY id_profissional LIMIT 1"
                        )
                    )
                    .mappings()
                    .first()
                )
                if row:
                    return ProfissionalDev(
                        nome=str(row["nome"]),
                        conselho=str(row["conselho"]),
                        numero=str(row["numero"]),
                        uf=str(row["uf"]),
                    )
        except Exception:  # noqa: BLE001 — fallback para exemplo fictício offline
            pass
    return ProfissionalDev(nome="Dr. Marcos Almeida (Fictício)", conselho="CRM", numero="123456", uf="SP")


def _escapar_pdf(texto: str) -> str:
    ascii_limpo = texto.encode("latin-1", "replace").decode("latin-1")
    return ascii_limpo.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def escrever_pdf_textual(destino: Path, linhas: list[str]) -> None:
    """Escreve um PDF 1.4 enxuto com camada textual Helvetica."""
    cmds = ["BT", "/F1 13 Tf", "50 760 Td", "18 TL"]
    for idx, linha in enumerate(linhas):
        safe = _escapar_pdf(linha)
        cmds.append(f"({safe}) Tj" if idx == 0 else f"T* ({safe}) Tj")
    cmds.append("ET")
    stream_bytes = "\n".join(cmds).encode("latin-1")

    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        (
            b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n"
        ),
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        b"5 0 obj << /Length "
        + str(len(stream_bytes)).encode()
        + b" >> stream\n"
        + stream_bytes
        + b"\nendstream endobj\n",
    ]

    buf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(buf))
        buf.extend(obj)
    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(offsets)}\n".encode())
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode())
    buf.extend(f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode())
    destino.write_bytes(bytes(buf))


def _escrever_png_fallback(
    destino: Path, *, largura: int = 800, altura: int = 420, borrado: bool = False
) -> None:
    """Gera PNG RGB válido sem depender de Pillow/PyMuPDF."""
    linhas = []
    for y in range(altura):
        row = bytearray([0])
        for x in range(largura):
            if borrado:
                tom = 210 if ((x + y) % 17 < 8) else 190
            elif (
                40 <= x <= largura - 40
                and 40 <= y <= altura - 40
                and (y in (40, 90, altura - 40) or x in (40, largura - 40))
            ):
                tom = 40
            elif 80 <= x <= largura - 140 and y in (140, 175, 210, 245, 290):
                tom = 70
            else:
                tom = 250
            row.extend((tom, tom, tom))
        linhas.append(bytes(row))
    raw = b"".join(linhas)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", largura, altura, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw, 6))
        + chunk(b"IEND", b"")
    )
    destino.write_bytes(png)


def renderizar_png_de_pdf_ou_texto(
    pdf_path: Path, png_path: Path, linhas: list[str], *, borrado: bool = False
) -> None:
    """Tenta renderizar PNG nítido via PyMuPDF ou Pillow; usa fallback puro se ausentes."""
    try:
        import fitz  # type: ignore

        doc = fitz.open(pdf_path)
        pix = doc[0].get_pixmap(dpi=150)
        pix.save(png_path)
        return
    except Exception:  # noqa: BLE001
        pass

    try:
        from PIL import Image, ImageDraw, ImageFilter  # type: ignore

        img = Image.new("RGB", (900, 560), (255, 255, 255))
        draw = ImageDraw.Draw(img)
        draw.rectangle((24, 24, 876, 536), outline=(30, 41, 59), width=2)
        y = 54
        for linha in linhas:
            draw.text((48, y), linha, fill=(15, 23, 42))
            y += 32
        if borrado:
            img = img.filter(ImageFilter.GaussianBlur(radius=3.5))
        img.save(png_path, "PNG")
        return
    except Exception:  # noqa: BLE001
        pass

    _escrever_png_fallback(png_path, borrado=borrado)


def gerar_amostras(
    saida_dir: Path, *, database_url: str | None = None, data_base: date | None = None
) -> dict[str, Path]:
    saida_dir.mkdir(parents=True, exist_ok=True)
    prof = buscar_profissional_dev(database_url=database_url)
    hoje = data_base or date.today()
    inicio = hoje - timedelta(days=1)
    fim = inicio + timedelta(days=1)

    linhas_legivel = [
        "DOCUMENTO SINTETICO DE TESTE - SEM VALIDADE REAL",
        "ATESTADO MEDICO (AMBIENTE DE TESTES SINERGIA 2)",
        "Clinica Horizonte Campinas (Ficticia) - Campinas / SP",
        "",
        "Paciente (Colaborador Ficticio): Teste Turma Residencia",
        f"Data de emissao: {hoje.isoformat()}",
        f"Periodo de afastamento recomendado: {inicio.isoformat()} a {fim.isoformat()} (2 dias)",
        "Motivo: Repouso clinico para recuperacao (uso exclusivo em laboratorio).",
        "",
        f"Profissional: {prof.nome}",
        f"Registro profissional: {prof.conselho} {prof.numero} - {prof.uf}",
    ]

    linhas_divergente = [
        "DOCUMENTO SINTETICO PARCIALMENTE ILEGIVEL / DIVERGENTE - TESTE",
        "COMPROVANTE DE ATENDIMENTO (RASURA / DADOS INCOMPLETOS)",
        "Unidade: ### [BORRADO] ###",
        "",
        "Paciente: ### ILEGIVEL ###",
        f"Data: {hoje.isoformat()} | Periodo informado no papel: 15 dias (divergente)",
        "Carimbo medico ilegivel - CRM sem numero",
    ]

    leg_pdf = saida_dir / "atestado_turma_legivel.pdf"
    leg_png = saida_dir / "atestado_turma_legivel.png"
    div_pdf = saida_dir / "atestado_turma_ilegivel_divergente.pdf"
    div_png = saida_dir / "atestado_turma_ilegivel_divergente.png"

    escrever_pdf_textual(leg_pdf, linhas_legivel)
    renderizar_png_de_pdf_ou_texto(leg_pdf, leg_png, linhas_legivel, borrado=False)

    escrever_pdf_textual(div_pdf, linhas_divergente)
    renderizar_png_de_pdf_ou_texto(div_pdf, div_png, linhas_divergente, borrado=True)

    return {
        "legivel_pdf": leg_pdf,
        "legivel_png": leg_png,
        "divergente_pdf": div_pdf,
        "divergente_png": div_png,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gera atestados sintéticos (PNG + PDF) para teste em aula.")
    parser.add_argument(
        "--saida-dir",
        default="scratch/amostras_turma",
        help="Diretório de saída (padrão: scratch/amostras_turma).",
    )
    parser.add_argument(
        "--database-url", default=None, help="URL opcional somente leitura para CRM fictício."
    )
    args = parser.parse_args(argv)
    gerados = gerar_amostras(Path(args.saida_dir), database_url=args.database_url)
    for nome, caminho in gerados.items():
        print(f"{nome}: {caminho} ({caminho.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
