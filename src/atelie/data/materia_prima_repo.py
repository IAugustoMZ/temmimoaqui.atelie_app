"""Repositório de matérias-primas: lê SOMENTE views, escreve SOMENTE por procedures."""
from ..domain.errors import ErroDeNegocio
from ..domain.materia_prima import DadosMateriaPrima, HistoricoPreco, MateriaPrima
from .database import Banco, ErroDeProcedimento

MENSAGENS = {
    "MP_NOME_DUPLICADO": "Já existe uma matéria-prima com este nome.",
    "MP_NAO_ENCONTRADO": "Esta matéria-prima não existe mais. Atualize a lista.",
    "MP_INATIVO": "Esta matéria-prima está inativa. Reative-a antes de editar.",
    "MP_VERSAO_CONFLITO": "Este cadastro foi alterado depois que você o abriu. Recarregue e tente de novo.",
    "MP_UNIDADE_INVALIDA": "Unidade de medida inválida.",
    "MP_DADOS_INVALIDOS": "Os dados não passaram na validação do banco.",
}


def _para_dominio(r) -> MateriaPrima:
    return MateriaPrima(r["id"], r["nome"], r["preco_pacote_centavos"], r["qtd_pacote_milesimos"],
                        r["unidade"], r["link_compra"], bool(r["ativo"]), r["versao"],
                        r["criado_em"], r["atualizado_em"])


class MateriaPrimaRepo:
    def __init__(self, banco: Banco):
        self.banco = banco

    # ----- leitura (views)
    def listar(self, incluir_inativos: bool) -> list[MateriaPrima]:
        sql = "SELECT * FROM v_materia_prima" + ("" if incluir_inativos else " WHERE ativo = 1") \
              + " ORDER BY nome_chave"
        return [_para_dominio(r) for r in self.banco.ler(sql)]

    def obter(self, id_: str) -> MateriaPrima | None:
        rows = self.banco.ler("SELECT * FROM v_materia_prima WHERE id = ?", (id_,))
        return _para_dominio(rows[0]) if rows else None

    def obter_por_chave(self, chave: str) -> MateriaPrima | None:
        rows = self.banco.ler("SELECT * FROM v_materia_prima WHERE nome_chave = ?", (chave,))
        return _para_dominio(rows[0]) if rows else None

    def unidades(self) -> list[str]:
        return [r["codigo"] for r in self.banco.ler("SELECT codigo FROM v_unidade_medida ORDER BY ordem")]

    def historico(self, id_: str) -> list[HistoricoPreco]:
        rows = self.banco.ler("SELECT * FROM v_materia_prima_preco_historico WHERE materia_prima_id = ? "
                              "ORDER BY registrado_em DESC, CASE WHEN motivo = 'criacao' THEN 1 ELSE 0 END, id", (id_,))
        return [HistoricoPreco(r["id"], r["materia_prima_id"], r["preco_pacote_centavos"],
                               r["qtd_pacote_milesimos"], r["unidade"], r["registrado_em"], r["motivo"])
                for r in rows]

    # ----- escrita (procedures)
    def _chamar(self, procedimento, /, **p):
        try:
            self.banco.chamar(procedimento, **p)
        except ErroDeProcedimento as e:
            raise ErroDeNegocio(e.codigo, MENSAGENS.get(e.codigo, e.codigo)) from e

    def criar(self, id_, d: DadosMateriaPrima, agora, historico_id):
        self._chamar("usp_materia_prima_criar", id=id_, nome=d.nome, nome_chave=d.nome_chave,
                     preco_pacote_centavos=d.preco_pacote_centavos, qtd_pacote_milesimos=d.qtd_pacote_milesimos,
                     unidade=d.unidade, link_compra=d.link_compra, agora_utc=agora, historico_id=historico_id)

    def atualizar(self, id_, versao_esperada, d: DadosMateriaPrima, agora, historico_id):
        self._chamar("usp_materia_prima_atualizar", id=id_, versao_esperada=versao_esperada, nome=d.nome,
                     nome_chave=d.nome_chave, preco_pacote_centavos=d.preco_pacote_centavos,
                     qtd_pacote_milesimos=d.qtd_pacote_milesimos, unidade=d.unidade,
                     link_compra=d.link_compra, agora_utc=agora, historico_id=historico_id)

    def inativar(self, id_, versao_esperada, agora):
        self._chamar("usp_materia_prima_inativar", id=id_, versao_esperada=versao_esperada, agora_utc=agora)

    def reativar(self, id_, versao_esperada, agora):
        self._chamar("usp_materia_prima_reativar", id=id_, versao_esperada=versao_esperada, agora_utc=agora)
