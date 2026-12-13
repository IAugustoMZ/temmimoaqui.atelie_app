"""Casos de uso de produtos e receitas. A interface só fala com esta classe.

Custo e preço nunca são gravados: a cada leitura são recalculados a partir das views, de modo que
mudar o preço de uma matéria-prima já muda o preço sugerido dos produtos que a usam.
"""
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from fractions import Fraction

from ..data.produto_repo import ProdutoRepo
from ..domain.custos import Calculadora, Linha, ProdutoCusto, Resultado
from ..domain.errors import ErroDeNegocio, ErroDeValidacao
from ..domain.materia_prima import chave_nome
from ..domain.produto import (APRESENTACOES, LinhaEmbalagem, LinhaReceita, Produto, validar,
                              validar_arredondamento, validar_quantidade)


def _agora() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def _novo_id() -> str:
    return str(uuid.uuid4())


@dataclass(frozen=True)
class ItemLista:
    produto: Produto
    resultado: Resultado


@dataclass(frozen=True)
class LinhaDetalhe:
    id: str
    nome: str
    unidade: str
    qtd_milesimos: int
    custo_unitario: Fraction      # centavos por 1 unidade
    custo: Fraction               # centavos
    e_produto: bool
    ativo: bool
    apresentacao: str | None = None
    observacao: str = ""


@dataclass(frozen=True)
class Detalhe:
    produto: Produto
    receita: list[LinhaDetalhe]
    embalagem: list[LinhaDetalhe]
    resultado: Resultado
    usado_em: list[str]


@dataclass(frozen=True)
class Opcao:
    """Item escolhível numa receita/embalagem."""
    tipo: str          # 'mp' ou 'produto'
    id: str
    nome: str
    unidade: str


def _linha_custo(l: LinhaReceita | LinhaEmbalagem) -> Linha:
    if isinstance(l, LinhaReceita) and l.e_produto:
        return Linha(l.qtd_milesimos, produto_id=l.produto_componente_id)
    return Linha(l.qtd_milesimos, l.preco_pacote_centavos, l.qtd_pacote_milesimos)


