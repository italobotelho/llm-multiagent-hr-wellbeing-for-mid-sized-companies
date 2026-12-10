"""Histórico local do agente simulado (SQLite no volume agentes_sim_dados).

Tabelas: tarefas (últimas 500 TAREFAs com o RESULTADO e a resposta do A0) e estado (token,
situação do cadastro, modo, atraso, variantes padrão, último sinal).
"""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

FUSO = ZoneInfo("America/Sao_Paulo")
LIMITE = 500


def agora() -> str:
    return datetime.now(FUSO).isoformat(timespec="seconds")


class Armazem:
    def __init__(self, caminho: str):
        Path(caminho).parent.mkdir(parents=True, exist_ok=True)
        self.con = sqlite3.connect(caminho, check_same_thread=False)
        self.con.row_factory = sqlite3.Row
        self.trava = threading.Lock()
        with self.trava:
            self.con.executescript("""
                CREATE TABLE IF NOT EXISTS tarefas (
                  id_mensagem TEXT PRIMARY KEY, recebida_em TEXT NOT NULL, acao TEXT NOT NULL, id_caso INTEGER,
                  id_colaborador INTEGER, status TEXT NOT NULL, modo TEXT NOT NULL, variante TEXT,
                  tarefa TEXT NOT NULL, resultado TEXT, enviado_em TEXT, resposta_a0 TEXT,
                  arquivo_mime TEXT, arquivo BLOB, arquivo_status TEXT);
                CREATE TABLE IF NOT EXISTS estado (chave TEXT PRIMARY KEY, valor TEXT);
            """)
            self.con.commit()

    # ---------------------------------------------------------------- estado
    def get(self, chave: str, padrao=None):
        with self.trava:
            r = self.con.execute("SELECT valor FROM estado WHERE chave = ?", (chave,)).fetchone()
        return json.loads(r["valor"]) if r else padrao

    def set(self, chave: str, valor) -> None:
        with self.trava:
            self.con.execute(
                "INSERT INTO estado (chave, valor) VALUES (?, ?) ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor",
                (chave, json.dumps(valor)),
            )
            self.con.commit()

    # ---------------------------------------------------------------- tarefas
    def nova(self, tarefa: dict, modo: str) -> None:
        ctx = tarefa.get("contexto") or {}
        with self.trava:
            self.con.execute(
                """INSERT OR IGNORE INTO tarefas (id_mensagem, recebida_em, acao, id_caso, id_colaborador, status, modo, tarefa)
                                VALUES (?, ?, ?, ?, ?, 'pendente', ?, ?)""",
                (
                    tarefa["id_mensagem"],
                    agora(),
                    tarefa["acao"],
                    (tarefa.get("correlacao") or {}).get("id_caso"),
                    ctx.get("id_colaborador"),
                    modo,
                    json.dumps(tarefa, ensure_ascii=False),
                ),
            )
            self.con.execute(
                "DELETE FROM tarefas WHERE id_mensagem NOT IN (SELECT id_mensagem FROM tarefas ORDER BY recebida_em DESC LIMIT ?)",
                (LIMITE,),
            )
            self.con.commit()

    def atualizar(self, id_mensagem: str, **campos) -> None:
        if not campos:
            return
        valores = [
            json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v for v in campos.values()
        ]
        with self.trava:
            self.con.execute(
                f"UPDATE tarefas SET {', '.join(f'{k} = ?' for k in campos)} WHERE id_mensagem = ?",
                (*valores, id_mensagem),
            )
            self.con.commit()

    def obter(self, id_mensagem: str) -> dict | None:
        with self.trava:
            r = self.con.execute("SELECT * FROM tarefas WHERE id_mensagem = ?", (id_mensagem,)).fetchone()
        return self._dict(r) if r else None

    def listar(self, limite: int = 100) -> list[dict]:
        with self.trava:
            linhas = self.con.execute(
                """SELECT id_mensagem, recebida_em, acao, id_caso, id_colaborador, status, modo, variante,
                                         enviado_em, arquivo_status FROM tarefas ORDER BY recebida_em DESC, rowid DESC LIMIT ?""",
                (limite,),
            ).fetchall()
        return [dict(r) for r in linhas]

    def pendentes(self) -> int:
        with self.trava:
            return self.con.execute("SELECT count(*) FROM tarefas WHERE status = 'pendente'").fetchone()[0]

    def limpar(self) -> None:
        with self.trava:
            self.con.execute("DELETE FROM tarefas")
            self.con.commit()

    @staticmethod
    def _dict(r: sqlite3.Row) -> dict:
        d = dict(r)
        for k in ("tarefa", "resultado", "resposta_a0"):
            if d.get(k):
                d[k] = json.loads(d[k])
        return d
