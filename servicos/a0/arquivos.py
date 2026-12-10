"""Anexos enviados pelas pessoas (orquestracao.arquivo + volume `arquivos`).

Aceita JPG, PNG, WEBP e PDF até `tamanho_max_arquivo_mb`. SVG enviado por pessoas é recusado
(pode conter script); os SVG do histórico de demonstração foram gerados pelo próprio seed.
"""

from __future__ import annotations

import hashlib
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile
from fastapi.responses import FileResponse
from sinergia_comum import tempo
from sinergia_comum.config import carregar

from . import bd, parametros

TIPOS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "application/pdf": ".pdf"}


def salvar(arquivo: UploadFile, id_usuario: int) -> dict:
    mime = (arquivo.content_type or "").lower()
    if mime not in TIPOS:
        raise HTTPException(400, "Envie uma foto (JPG, PNG, WEBP) ou um PDF.")
    dados = arquivo.file.read()
    limite = parametros.obter("tamanho_max_arquivo_mb", 10) * 1024 * 1024
    if not dados:
        raise HTTPException(400, "O arquivo está vazio.")
    if len(dados) > limite:
        raise HTTPException(400, f"O arquivo passa de {limite // (1024 * 1024)} MB.")
    agora = tempo.agora()
    rel = f"{agora:%Y/%m}/{uuid.uuid4().hex}{TIPOS[mime]}"
    destino = Path(carregar().pasta_arquivos) / rel
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(dados)
    return bd.linha(
        """INSERT INTO orquestracao.arquivo (caminho, nome_original, mime, tamanho, sha256, enviado_por)
                       VALUES (:c, :n, :m, :t, :s, :u) RETURNING *""",
        c=rel,
        n=(arquivo.filename or "anexo")[:200],
        m=mime,
        t=len(dados),
        s=hashlib.sha256(dados).hexdigest(),
        u=id_usuario,
    )


def servir(id_arquivo: int) -> FileResponse:
    a = bd.linha("SELECT * FROM orquestracao.arquivo WHERE id_arquivo = :i", i=id_arquivo)
    if not a:
        raise HTTPException(404, "Arquivo não encontrado.")
    caminho = Path(carregar().pasta_arquivos) / a["caminho"]
    if not caminho.is_file():
        raise HTTPException(404, "O arquivo não está mais no volume.")
    r = FileResponse(caminho, media_type=a["mime"])
    r.headers["Content-Security-Policy"] = (
        "sandbox; default-src 'none'; img-src 'self'; style-src 'unsafe-inline'"
    )
    r.headers["Cache-Control"] = "private, max-age=300"
    return r
