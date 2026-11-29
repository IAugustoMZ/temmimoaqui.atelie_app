import sqlite3
import unittest

from atelie.data import database, migrator
from atelie.data.database import Banco
from atelie.domain.errors import ErroDeBanco, ErroDeNegocio, ErroDeValidacao
from atelie.domain.materia_prima import validar

from .support import banco_temporario


class Seguranca(unittest.TestCase):
    def setUp(self):
        self.caminho, self.banco, self.svc = banco_temporario()
        self.addCleanup(self.banco.fechar)

    def test_app_nao_acessa_tabelas_nem_altera_esquema(self):
        for sql in ["SELECT * FROM t_materia_prima", "INSERT INTO t_unidade_medida VALUES ('x','y',9)",
                    "UPDATE t_materia_prima SET ativo = 0", "DELETE FROM t_materia_prima",
                    "DROP VIEW v_materia_prima", "CREATE TABLE x (a)", "ATTACH 'a.db' AS a",
                    "PRAGMA writable_schema = 1", "SELECT * FROM schema_migrations",
                    "SELECT * FROM sqlite_master", "ALTER TABLE t_materia_prima ADD COLUMN z"]:
            with self.assertRaises(sqlite3.DatabaseError, msg=sql):
                self.banco.ler(sql)

    def test_escrita_so_por_procedure_e_leitura_por_view(self):
        self.svc.criar("Cera", "10", "1", "kg")
        self.assertEqual(len(self.banco.ler("SELECT * FROM v_materia_prima")), 1)
        with self.assertRaises(sqlite3.DatabaseError):
            self.banco.ler("INSERT INTO v_materia_prima (id) VALUES ('x')")

    def test_procedure_desconhecido_ou_parametros_errados(self):
        with self.assertRaises(ValueError):
            self.banco.chamar("usp_nao_existe")
        with self.assertRaises(ValueError):
            self.banco.chamar("usp_materia_prima_inativar", id="x")

    def test_app_recusa_esquema_desatualizado_e_banco_ausente(self):
        original = database.ESQUEMA_ESPERADO
        database.ESQUEMA_ESPERADO = original + 1
        try:
            with self.assertRaises(ErroDeBanco):
                Banco(self.caminho)
        finally:
            database.ESQUEMA_ESPERADO = original
        with self.assertRaises(ErroDeBanco):
            Banco(self.caminho.with_name("nao-existe.db"))
        self.assertFalse(self.caminho.with_name("nao-existe.db").exists())  # app nunca cria o banco

    def test_versao_esperada_e_a_ultima_migration(self):
        self.assertEqual(database.ESQUEMA_ESPERADO, migrator.arquivos("sqlite")[-1][0])


class Migrador(unittest.TestCase):
    def test_idempotente_e_checksum(self):
        caminho, banco, _ = banco_temporario()
        banco.fechar()
        self.assertEqual(migrator.migrar(caminho), [])  # nada pendente
        con = sqlite3.connect(caminho)
        con.execute("UPDATE schema_migrations SET checksum = 'adulterado' WHERE versao = 1")
        con.commit(); con.close()
        with self.assertRaises(ErroDeBanco):
            migrator.migrar(caminho)

    def test_arquivo_com_permissao_restrita(self):
        caminho, banco, _ = banco_temporario()
        self.assertEqual(caminho.stat().st_mode & 0o777, 0o600)


