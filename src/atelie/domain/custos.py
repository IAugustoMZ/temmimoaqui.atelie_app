"""Custo e preço sugerido do produto. Aritmética exata (Fraction): nunca float.

Regras (iguais às da planilha):
- custo da linha = quantidade × preço unitário da matéria-prima (preço do pacote ÷ itens do pacote);
- custo básico: produto-base soma suas linhas de matéria-prima; kit soma matérias-primas e produtos,
  e um produto dentro de kit entra pelo seu CUSTO BÁSICO (sem embalagem, sem margem);
- materiais totais = custo básico + embalagem (a embalagem do produto nunca entra no kit que o contém);
- preço = materiais ÷ (1 − indiretos% − lucro%), arredondado PARA CIMA ao múltiplo do passo;
- sem preço (receita pendente) quando materiais totais ≤ 0.
Valores monetários em centavos (Fraction); a interface arredonda só na hora de mostrar.
"""
import math
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction


@dataclass(frozen=True)
class Linha:
    """Uma linha de receita ou de embalagem: matéria-prima (com preço do pacote) OU outro produto."""
    qtd_milesimos: int
    preco_pacote_centavos: int | None = None   # matéria-prima
    qtd_pacote_milesimos: int | None = None    # matéria-prima
    produto_id: str | None = None              # produto componente (só em kit)


@dataclass(frozen=True)
class ProdutoCusto:
    id: str
    tipo: str
    indiretos_bp: int
    lucro_bp: int
    linhas: tuple[Linha, ...] = ()
    embalagem: tuple[Linha, ...] = ()


@dataclass(frozen=True)
class Resultado:
    custo_basico: Fraction
    embalagem: Fraction
    materiais: Fraction
    preco_centavos: int | None          # None = receita pendente
    lucro_liquido: Fraction | None
    margem: Fraction | None

    @property
    def pendente(self) -> bool:
        return self.preco_centavos is None


class CicloDeProdutos(ValueError):
    pass


def custo_linha(linha: Linha, custo_basico_de) -> Fraction:
    if linha.produto_id is not None:
        return Fraction(linha.qtd_milesimos, 1000) * custo_basico_de(linha.produto_id)
    return Fraction(linha.qtd_milesimos * linha.preco_pacote_centavos, linha.qtd_pacote_milesimos)


def arredondar_centavos(valor: Fraction) -> int:
    """Para exibir: centavos inteiros, metade para cima."""
    return int((Decimal(valor.numerator) / Decimal(valor.denominator)).quantize(Decimal(1), ROUND_HALF_UP))


def reais(valor: Fraction, casas: int = 2) -> Decimal:
    """Centavos exatos -> reais como Decimal com `casas` casas (para mostrar), metade para cima."""
    d = Decimal(valor.numerator) / Decimal(valor.denominator) / 100
    return d.quantize(Decimal(1).scaleb(-casas), ROUND_HALF_UP)


def preco_sugerido(materiais: Fraction, indiretos_bp: int, lucro_bp: int, passo_centavos: int) -> int | None:
    if materiais <= 0 or indiretos_bp + lucro_bp >= 10000 or passo_centavos <= 0:
        return None
    bruto = materiais / (1 - Fraction(indiretos_bp + lucro_bp, 10000))
    return math.ceil(bruto / passo_centavos) * passo_centavos


class Calculadora:
    """Calcula todos os produtos de uma vez, com memória do custo básico (kits dentro de kits)."""

    def __init__(self, produtos: dict[str, ProdutoCusto], passo_centavos: int):
        self.produtos, self.passo = produtos, passo_centavos
        self._basico: dict[str, Fraction] = {}
        self._em_calculo: set[str] = set()

    def custo_basico(self, produto_id: str) -> Fraction:
        if produto_id in self._basico:
            return self._basico[produto_id]
        if produto_id in self._em_calculo:
            raise CicloDeProdutos(produto_id)
        p = self.produtos.get(produto_id)
        if p is None:
            return Fraction(0)
        self._em_calculo.add(produto_id)
        try:
            total = sum((custo_linha(l, self.custo_basico) for l in p.linhas), Fraction(0))
        finally:
            self._em_calculo.discard(produto_id)
        self._basico[produto_id] = total
        return total

    def resultado(self, produto_id: str) -> Resultado:
        p = self.produtos[produto_id]
        basico = self.custo_basico(produto_id)
        emb = sum((custo_linha(l, self.custo_basico) for l in p.embalagem), Fraction(0))
        materiais = basico + emb
        preco = preco_sugerido(materiais, p.indiretos_bp, p.lucro_bp, self.passo)
        if preco is None:
            return Resultado(basico, emb, materiais, None, None, None)
        liquido = preco - materiais - Fraction(preco * p.indiretos_bp, 10000)
        return Resultado(basico, emb, materiais, preco, liquido, liquido / preco)

    def todos(self) -> dict[str, Resultado]:
        return {pid: self.resultado(pid) for pid in self.produtos}
