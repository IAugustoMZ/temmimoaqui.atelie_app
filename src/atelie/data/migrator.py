"""Migrador: o ÚNICO caminho que altera o esquema. Executado por um usuário autorizado.

Local (SQLite): o dono do arquivo do banco. No Azure SQL: o principal `db_migrator`,
enquanto o app usa um principal sem DDL. O app nunca chama este módulo.
"""
import getpass
import hashlib
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from ..domain.errors import ErroDeBanco

MIGRATIONS_DIR = Path(__file__).parent / "migrations"


def arquivos(dialeto: str = "sqlite") -> list[tuple[int, str, Path]]:
    achados = []
    for p in sorted((MIGRATIONS_DIR / dialeto).glob("*.sql")):
        m = re.match(r"^(\d{4})_(.+)\.sql$", p.name)
        if m:
            achados.append((int(m[1]), m[2], p))
    versoes = [v for v, _, _ in achados]
    if versoes != list(range(len(versoes))):
        raise ErroDeBanco(f"Migrations fora de sequência em {dialeto}: {versoes}")
    return achados


def _comandos(sql: str):
    buf = ""
    for linha in sql.splitlines():
        buf += linha + "\n"
        if sqlite3.complete_statement(buf):
            if buf.strip():
                yield buf.strip()
            buf = ""
    if buf.strip() and not all(l.strip().startswith("--") or not l.strip() for l in buf.splitlines()):
        raise ErroDeBanco("Migration termina com comando incompleto.")


def migrar(caminho: Path, usuario: str | None = None) -> list[str]:
    """Aplica as migrations pendentes. Devolve a lista das aplicadas."""
    caminho = Path(caminho)
    usuario = usuario or getpass.getuser()
    caminho.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if caminho.exists() and caminho.stat().st_uid != os.getuid():
        raise ErroDeBanco("Somente o usuário dono do arquivo do banco pode rodar o migrador.")
    novo = not caminho.exists()
    con = sqlite3.connect(caminho, isolation_level=None, timeout=10)
    if novo:
        os.chmod(caminho, 0o600)
    con.execute("PRAGMA foreign_keys = ON")
    aplicadas = []
    try:
        tem = con.execute("SELECT 1 FROM sqlite_master WHERE name = 'schema_migrations'").fetchone()
        ja = {v: c for v, c in con.execute("SELECT versao, checksum FROM schema_migrations")} if tem else {}
        for versao, nome, arq in arquivos("sqlite"):
            sql = arq.read_text(encoding="utf-8")
            checksum = hashlib.sha256(sql.encode()).hexdigest()
            if versao in ja:
                if ja[versao] != checksum:
                    raise ErroDeBanco(f"A migration {versao:04d}_{nome} já aplicada foi alterada. Crie uma nova.")
                continue
            con.execute("BEGIN EXCLUSIVE")  # trava: só um migrador por vez
            try:
                for cmd in _comandos(sql):
                    con.execute(cmd)
                con.execute("INSERT INTO schema_migrations VALUES (?, ?, ?, ?, ?)",
                            (versao, nome, checksum,
                             datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3], usuario))
                con.execute("COMMIT")
            except BaseException:
                if con.in_transaction:
                    con.execute("ROLLBACK")
                raise
            aplicadas.append(f"{versao:04d}_{nome}")
    finally:
        con.close()
    return aplicadas