class ProdutoService:
    def __init__(self, repo: ProdutoRepo, agora=_agora, novo_id=_novo_id):
        self.repo, self._agora, self._novo_id = repo, agora, novo_id

    # ----- leitura
    def _carregar(self):
        produtos = self.repo.produtos()
        receitas, embalagens = {}, {}
        for l in self.repo.receitas():
            receitas.setdefault(l.produto_id, []).append(l)
        for l in self.repo.embalagens():
            embalagens.setdefault(l.produto_id, []).append(l)
        calc = Calculadora(
            {p.id: ProdutoCusto(p.id, p.tipo, p.indiretos_bp, p.lucro_bp,
                                tuple(_linha_custo(l) for l in receitas.get(p.id, [])),
                                tuple(_linha_custo(l) for l in embalagens.get(p.id, [])))
             for p in produtos},
            self.repo.arredondamento_centavos())
        return produtos, receitas, embalagens, calc

    def listar(self, busca: str = "", tipo: str | None = None, incluir_inativos: bool = False) -> list[ItemLista]:
        produtos, _, _, calc = self._carregar()
        chave = chave_nome(busca)
        itens = []
        for p in produtos:
            if not incluir_inativos and not p.ativo:
                continue
            if tipo and p.tipo != tipo:
                continue
            if chave and chave not in chave_nome(p.nome):
                continue
            itens.append(ItemLista(p, calc.resultado(p.id)))
        return itens

    def detalhe(self, id_: str) -> Detalhe:
        produtos, receitas, embalagens, calc = self._carregar()
        p = next((x for x in produtos if x.id == id_), None)
        if p is None:
            raise ErroDeNegocio("PR_NAO_ENCONTRADO", "Este produto não existe mais. Atualize a lista.")

        def linha_receita(l: LinhaReceita) -> LinhaDetalhe:
            unit = (calc.custo_basico(l.produto_componente_id) if l.e_produto
                    else Fraction(l.preco_pacote_centavos * 1000, l.qtd_pacote_milesimos))
            return LinhaDetalhe(l.id, l.nome, l.unidade, l.qtd_milesimos, unit,
                                unit * Fraction(l.qtd_milesimos, 1000), l.e_produto, l.ativo)

        def linha_emb(l: LinhaEmbalagem) -> LinhaDetalhe:
            unit = Fraction(l.preco_pacote_centavos * 1000, l.qtd_pacote_milesimos)
            return LinhaDetalhe(l.id, l.nome, l.unidade, l.qtd_milesimos, unit,
                                unit * Fraction(l.qtd_milesimos, 1000), False, l.ativo, l.apresentacao, l.observacao)

        nomes = {x.id: x for x in produtos}
        usado = sorted({nomes[l.produto_id].nome for ls in receitas.values() for l in ls
                        if l.produto_componente_id == id_}, key=chave_nome)
        return Detalhe(p, [linha_receita(l) for l in receitas.get(id_, [])],
                       [linha_emb(l) for l in embalagens.get(id_, [])], calc.resultado(id_), usado)

    def arredondamento_centavos(self) -> int:
        return self.repo.arredondamento_centavos()

    def opcoes_receita(self, produto_id: str) -> list[Opcao]:
        """Matérias-primas ativas ainda fora da receita e, se for kit, produtos que podem entrar sem ciclo."""
        produtos, receitas, _, _ = self._carregar()
        p = next(x for x in produtos if x.id == produto_id)
        usados = {l.materia_prima_id or l.produto_componente_id for l in receitas.get(produto_id, [])}
        opcoes = [Opcao("mp", i, n, u) for i, n, u in self.repo.materias_ativas() if i not in usados]
        if p.tipo == "kit":
            filhos = {pid: {l.produto_componente_id for l in ls if l.e_produto} for pid, ls in receitas.items()}

            def alcanca(origem: str, alvo: str) -> bool:
                visto, pilha = set(), [origem]
                while pilha:
                    atual = pilha.pop()
                    if atual == alvo:
                        return True
                    if atual not in visto:
                        visto.add(atual)
                        pilha.extend(filhos.get(atual, ()))
                return False

            opcoes += [Opcao("produto", x.id, x.nome, "un") for x in produtos
                       if x.ativo and x.id != produto_id and x.id not in usados and not alcanca(x.id, produto_id)]
        return sorted(opcoes, key=lambda o: (o.tipo != "mp", chave_nome(o.nome)))

    def opcoes_embalagem(self) -> list[Opcao]:
        return [Opcao("mp", i, n, u) for i, n, u in self.repo.materias_ativas()]

    # ----- produto
    def criar(self, nome, tipo, indiretos, lucro) -> Detalhe:
        d = validar(nome, tipo, indiretos, lucro)
        id_ = self._novo_id()
        try:
            self.repo.criar(id_, d, self._agora())
        except ErroDeNegocio as e:
            raise self._duplicado(e, d.nome_chave) from e
        return self.detalhe(id_)

    def atualizar(self, id_, versao, nome, tipo, indiretos, lucro) -> Detalhe:
        d = validar(nome, tipo, indiretos, lucro)
        try:
            self.repo.atualizar(id_, versao, d, self._agora())
        except ErroDeNegocio as e:
            raise self._duplicado(e, d.nome_chave, ignorar_id=id_) from e
        return self.detalhe(id_)

    def inativar(self, id_, versao) -> Detalhe:
        try:
            self.repo.inativar(id_, versao, self._agora())
        except ErroDeNegocio as e:
            if e.codigo == "PR_EM_USO":
                kits = ", ".join(f"“{n}”" for n in self.detalhe(id_).usado_em)
                raise ErroDeNegocio(e.codigo, f"Não dá para inativar: este produto é usado em {kits}. "
                                              "Tire-o desses kits antes.") from e
            raise
        return self.detalhe(id_)

    def reativar(self, id_, versao) -> Detalhe:
        self.repo.reativar(id_, versao, self._agora())
        return self.detalhe(id_)

    # ----- receita
    def adicionar_componente(self, produto_id, versao, opcao: Opcao, qtd) -> Detalhe:
        q = validar_quantidade(qtd)
        self.repo.componente_adicionar(self._novo_id(), produto_id, versao,
                                       opcao.id if opcao.tipo == "mp" else None,
                                       opcao.id if opcao.tipo == "produto" else None, q, self._agora())
        return self.detalhe(produto_id)

    def alterar_componente(self, linha_id, produto_id, versao, qtd) -> Detalhe:
        self.repo.componente_alterar(linha_id, produto_id, versao, validar_quantidade(qtd), self._agora())
        return self.detalhe(produto_id)

    def remover_componente(self, linha_id, produto_id, versao) -> Detalhe:
        self.repo.componente_remover(linha_id, produto_id, versao, self._agora())
        return self.detalhe(produto_id)

    # ----- embalagem
    def adicionar_embalagem(self, produto_id, versao, opcao: Opcao, qtd, apresentacao) -> Detalhe:
        if apresentacao not in APRESENTACOES:
            raise ErroDeValidacao("PR_DADOS_INVALIDOS", "Escolha a apresentação: Individual ou Kit.", "apresentacao")
        q = validar_quantidade(qtd)
        self.repo.embalagem_adicionar(self._novo_id(), produto_id, versao, apresentacao, opcao.id, q, self._agora())
        return self.detalhe(produto_id)

    def alterar_embalagem(self, linha_id, produto_id, versao, qtd) -> Detalhe:
        self.repo.embalagem_alterar(linha_id, produto_id, versao, validar_quantidade(qtd), self._agora())
        return self.detalhe(produto_id)

    def remover_embalagem(self, linha_id, produto_id, versao) -> Detalhe:
        self.repo.embalagem_remover(linha_id, produto_id, versao, self._agora())
        return self.detalhe(produto_id)

    def observar_embalagem(self, linha_id, produto_id, versao, observacao) -> Detalhe:
        self.repo.embalagem_observacao(linha_id, produto_id, versao, observacao.strip(), self._agora())
        return self.detalhe(produto_id)

    # ----- configuração
    def definir_arredondamento(self, texto: str) -> int:
        centavos = validar_arredondamento(texto)
        self.repo.definir_arredondamento(centavos)
        return centavos

    def _duplicado(self, erro: ErroDeNegocio, chave: str, ignorar_id: str | None = None):
        if erro.codigo != "PR_NOME_DUPLICADO":
            return erro
        outro = self.repo.produto_por_chave(chave)
        if outro and outro.id != ignorar_id and not outro.ativo:
            msg = (f"Já existe “{outro.nome}”, mas está inativo. "
                   "Marque “Mostrar inativos” e reative em vez de criar de novo.")
        else:
            msg = erro.mensagem
        return ErroDeValidacao(erro.codigo, msg, "nome")
