"""Repositório de produtos: lê SOMENTE views, escreve SOMENTE por procedures."""
from fractions import Fraction
from ..domain.errors import ErroDeNegocio
from ..domain.produto import DadosProduto, LinhaEmbalagem, LinhaReceita, Produto
from .database import Banco, ErroDeProcedimento

MENSAGENS = {
    "PR_NOME_DUPLICADO": "Já existe um produto com este nome.",
    "PR_NAO_ENCONTRADO": "Este produto não existe mais. Atualize a lista.",
    "PR_INATIVO": "Este produto está inativo. Reative-o antes de editar.",
    "PR_VERSAO_CONFLITO": "Este produto foi alterado depois que você o abriu. Recarregue e tente de novo.",
    "PR_TIPO_COM_PRODUTOS": "Este kit tem outros produtos na receita. Tire-os antes de torná-lo Produto-base.",
    "PR_EM_USO": "Este produto é usado em kits ativos.",
    "PR_BASE_SO_MATERIA": "Produto-base só aceita matérias-primas. Para combinar produtos, use um Kit.",
    "PR_COMPONENTE_INVALIDO": "Este item não existe mais ou está inativo.",
    "PR_CICLO": "Isso faria um kit conter a si mesmo (direta ou indiretamente).",
    "PR_COMPONENTE_DUPLICADO": "Este item já está na lista. Altere a quantidade da linha que já existe.",
    "PR_LINHA_NAO_ENCONTRADA": "Esta linha não existe mais. Atualize a tela.",
    "PR_DADOS_INVALIDOS": "Os dados não passaram na validação do banco.",
}


def _produto(r) -> Produto:
    return Produto(r["id"], r["nome"], r["tipo"], r["indiretos_bp"], r["lucro_bp"], bool(r["ativo"]),
                   r["versao"], r["criado_em"], r["atualizado_em"])


def _receita(r) -> LinhaReceita:
    return LinhaReceita(r["id"], r["produto_id"], r["materia_prima_id"], r["produto_componente_id"],
                        r["nome_componente"], r["unidade"], Fraction(r["qtd_milesimos"], 10), r["preco_pacote_centavos"],
                        r["qtd_pacote_milesimos"], bool(r["componente_ativo"]))


def _embalagem(r) -> LinhaEmbalagem:
    return LinhaEmbalagem(r["id"], r["produto_id"], r["apresentacao"], r["materia_prima_id"], r["nome_material"],
                          r["unidade"], Fraction(r["qtd_milesimos"], 10), r["preco_pacote_centavos"], r["qtd_pacote_milesimos"],
                          bool(r["material_ativo"]), r["observacao"])


