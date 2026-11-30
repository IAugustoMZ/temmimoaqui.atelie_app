"""Método de entrada do X11: por que o app não usa o do sistema (ibus).

No Linux, o Tk pergunta ao método de entrada (`XMODIFIERS=@im=ibus`) a cada janela criada, e cada widget do Tk é
uma janela. Medido nesta máquina: 214 ms POR WIDGET com `@im=ibus`, contra 0,4 ms com `@im=local` — o app levava
~10 s para abrir e ~9 s para trocar de tela. `@im=local` é o método embutido na própria biblioteca X: a composição
de acentos continua funcionando (teclas mortas + letra: á é ã õ ê, e o ç), conferido com o teclado ABNT2.
O que se perde, só dentro deste app: teclados de entrada do ibus (chinês, japonês, seletor de emoji...).
Quem precisar deles roda com `ATELIE_USAR_IBUS=1`.
"""
import os
import sys


def ajustar() -> None:
    """Chamar ANTES de criar qualquer janela Tk (o X lê `XMODIFIERS` ao abrir a conexão)."""
    if sys.platform.startswith("linux") and not os.environ.get("ATELIE_USAR_IBUS"):
        os.environ["XMODIFIERS"] = "@im=local"
