"""Abre o app: python -m atelie"""
import sys

from .domain.errors import ErroDeBanco


def main() -> int:
    from .data.database import Banco
    from .data.materia_prima_repo import MateriaPrimaRepo
    from .data.produto_repo import ProdutoRepo
    from .paths import db_path
    from .services.materia_prima_service import MateriaPrimaService
    from .services.produto_service import ProdutoService

    try:
        banco = Banco(db_path())
    except ErroDeBanco as e:
        _erro(str(e))
        return 2
    from .ui.app import App
    App(MateriaPrimaService(MateriaPrimaRepo(banco)), ProdutoService(ProdutoRepo(banco)), aquecer=True).mainloop()
    banco.fechar()
    return 0


def _erro(msg: str):
    print(f"Tem Mimo Aqui: {msg}", file=sys.stderr)
    try:
        import tkinter as tk
        from tkinter import messagebox

        from .ui import entrada
        entrada.ajustar()
        r = tk.Tk(); r.withdraw()
        messagebox.showerror("Tem Mimo Aqui · Ateliê", msg)
        r.destroy()
    except Exception:
        pass


if __name__ == "__main__":
    sys.exit(main())
