"""Paridade sqlite x mssql e separação de camadas."""
import re
import unittest
from pathlib import Path

from atelie.data import migrator
from atelie.data.database import PROCEDIMENTOS

SRC = Path(__file__).resolve().parents[1] / "src" / "atelie"


def _texto(dialeto):
    return "\n".join(p.read_text(encoding="utf-8") for _, _, p in migrator.arquivos(dialeto))


def _nomes(texto, tipo):
    padrao = {"table": r"CREATE TABLE (?:\[data\]\.)?\[?(\w+)\]?", "view": r"CREATE VIEW (?:\[app\]\.)?\[?(\w+)\]?",
              "proc": r"CREATE PROCEDURE (?:\[app\]\.)?\[?(\w+)\]?"}[tipo]
    return set(re.findall(padrao, texto))


class Paridade(unittest.TestCase):
    def test_mesmas_migrations(self):
        self.assertEqual([(v, n) for v, n, _ in migrator.arquivos("sqlite")],
                         [(v, n) for v, n, _ in migrator.arquivos("mssql")])

    def test_mesmos_objetos(self):
        a, b = _texto("sqlite"), _texto("mssql")
        self.assertEqual(_nomes(a, "table"), _nomes(b, "table"))
        self.assertEqual(_nomes(a, "view"), _nomes(b, "view"))
        self.assertEqual(set(PROCEDIMENTOS), _nomes(b, "proc"))

    def test_mesmos_parametros_dos_procedures(self):
        mssql = _texto("mssql")
        for nome, proc in PROCEDIMENTOS.items():
            bloco = re.search(rf"CREATE PROCEDURE \[app\]\.\[{nome}\](.*?)\nAS\b", mssql, re.S).group(1)
            self.assertEqual(re.findall(r"@(\w+)", bloco), proc.params, nome)

    def test_mesmas_colunas_das_views(self):
        def cols(texto):
            r = {}
            for m in re.finditer(r"(?:CREATE|ALTER) VIEW (?:\[app\]\.)?\[?(\w+)\]?\s+AS\s+SELECT(.*?)FROM", texto, re.S):
                lista = [re.split(r"\s+AS\s+|\s+", c.strip())[-1] for c in m[2].split(",")]
                r[m[1]] = lista
            return r
        self.assertEqual(cols(_texto("sqlite")), cols(_texto("mssql")))

    def test_codigos_de_erro_iguais(self):
        usados_sqlite = set(re.findall(r"(?:MP|PR)_[A-Z_]+", "".join(p.read_text() for p in
                                                                    (SRC / "data" / "sqlite_procs").glob("*.sql"))))
        usados_mssql = set(re.findall(r"(?:MP|PR)_[A-Z_]+", _texto("mssql")))
        # no SQLite, MP_NOME_DUPLICADO vem do índice único (mapeado em database.py); no SQL Server é um THROW

        self.assertTrue(usados_sqlite <= usados_mssql | {"MP_DADOS_INVALIDOS", "MP_UNIDADE_INVALIDA"},
                        usados_sqlite - usados_mssql)
        # nenhum código de erro do SQL Server some do SQLite (exceto os que o SQLite obtém por constraint)
        self.assertEqual({c for c in usados_mssql if c.startswith("PR_")} - usados_sqlite, {"PR_NOME_DUPLICADO",
                                                                                         "PR_COMPONENTE_DUPLICADO"})


class Camadas(unittest.TestCase):
    def _imports(self, pasta):
        achados = set()
        for arq in (SRC / pasta).rglob("*.py"):
            achados |= set(re.findall(r"^\s*(?:from|import)\s+([\w.]+)", arq.read_text(), re.M))
        return achados

    def test_ui_nao_conhece_dados_nem_sqlite(self):
        texto = "".join(p.read_text() for p in (SRC / "ui").rglob("*.py"))
        self.assertNotRegex(texto, r"from \.\.data|from atelie\.data|import sqlite3")

    def test_dominio_nao_depende_de_nada_externo(self):
        texto = "".join(p.read_text() for p in (SRC / "domain").rglob("*.py"))
        self.assertNotRegex(texto, r"tkinter|sqlite3|\.\.data|\.\.ui|\.\.services")


if __name__ == "__main__":
    unittest.main()