class ProdutoRepo:
    def __init__(self, banco: Banco):
        self.banco = banco

    # ----- leitura (views)
    def produtos(self) -> list[Produto]:
        return [_produto(r) for r in self.banco.ler("SELECT * FROM v_produto ORDER BY nome_chave")]

    def produto(self, id_: str) -> Produto | None:
        rows = self.banco.ler("SELECT * FROM v_produto WHERE id = ?", (id_,))
        return _produto(rows[0]) if rows else None

    def produto_por_chave(self, chave: str) -> Produto | None:
        rows = self.banco.ler("SELECT * FROM v_produto WHERE nome_chave = ?", (chave,))
        return _produto(rows[0]) if rows else None

    def receitas(self) -> list[LinhaReceita]:
        return [_receita(r) for r in self.banco.ler("SELECT * FROM v_produto_componente ORDER BY nome_componente")]

    def embalagens(self) -> list[LinhaEmbalagem]:
        return [_embalagem(r) for r in self.banco.ler("SELECT * FROM v_produto_embalagem ORDER BY nome_material")]

    def materias_ativas(self) -> list[tuple[str, str, str]]:
        """(id, nome, unidade) das matérias-primas ativas, em ordem alfabética."""
        return [(r["id"], r["nome"], r["unidade"]) for r in
                self.banco.ler("SELECT id, nome, unidade FROM v_materia_prima WHERE ativo = 1 ORDER BY nome_chave")]

    def arredondamento_centavos(self) -> int:
        rows = self.banco.ler("SELECT valor_inteiro FROM v_configuracao WHERE chave = ?", ("arredondamento_centavos",))
        return int(rows[0]["valor_inteiro"]) if rows else 50

    # ----- escrita (procedures)
    def _chamar(self, procedimento, /, **p):
        # O contrato SQL armazena décimos de milésimo desde a migration 0003.
        if "qtd_milesimos" in p:
            quantidade = Fraction(p["qtd_milesimos"]) * 10
            if quantidade.denominator != 1:
                raise ValueError("quantidade excede quatro casas decimais")
            p["qtd_milesimos"] = int(quantidade)
        try:
            self.banco.chamar(procedimento, **p)
        except ErroDeProcedimento as e:
            raise ErroDeNegocio(e.codigo, MENSAGENS.get(e.codigo, e.codigo)) from e

    def criar(self, id_, d: DadosProduto, agora):
        self._chamar("usp_produto_criar", id=id_, nome=d.nome, nome_chave=d.nome_chave, tipo=d.tipo,
                     indiretos_bp=d.indiretos_bp, lucro_bp=d.lucro_bp, agora_utc=agora)

    def atualizar(self, id_, versao, d: DadosProduto, agora):
        self._chamar("usp_produto_atualizar", id=id_, versao_esperada=versao, nome=d.nome, nome_chave=d.nome_chave,
                     tipo=d.tipo, indiretos_bp=d.indiretos_bp, lucro_bp=d.lucro_bp, agora_utc=agora)

    def inativar(self, id_, versao, agora):
        self._chamar("usp_produto_inativar", id=id_, versao_esperada=versao, agora_utc=agora)

    def reativar(self, id_, versao, agora):
        self._chamar("usp_produto_reativar", id=id_, versao_esperada=versao, agora_utc=agora)

    def componente_adicionar(self, id_, produto_id, versao, materia_prima_id, produto_componente_id, qtd, agora):
        self._chamar("usp_produto_componente_adicionar", id=id_, produto_id=produto_id, versao_esperada=versao,
                     materia_prima_id=materia_prima_id, produto_componente_id=produto_componente_id,
                     qtd_milesimos=qtd, agora_utc=agora)

    def componente_alterar(self, id_, produto_id, versao, qtd, agora):
        self._chamar("usp_produto_componente_alterar", id=id_, produto_id=produto_id, versao_esperada=versao,
                     qtd_milesimos=qtd, agora_utc=agora)

    def componente_remover(self, id_, produto_id, versao, agora):
        self._chamar("usp_produto_componente_remover", id=id_, produto_id=produto_id, versao_esperada=versao,
                     agora_utc=agora)

    def embalagem_adicionar(self, id_, produto_id, versao, apresentacao, materia_prima_id, qtd, agora):
        self._chamar("usp_produto_embalagem_adicionar", id=id_, produto_id=produto_id, versao_esperada=versao,
                     apresentacao=apresentacao, materia_prima_id=materia_prima_id, qtd_milesimos=qtd, agora_utc=agora)

    def embalagem_alterar(self, id_, produto_id, versao, qtd, agora):
        self._chamar("usp_produto_embalagem_alterar", id=id_, produto_id=produto_id, versao_esperada=versao,
                     qtd_milesimos=qtd, agora_utc=agora)

    def embalagem_remover(self, id_, produto_id, versao, agora):
        self._chamar("usp_produto_embalagem_remover", id=id_, produto_id=produto_id, versao_esperada=versao,
                     agora_utc=agora)

    def embalagem_observacao(self, id_, produto_id, versao, observacao, agora):
        self._chamar("usp_produto_embalagem_observacao", id=id_, produto_id=produto_id,
                     versao_esperada=versao, observacao=observacao, agora_utc=agora)

    def definir_arredondamento(self, centavos: int):
        self._chamar("usp_configuracao_definir", chave="arredondamento_centavos", valor_inteiro=centavos)
