"""Usuários e trilha de auditoria em SQLite."""
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from werkzeug.security import check_password_hash, generate_password_hash

SENHA_MINIMA = 8
_HASH_FALSO = generate_password_hash(secrets.token_hex(16))
_TABELAS = """
CREATE TABLE IF NOT EXISTS usuarios (login TEXT PRIMARY KEY, senha TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS execucoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT, usuario TEXT NOT NULL, rotina TEXT NOT NULL,
    linhas INTEGER NOT NULL, inicio TEXT NOT NULL, fim TEXT, situacao TEXT NOT NULL DEFAULT 'em andamento'
);
"""


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Banco:
    def __init__(self, caminho: Path | str):
        self._caminho = caminho
        with closing(self._conectar()) as conn:
            conn.executescript(_TABELAS)

    def _conectar(self) -> sqlite3.Connection:
        return sqlite3.connect(self._caminho)

    def _gravar(self, sql: str, valores: tuple) -> int:
        with closing(self._conectar()) as conn, conn:
            return conn.execute(sql, valores).lastrowid

    def criar_usuario(self, login: str, senha: str) -> None:
        if len(senha) < SENHA_MINIMA:
            raise ValueError(f"A senha precisa ter ao menos {SENHA_MINIMA} caracteres.")
        self._gravar("INSERT INTO usuarios VALUES (?, ?)", (login, generate_password_hash(senha)))

    def autenticar(self, login: str, senha: str) -> bool:
        with closing(self._conectar()) as conn:
            linha = conn.execute("SELECT senha FROM usuarios WHERE login = ?", (login,)).fetchone()
        return check_password_hash(linha[0] if linha else _HASH_FALSO, senha) and linha is not None

    def iniciar(self, usuario: str, rotina: str, linhas: int) -> int:
        return self._gravar("INSERT INTO execucoes (usuario, rotina, linhas, inicio) VALUES (?, ?, ?, ?)",
                            (usuario, rotina, linhas, _agora()))

    def concluir(self, execucao: int, situacao: str) -> None:
        self._gravar("UPDATE execucoes SET fim = ?, situacao = ? WHERE id = ?", (_agora(), situacao, execucao))

    def historico(self) -> pd.DataFrame:
        with closing(self._conectar()) as conn:
            return pd.read_sql_query("SELECT * FROM execucoes ORDER BY id DESC LIMIT 500", conn)
