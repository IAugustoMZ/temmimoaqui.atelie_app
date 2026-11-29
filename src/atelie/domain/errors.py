"""Erros de negócio. A interface mostra `mensagem` ao usuário; `codigo` é estável (igual nos procedures)."""


class ErroDeNegocio(Exception):
    def __init__(self, codigo: str, mensagem: str, campo: str | None = None):
        super().__init__(mensagem)
        self.codigo, self.mensagem, self.campo = codigo, mensagem, campo


class ErroDeValidacao(ErroDeNegocio):
    """Dados inválidos; `campo` aponta qual campo do formulário."""


class ErroDeBanco(Exception):
    """Falha técnica de banco (arquivo ausente, esquema desatualizado...)."""


class ErroDePlanilha(Exception):
    """Falha ao ler/gravar a planilha (arquivo inválido, aba ausente, estrutura inesperada...)."""
