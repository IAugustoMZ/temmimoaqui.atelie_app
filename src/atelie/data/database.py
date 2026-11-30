"""Conexão do APP com o banco (SQLite local).

Regras (espelham o que o Azure SQL fará com papéis/permissões):
- leitura somente por views (`v_*`); escrita somente por procedures (`usp_*`);
- o app nunca altera o esquema (DDL, PRAGMA, ATTACH negados);
- toda escrita roda em uma transação (tudo ou nada).

SQLite não tem papéis nem procedures de verdade: o *authorizer* abaixo e os arquivos
`sqlite_procs/*.sql` emulam o contrato. É uma proteção contra erros do app, não controle
de acesso: quem abre o arquivo com outra ferramenta pode ignorá-la.
"""
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from ..domain.errors import ErroDeBanco

ESQUEMA_ESPERADO = 2  # última migration que este app conhece (um teste confere)
PROCS_DIR = Path(__file__).parent / "sqlite_procs"


class ErroDeProcedimento(Exception):
    def __init__(self, codigo: str):
        super().__init__(codigo)
        self.codigo = codigo


class _Procedimento:
    def __init__(self, nome, params, passos):
        self.nome, self.params, self.passos = nome, params, passos


def _carregar_procs() -> dict[str, _Procedimento]:
    procs = {}
    for arq in sorted(PROCS_DIR.glob("*.sql")):
        nome, params, passos, diretiva, buf = None, [], [], None, ""
        for linha in arq.read_text(encoding="utf-8").splitlines():
            if linha.startswith("--@"):
                cmd, _, resto = linha[3:].strip().partition(" ")
                if cmd == "proc":
                    nome = resto.strip()
                elif cmd == "params":
                    params = [p.strip() for p in resto.split(",") if p.strip()]
                else:
                    diretiva = (cmd, *resto.split())
                continue
            buf += linha + "\n"
            if sqlite3.complete_statement(buf):
                passos.append((diretiva, buf.strip()))
                diretiva, buf = None, ""
        if nome:
            procs[nome] = _Procedimento(nome, params, passos)
    return procs


PROCEDIMENTOS = _carregar_procs()


class Banco:
    """Conexão do app. `ler` só enxerga views; `chamar` só executa procedures."""

    def __init__(self, caminho: Path):
        self.caminho = Path(caminho)
        self._em_proc = False
        if not self.caminho.exists():
            raise ErroDeBanco(f"Banco de dados não encontrado em {self.caminho}. "
                              "Rode o migrador (TemMimoAtelie-migrar) antes de abrir o app.")
        try:
            self.con = sqlite3.connect(f"file:{self.caminho}?mode=rw", uri=True, timeout=5,
                                       isolation_level=None, check_same_thread=True)
        except sqlite3.Error as e:
            raise ErroDeBanco(f"Não foi possível abrir o banco: {e}") from e
        self.con.row_factory = sqlite3.Row
        self.con.execute("PRAGMA foreign_keys = ON")
        self.con.set_authorizer(self._autorizar)
        self._conferir_esquema()

    # ----- segurança
    def _autorizar(self, acao, a1, a2, _db, origem):
        ok, nega = sqlite3.SQLITE_OK, sqlite3.SQLITE_DENY
        if acao in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_TRANSACTION,
                    sqlite3.SQLITE_SAVEPOINT, sqlite3.SQLITE_RECURSIVE):
            return ok
        privada = bool(a1) and (a1.startswith("t_") or a1 == "schema_migrations")
        if acao == sqlite3.SQLITE_READ:
            if not privada:
                return ok if (a1 or "").startswith("v_") else nega
            return ok if (self._em_proc or (origem or "").startswith("v_")) else nega
        if acao in (sqlite3.SQLITE_INSERT, sqlite3.SQLITE_UPDATE, sqlite3.SQLITE_DELETE):
            return ok if (self._em_proc and (a1 or "").startswith("t_")) else nega
        return nega  # DDL, PRAGMA, ATTACH, ...

    def _conferir_esquema(self):
        try:
            versao = self.con.execute("SELECT versao FROM v_schema_version").fetchone()["versao"]
        except sqlite3.Error:
            versao = 0
        if versao != ESQUEMA_ESPERADO:
            self.con.close()
            raise ErroDeBanco(
                f"O banco está na versão {versao} e o app espera a {ESQUEMA_ESPERADO}. "
                "Rode o migrador (TemMimoAtelie-migrar) com o usuário autorizado.")

    # ----- operações
    def ler(self, sql: str, params=()) -> list[sqlite3.Row]:
        return self.con.execute(sql, params).fetchall()

    @contextmanager
    def transacao(self):
        self.con.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.con.execute("COMMIT")
        except BaseException:
            if self.con.in_transaction:
                self.con.execute("ROLLBACK")
            raise

    def chamar(self, procedimento: str, /, **params) -> None:
        """Executa um procedure inteiro em UMA transação; falha = nada é gravado."""
        proc = PROCEDIMENTOS.get(procedimento)
        if proc is None:
            raise ValueError(f"procedure desconhecido: {procedimento}")
        if set(params) != set(proc.params):
            raise ValueError(f"{procedimento}: parâmetros esperados {proc.params}, recebidos {sorted(params)}")
        try:
            with self.transacao():
                self._em_proc = True
                try:
                    for diretiva, sql in proc.passos:
                        cur = self.con.execute(sql, params)
                        if diretiva and diretiva[0] == "exige" and cur.fetchone() is None:
                            raise ErroDeProcedimento(diretiva[1])
                        if diretiva and diretiva[0] == "proibe" and cur.fetchone() is not None:
                            raise ErroDeProcedimento(diretiva[1])
                        if diretiva and diretiva[0] == "afeta" and cur.rowcount != int(diretiva[1]):
                            raise ErroDeProcedimento(diretiva[2])
                finally:
                    self._em_proc = False
        except sqlite3.IntegrityError as e:
            raise ErroDeProcedimento(_codigo_integridade(str(e), procedimento)) from e

    def fechar(self):
        self.con.close()


def _codigo_integridade(msg: str, procedimento: str = "") -> str:
    if procedimento.startswith(("usp_produto", "usp_configuracao")):
        if "t_produto.nome_chave" in msg:
            return "PR_NOME_DUPLICADO"
        if re.search(r"UNIQUE constraint failed: t_produto_(componente|embalagem)", msg):
            return "PR_COMPONENTE_DUPLICADO"
        if "FOREIGN KEY" in msg:
            return "PR_COMPONENTE_INVALIDO"
        return "PR_DADOS_INVALIDOS"
    if re.search(r"UNIQUE constraint failed: t_materia_prima\.nome_chave", msg):
        return "MP_NOME_DUPLICADO"
    if "FOREIGN KEY" in msg:
        return "MP_UNIDADE_INVALIDA"
    return "MP_DADOS_INVALIDOS"
