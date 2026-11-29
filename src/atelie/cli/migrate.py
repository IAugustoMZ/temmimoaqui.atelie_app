"""Migrador: cria/atualiza o banco local. Único caminho que altera o esquema.

Uso: python -m atelie.cli.migrate [--db CAMINHO]
"""
import argparse
import sys
from pathlib import Path

from ..data.migrator import migrar
from ..domain.errors import ErroDeBanco
from ..paths import db_path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Aplica as migrations pendentes no banco local do ateliê.")
    ap.add_argument("--db", help="caminho do banco (padrão: pasta de dados do usuário)")
    args = ap.parse_args(argv)
    caminho = Path(args.db) if args.db else db_path()
    try:
        aplicadas = migrar(caminho)
    except ErroDeBanco as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 1
    print(f"Banco: {caminho}")
    print("Aplicadas: " + (", ".join(aplicadas) if aplicadas else "nenhuma (já está atualizado)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
