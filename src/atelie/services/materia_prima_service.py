"""Casos de uso de matérias-primas. A interface só fala com esta classe."""
import uuid
from datetime import datetime, timezone

from ..data.materia_prima_repo import MateriaPrimaRepo
from ..domain.errors import ErroDeNegocio, ErroDeValidacao
from ..domain.materia_prima import HistoricoPreco, MateriaPrima, chave_nome, validar


def _agora() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def _novo_id() -> str:
    return str(uuid.uuid4())


class MateriaPrimaService:
    def __init__(self, repo: MateriaPrimaRepo, agora=_agora, novo_id=_novo_id):
        self.repo, self._agora, self._novo_id = repo, agora, novo_id
        self._unidades = None

    def unidades(self) -> list[str]:
        if self._unidades is None:
            self._unidades = self.repo.unidades()
        return self._unidades

    def listar(self, busca: str = "", unidade: str | None = None,
               incluir_inativos: bool = False) -> list[MateriaPrima]:
        itens = self.repo.listar(incluir_inativos)
        chave = chave_nome(busca)
        if chave:
            itens = [m for m in itens if chave in chave_nome(m.nome)]
        if unidade:
            itens = [m for m in itens if m.unidade == unidade]
        return itens

    def historico(self, id_: str) -> list[HistoricoPreco]:
        return self.repo.historico(id_)

    def criar(self, nome, preco, qtd, unidade, link="") -> MateriaPrima:
        d = validar(nome, preco, qtd, unidade, link, self.unidades())
        id_ = self._novo_id()
        try:
            self.repo.criar(id_, d, self._agora(), self._novo_id())
        except ErroDeNegocio as e:
            raise self._duplicado(e, d.nome_chave) from e
        return self.repo.obter(id_)

    def atualizar(self, id_, versao, nome, preco, qtd, unidade, link="") -> MateriaPrima:
        d = validar(nome, preco, qtd, unidade, link, self.unidades())
        try:
            self.repo.atualizar(id_, versao, d, self._agora(), self._novo_id())
        except ErroDeNegocio as e:
            raise self._duplicado(e, d.nome_chave, ignorar_id=id_) from e
        return self.repo.obter(id_)

    def inativar(self, id_, versao) -> MateriaPrima:
        self.repo.inativar(id_, versao, self._agora())
        return self.repo.obter(id_)

    def reativar(self, id_, versao) -> MateriaPrima:
        self.repo.reativar(id_, versao, self._agora())
        return self.repo.obter(id_)

    def _duplicado(self, erro: ErroDeNegocio, chave: str, ignorar_id: str | None = None):
        if erro.codigo != "MP_NOME_DUPLICADO":
            return erro
        outro = self.repo.obter_por_chave(chave)
        if outro and outro.id != ignorar_id and not outro.ativo:
            msg = (f"Já existe “{outro.nome}”, mas está inativa. "
                   "Marque “Mostrar inativas” e reative em vez de criar de novo.")
        else:
            msg = erro.mensagem
        return ErroDeValidacao(erro.codigo, msg, "nome")