class Operacoes(unittest.TestCase):
    def setUp(self):
        self.caminho, self.banco, self.svc = banco_temporario()
        self.addCleanup(self.banco.fechar)

    def test_crud_e_historico(self):
        m = self.svc.criar("Cera de Coco", "47,90", "1", "kg", "https://loja.com/cera")
        self.assertEqual((m.versao, m.ativo, m.preco_unitario), (1, True, m.preco_unitario))
        m = self.svc.atualizar(m.id, m.versao, "Cera de Coco", "52,00", "1", "kg", "https://loja.com/cera")
        self.assertEqual(m.versao, 2)
        m = self.svc.atualizar(m.id, m.versao, "Cera de Coco (soja)", "52,00", "1", "kg")  # só nome/link
        self.assertEqual((m.nome, m.link_compra, m.versao), ("Cera de Coco (soja)", None, 3))
        hist = self.svc.historico(m.id)
        self.assertEqual([(h.preco_pacote_centavos, h.motivo) for h in hist],
                         [(5200, "edicao"), (4790, "criacao")])  # sem linha extra quando preço não mudou

    def test_nome_duplicado_ignora_acento_e_caixa(self):
        self.svc.criar("Álcool de cereais", "33,90", "1", "L")
        with self.assertRaises(ErroDeValidacao) as c:
            self.svc.criar("ALCOOL  DE CEREAIS", "10", "1", "L")
        self.assertEqual((c.exception.codigo, c.exception.campo), ("MP_NOME_DUPLICADO", "nome"))
        self.assertEqual(len(self.svc.listar()), 1)

    def test_duplicado_de_inativa_orienta_reativar(self):
        m = self.svc.criar("Fita de cetim", "12,45", "10", "m")
        self.svc.inativar(m.id, m.versao)
        with self.assertRaises(ErroDeValidacao) as c:
            self.svc.criar("fita de cetim", "10", "1", "m")
        self.assertIn("inativa", c.exception.mensagem)

    def test_conflito_de_versao_nao_altera_nada(self):
        m = self.svc.criar("Cera", "10", "1", "kg")
        self.svc.atualizar(m.id, m.versao, "Cera", "11", "1", "kg")
        with self.assertRaises(ErroDeNegocio) as c:
            self.svc.atualizar(m.id, m.versao, "Cera", "99", "1", "kg")  # versão velha
        self.assertEqual(c.exception.codigo, "MP_VERSAO_CONFLITO")
        atual = self.svc.repo.obter(m.id)
        self.assertEqual((atual.preco_pacote_centavos, atual.versao), (1100, 2))
        self.assertEqual(len(self.svc.historico(m.id)), 2)

    def test_inativar_reativar_e_edicao_bloqueada(self):
        m = self.svc.criar("Cera", "10", "1", "kg")
        m = self.svc.inativar(m.id, m.versao)
        self.assertFalse(m.ativo)
        self.assertEqual(self.svc.listar(), [])
        self.assertEqual(len(self.svc.listar(incluir_inativos=True)), 1)
        with self.assertRaises(ErroDeNegocio) as c:
            self.svc.atualizar(m.id, m.versao, "Cera", "11", "1", "kg")
        self.assertEqual(c.exception.codigo, "MP_INATIVO")
        m = self.svc.reativar(m.id, m.versao)
        self.assertTrue(m.ativo)
        self.assertEqual(m.versao, 3)

    def test_falha_no_meio_desfaz_tudo(self):
        m = self.svc.criar("Cera", "10", "1", "kg")
        # historico_id repetido faz o 2º INSERT do procedure falhar DEPOIS do 1º ter sido feito
        hid = self.svc.historico(m.id)[0].id
        with self.assertRaises(ErroDeNegocio):
            self.svc.repo.criar("a" * 36, validar("Outra", "5", "1", "un", ""), "2026-01-01 00:00:00.000", hid)
        self.assertIsNone(self.svc.repo.obter("a" * 36))
        self.assertEqual(len(self.svc.listar()), 1)
        self.assertFalse(self.banco.con.in_transaction)

    def test_busca_e_filtro_de_unidade(self):
        self.svc.criar("Fita de cetim", "12,45", "10", "m")
        self.svc.criar("Álcool de cereais", "33,90", "1", "L")
        self.assertEqual([m.nome for m in self.svc.listar("alcool")], ["Álcool de cereais"])
        self.assertEqual([m.nome for m in self.svc.listar(unidade="m")], ["Fita de cetim"])
        self.assertEqual([m.nome for m in self.svc.listar()], ["Álcool de cereais", "Fita de cetim"])


if __name__ == "__main__":
    unittest.main()
