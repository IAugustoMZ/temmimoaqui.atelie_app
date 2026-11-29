"""Regras da matéria-prima: normalização, validação e modelos."""
import re
import unicodedata
from dataclasses import dataclass
from urllib.parse import urlparse

from .errors import ErroDeValidacao
from .money import parse_centavos, parse_milesimos, preco_unitario

NOME_MIN, NOME_MAX, LINK_MAX = 2, 120, 2048
UNIDADES_PADRAO = ("un", "m", "mL", "kg", "L", "g")


def limpar_nome(nome: str) -> str:
    return re.sub(r"\s+", " ", (nome or "").strip())


def chave_nome(nome: str) -> str:
    """Chave de unicidade: sem acentos, sem maiúsculas, espaços colapsados."""
    base = unicodedata.normalize("NFKD", limpar_nome(nome))
    base = "".join(c for c in base if not unicodedata.combining(c))
    return base.casefold()


@dataclass(frozen=True)
class MateriaPrima:
    id: str
    nome: str
    preco_pacote_centavos: int
    qtd_pacote_milesimos: int
    unidade: str
    link_compra: str | None
    ativo: bool
    versao: int
    criado_em: str
    atualizado_em: str

    @property
    def preco_unitario(self):
        return preco_unitario(self.preco_pacote_centavos, self.qtd_pacote_milesimos)


@dataclass(frozen=True)
class HistoricoPreco:
    id: str
    materia_prima_id: str
    preco_pacote_centavos: int
    qtd_pacote_milesimos: int
    unidade: str
    registrado_em: str
    motivo: str


@dataclass(frozen=True)
class DadosMateriaPrima:
    """Dados já validados e normalizados, prontos para gravar."""
    nome: str
    nome_chave: str
    preco_pacote_centavos: int
    qtd_pacote_milesimos: int
    unidade: str
    link_compra: str | None


def validar(nome: str, preco: str, qtd: str, unidade: str, link: str,
            unidades_validas=UNIDADES_PADRAO) -> DadosMateriaPrima:
    nome = limpar_nome(nome)
    if len(nome) < NOME_MIN:
        raise ErroDeValidacao("MP_DADOS_INVALIDOS", f"O nome precisa ter ao menos {NOME_MIN} letras.", "nome")
    if len(nome) > NOME_MAX:
        raise ErroDeValidacao("MP_DADOS_INVALIDOS", f"O nome pode ter no máximo {NOME_MAX} caracteres.", "nome")
    centavos = parse_centavos(preco)
    milesimos = parse_milesimos(qtd)
    if milesimos <= 0:
        raise ErroDeValidacao("MP_DADOS_INVALIDOS", "A quantidade de itens deve ser maior que zero.", "quantidade")
    if unidade not in unidades_validas:
        raise ErroDeValidacao("MP_UNIDADE_INVALIDA", "Escolha uma unidade de medida da lista.", "unidade")
    link = (link or "").strip() or None
    if link:
        u = urlparse(link)
        if u.scheme not in ("http", "https") or not u.netloc or len(link) > LINK_MAX:
            raise ErroDeValidacao("MP_DADOS_INVALIDOS", "O link deve começar com http:// ou https://.", "link")
    return DadosMateriaPrima(nome, chave_nome(nome), centavos, milesimos, unidade, link)
