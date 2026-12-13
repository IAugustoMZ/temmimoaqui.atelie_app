"""Dinheiro e quantidades exatos: centavos (int) e milésimos (int). Nunca float."""
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

from .errors import ErroDeValidacao

_NUM = re.compile(r"^\d+([.,]\d+)?$")


def _normalizar_numero(texto: str, campo: str, rotulo: str) -> str:
    """Aceita `78,99`, `78.99`, `1.234,56`, `R$ 1.234,56`. Devolve string com ponto decimal."""
    t = (texto or "").strip().replace("R$", "").replace(" ", "").replace(" ", "")
    if not t:
        raise ErroDeValidacao("MP_DADOS_INVALIDOS", f"Informe {rotulo}.", campo)
    if "," in t:
        t = t.replace(".", "").replace(",", ".")  # 1.234,56 -> 1234.56
    elif t.count(".") > 1 or re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")  # 1.234 ou 1.234.567 -> milhares
    if not _NUM.match(t):
        raise ErroDeValidacao("MP_DADOS_INVALIDOS", f"{rotulo.capitalize()} não é um número válido.", campo)
    return t


def parse_centavos(texto: str, campo: str = "preco", rotulo: str = "o preço do pacote") -> int:
    d = Decimal(_normalizar_numero(texto, campo, rotulo))
    if d != d.quantize(Decimal("0.01")):
        raise ErroDeValidacao("MP_DADOS_INVALIDOS", "O preço deve ter no máximo 2 casas decimais.", campo)
    return int(d * 100)


def parse_milesimos(texto: str, campo: str = "quantidade", rotulo: str = "a quantidade de itens") -> int:
    d = Decimal(_normalizar_numero(texto, campo, rotulo))
    if d != d.quantize(Decimal("0.001")):
        raise ErroDeValidacao("MP_DADOS_INVALIDOS", "A quantidade deve ter no máximo 3 casas decimais.", campo)
    return int(d * 1000)


def preco_unitario(preco_centavos: int, qtd_milesimos: int) -> Decimal:
    """Preço por unidade em R$, 4 casas (como a planilha): (centavos/100) / (milésimos/1000)."""
    if qtd_milesimos <= 0:
        raise ValueError("quantidade deve ser > 0")
    return (Decimal(preco_centavos) * 10 / Decimal(qtd_milesimos)).quantize(Decimal("0.0001"), ROUND_HALF_UP)


def _pt(s: str) -> str:
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_brl(centavos: int) -> str:
    return "R$ " + _pt(f"{Decimal(centavos) / 100:,.2f}")


def fmt_brl4(valor: Decimal) -> str:
    return "R$ " + _pt(f"{valor:,.4f}")


def fmt_qtd(milesimos: int) -> str:
    """1000 -> '1'; 33 -> '0,033'; 1500 -> '1,5'."""
    valor = Fraction(milesimos)
    d = Decimal(valor.numerator) / Decimal(valor.denominator * 1000)
    s = f"{d:f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s.replace(".", ",")


def centavos_para_campo(centavos: int) -> str:
    return f"{Decimal(centavos) / 100:.2f}".replace(".", ",")


def parse_percentual_bp(texto: str, campo: str, rotulo: str) -> int:
    """`20`, `20,5`, `20%` -> pontos-base (2000, 2050, 2000). Até 2 casas; de 0 a 100 (exclusive o teto é do produto)."""
    d = Decimal(_normalizar_numero((texto or "").replace("%", ""), campo, rotulo))
    if d != d.quantize(Decimal("0.01")):
        raise ErroDeValidacao("PR_DADOS_INVALIDOS", f"{rotulo.capitalize()} deve ter no máximo 2 casas decimais.", campo)
    return int(d * 100)


def fmt_percentual(bp: int) -> str:
    """2000 -> '20'; 2050 -> '20,5'; 1234 -> '12,34'."""
    s = f"{Decimal(bp) / 100:f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s.replace(".", ",")
