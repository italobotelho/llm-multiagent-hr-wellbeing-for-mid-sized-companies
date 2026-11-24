"""Configuração comum dos testes: os serviços são alcançados por localhost."""

import os

os.environ.setdefault("DB_HOST", "localhost")
os.environ.setdefault("SMTP_HOST", "localhost")
os.environ.setdefault("AMBIENTE", "desenvolvimento")
os.environ.setdefault("CHAVE_MESTRA", "u1CBve--G95E_wwribcUrnlXcpFVSW_GepteJDwT7sg=")
