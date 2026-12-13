"""Regras do produto (base ou kit): validação e modelos. Dinheiro em centavos, % em pontos-base."""
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction

from .errors import ErroDeValidacao
from .materia_prima import chave_nome, limpar_nome
from .money import _normalizar_numero, parse_percentual_bp

NOME_MIN, NOME_MAX = 2, 120
TIPOS = ("base", "kit")
ROTULO_TIPO = {"base": "Produto-base", "kit": "Kit"}
APRESENTACOES = ("individual", "kit")
ROTULO_APRESENTACAO = {"individual": "Individual", "kit": "Kit"}
ARREDONDAMENTO_PADRAO_CENTAVOS = 50


@dataclass(frozen=True)
class Produto:
    id: str
    nome: str
    tipo: str
    indiretos_bp: int
    lucro_bp: int
    ativo: bool
    versao: int
    criado_em: str
    atualizado_em: str


@dataclass(frozen=True)
class DadosProduto:
    """Dados já validados e normalizados, prontos para gravar."""
    nome: str
    nome_chave: str
    tipo: str
    indiretos_bp: int
    lucro_bp: int


def validar(nome: str, tipo: str, indiretos: str, lucro: str) -> DadosProduto:
    nome = limpar_nome(nome)
    if len(nome) < NOME_MIN:
        raise ErroDeValidacao("PR_DADOS_INVALIDOS", f"O nome precisa ter ao menos {NOME_MIN} letras.", "nome")
    if len(nome) > NOME_MAX:
        raise ErroDeValidacao("PR_DADOS_INVALIDOS", f"O nome pode ter no máximo {NOME_MAX} caracteres.", "nome")
    if tipo not in TIPOS:
        raise ErroDeValidacao("PR_DADOS_INVALIDOS", "Escolha o tipo: Produto-base ou Kit.", "tipo")
    ind = parse_percentual_bp(indiretos, "indiretos", "o percentual de indiretos")
    luc = parse_percentual_bp(lucro, "lucro", "o percentual de lucro")
    if ind + luc >= 10000:
        raise ErroDeValidacao("PR_DADOS_INVALIDOS",
                              "Indiretos + lucro precisam somar menos de 100%, senão não há preço possível.", "lucro")
    return DadosProduto(nome, chave_nome(nome), tipo, ind, luc)


def validar_quantidade(texto: str) -> int:
    d = Decimal(_normalizar_numero(texto, "quantidade", "a quantidade"))
    if d != d.quantize(Decimal("0.0001")):
        raise ErroDeValidacao("PR_DADOS_INVALIDOS", "A quantidade deve ter no máximo 4 casas decimais.", "quantidade")
    q = Fraction(d * 1000)
    if q <= 0:
        raise ErroDeValidacao("PR_DADOS_INVALIDOS", "A quantidade deve ser maior que zero.", "quantidade")
    return q


def validar_arredondamento(texto: str) -> int:
    """Passo de arredondamento em R$ (`0,50`) -> centavos (> 0)."""
    from .money import parse_centavos
    c = parse_centavos(texto, "arredondamento", "o múltiplo de arredondamento")
    if c <= 0:
        raise ErroDeValidacao("PR_DADOS_INVALIDOS", "O múltiplo de arredondamento deve ser maior que zero.",
                              "arredondamento")
    return c


@dataclass(frozen=True)
class LinhaReceita:
    """Linha de receita lida do banco: matéria-prima OU outro produto (só em kit)."""
    id: str
    produto_id: str
    materia_prima_id: str | None
    produto_componente_id: str | None
    nome: str
    unidade: str
    qtd_milesimos: int
    preco_pacote_centavos: int | None
    qtd_pacote_milesimos: int | None
    ativo: bool

    @property
    def e_produto(self) -> bool:
        return self.produto_componente_id is not None


@dataclass(frozen=True)
class LinhaEmbalagem:
    id: str
    produto_id: str
    apresentacao: str
    materia_prima_id: str
    nome: str
    unidade: str
    qtd_milesimos: int
    preco_pacote_centavos: int
    qtd_pacote_milesimos: int
    ativo: bool
    observacao: str = ""
