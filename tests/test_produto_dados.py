"""Produtos e receitas no banco: procedures, regras de integridade e cálculo ponta a ponta (dados fictícios)."""
import sqlite3
import unittest
import uuid
from fractions import Fraction

from atelie.domain.errors import ErroDeNegocio, ErroDeValidacao
from tests.support import banco_com_produtos


class Base(unittest.TestCase):
    def setUp(self):
        self.caminho, self.banco, self.mp, self.pr = banco_com_produtos()
        self.addCleanup(self.banco.fechar)
        # matérias-primas fictícias: cera R$ 47,90/kg; pote R$ 166,38/50 un; saquinho R$ 7,99/10 un
        self.cera = self.mp.criar("Cera Ficticia", "47,90", "1", "kg")
        self.pote = self.mp.criar("Pote Ficticio", "166,38", "50", "un")
        self.saco = self.mp.criar("Saquinho Ficticio", "7,99", "10", "un")

    def opcao(self, produto_id, nome):
        return next(o for o in self.pr.opcoes_receita(produto_id) if o.nome == nome)

    def opcao_emb(self, nome):
        return next(o for o in self.pr.opcoes_embalagem() if o.nome == nome)

    def vela(self, nome="Vela Ficticia"):
        d = self.pr.criar(nome, "base", "20", "23")
        d = self.pr.adicionar_componente(d.produto.id, d.produto.versao, self.opcao(d.produto.id, "Cera Ficticia"), "0,033")
        return self.pr.adicionar_componente(d.produto.id, d.produto.versao, self.opcao(d.produto.id, "Pote Ficticio"), "1")


class CriarEEditar(Base):
    def test_criar_aparece_pendente(self):
        d = self.pr.criar("  Vela  Nova ", "base", "20", "23,5")
        self.assertEqual((d.produto.nome, d.produto.indiretos_bp, d.produto.lucro_bp, d.produto.versao), ("Vela Nova", 2000, 2350, 1))
        self.assertTrue(d.resultado.pendente)
        self.assertEqual([i.produto.nome for i in self.pr.listar()], ["Vela Nova"])

    def test_nome_duplicado_ignora_caixa_e_acento(self):
        self.pr.criar("Vela Lavanda", "base", "20", "20")
        with self.assertRaises(ErroDeValidacao) as c:
            self.pr.criar("  vela   LAVANDA ", "kit", "10", "10")
        self.assertEqual((c.exception.codigo, c.exception.campo), ("PR_NOME_DUPLICADO", "nome"))
        self.pr.criar("Pão de Mel", "base", "1", "1")
        with self.assertRaises(ErroDeValidacao):
            self.pr.criar("pao de mel", "base", "1", "1")

    def test_duplicado_inativo_orienta_reativar(self):
        d = self.pr.criar("Vela Antiga", "base", "20", "20")
        self.pr.inativar(d.produto.id, d.produto.versao)
        with self.assertRaises(ErroDeValidacao) as c:
            self.pr.criar("Vela Antiga", "base", "20", "20")
        self.assertIn("inativo", c.exception.mensagem)

    def test_dados_invalidos_nao_gravam(self):
        for args in (("A", "base", "20", "20"), ("Vela", "base", "70", "40"), ("Vela", "caixa", "1", "1")):
            with self.assertRaises(ErroDeValidacao):
                self.pr.criar(*args)
        self.assertEqual(self.pr.listar(incluir_inativos=True), [])

    def test_atualizar_confere_versao(self):
        d = self.pr.criar("Vela", "base", "20", "20")
        d2 = self.pr.atualizar(d.produto.id, d.produto.versao, "Vela Grande", "base", "15", "25")
        self.assertEqual((d2.produto.nome, d2.produto.versao, d2.produto.lucro_bp), ("Vela Grande", 2, 2500))
        with self.assertRaises(ErroDeNegocio) as c:
            self.pr.atualizar(d.produto.id, 1, "Outro Nome", "base", "1", "1")  # versão velha
        self.assertEqual(c.exception.codigo, "PR_VERSAO_CONFLITO")
        self.assertEqual(self.pr.detalhe(d.produto.id).produto.nome, "Vela Grande")

    def test_produto_inativo_nao_edita_mas_reativa(self):
        d = self.pr.criar("Vela", "base", "20", "20")
        d = self.pr.inativar(d.produto.id, d.produto.versao)
        self.assertFalse(d.produto.ativo)
        self.assertEqual(self.pr.listar(), [])
        with self.assertRaises(ErroDeNegocio) as c:
            self.pr.atualizar(d.produto.id, d.produto.versao, "Vela", "base", "1", "1")
        self.assertEqual(c.exception.codigo, "PR_INATIVO")
        with self.assertRaises(ErroDeNegocio):
            self.pr.adicionar_componente(d.produto.id, d.produto.versao, self.opcao_emb("Cera Ficticia"), "1")
        d = self.pr.reativar(d.produto.id, d.produto.versao)
        self.assertTrue(d.produto.ativo)


class ReceitaECusto(Base):
    def test_custo_e_preco_ponta_a_ponta(self):
        d = self.vela()
        # cera 0,033 kg × 4790 = 158,07 ; pote 1 × 16638/50 = 332,76 -> básico 490,83
        self.assertEqual(d.resultado.custo_basico, Fraction(33 * 4790, 1000) + Fraction(16638, 50))
        self.assertEqual(len(d.receita), 2)
        self.assertEqual(sorted(l.nome for l in d.receita), ["Cera Ficticia", "Pote Ficticio"])
        d = self.pr.adicionar_embalagem(d.produto.id, d.produto.versao, self.opcao_emb("Saquinho Ficticio"), "1", "individual")
        self.assertEqual(d.resultado.embalagem, Fraction(799, 10))
        total = d.resultado.custo_basico + d.resultado.embalagem
        self.assertEqual(d.resultado.materiais, total)
        # preço = total/0,57 arredondado para cima em 0,50
        esperado = -(-total / Fraction(57, 100) // 50) * 50
        self.assertEqual(d.resultado.preco_centavos, int(esperado))
        self.assertEqual(d.resultado.preco_centavos % 50, 0)

    def test_mudar_preco_da_materia_prima_muda_o_preco_do_produto(self):
        d = self.vela()
        antes = d.resultado.preco_centavos
        self.mp.atualizar(self.pote.id, self.pote.versao, "Pote Ficticio", "300,00", "50", "un")
        depois = self.pr.detalhe(d.produto.id).resultado.preco_centavos
        self.assertGreater(depois, antes)

    def test_arredondamento_configuravel(self):
        d = self.vela()
        p50 = d.resultado.preco_centavos
        self.assertEqual(self.pr.definir_arredondamento("1,00"), 100)
        p100 = self.pr.detalhe(d.produto.id).resultado.preco_centavos
        self.assertEqual(p100 % 100, 0)
        self.assertGreaterEqual(p100, p50)
        for ruim in ("0", "abc", ""):
            with self.assertRaises(ErroDeValidacao):
                self.pr.definir_arredondamento(ruim)
        self.assertEqual(self.pr.arredondamento_centavos(), 100)

    def test_componente_repetido_e_recusado(self):
        d = self.vela()
        with self.assertRaises(ErroDeNegocio) as c:
            self.pr.repo.componente_adicionar("c0ffee00-0000-0000-0000-000000000001", d.produto.id, d.produto.versao,
                                              self.cera.id, None, 1000, "2026-01-01 00:00:00.000")
        self.assertEqual(c.exception.codigo, "PR_COMPONENTE_DUPLICADO")
        self.assertEqual(self.pr.detalhe(d.produto.id).produto.versao, d.produto.versao)  # nada mudou
        self.assertNotIn("Cera Ficticia", [o.nome for o in self.pr.opcoes_receita(d.produto.id)])

    def test_alterar_e_remover_linha(self):
        d = self.vela()
        linha = next(l for l in d.receita if l.nome == "Cera Ficticia")
        d2 = self.pr.alterar_componente(linha.id, d.produto.id, d.produto.versao, "0,05")
        self.assertEqual(next(l for l in d2.receita if l.nome == "Cera Ficticia").qtd_milesimos, 50)
        self.assertEqual(d2.produto.versao, d.produto.versao + 1)
        d3 = self.pr.remover_componente(linha.id, d.produto.id, d2.produto.versao)
        self.assertEqual([l.nome for l in d3.receita], ["Pote Ficticio"])
        with self.assertRaises(ErroDeNegocio) as c:
            self.pr.remover_componente(linha.id, d.produto.id, d3.produto.versao)
        self.assertEqual(c.exception.codigo, "PR_LINHA_NAO_ENCONTRADA")

    def test_quantidade_invalida(self):
        d = self.vela()
        for q in ("0", "-1", "", "abc", "1,23456"):
            with self.assertRaises(ErroDeValidacao, msg=q):
                self.pr.adicionar_componente(d.produto.id, d.produto.versao, self.opcao_emb("Saquinho Ficticio"), q)

    def test_quantidade_quatro_casas_preserva_custo_e_edicao(self):
        d = self.pr.criar("Produto Ficticio", "base", "20", "20")
        d = self.pr.adicionar_componente(d.produto.id, d.produto.versao, self.opcao(d.produto.id, "Cera Ficticia"), "0,0065")
        self.assertEqual(d.receita[0].qtd_milesimos, Fraction(13, 2))
        self.assertEqual(d.resultado.custo_basico, Fraction(13 * 4790, 2000))
        d = self.pr.alterar_componente(d.receita[0].id, d.produto.id, d.produto.versao, "0,0075")
        self.assertEqual(d.receita[0].qtd_milesimos, Fraction(15, 2))

    def test_versao_velha_nao_altera_receita(self):
        d = self.vela()
        with self.assertRaises(ErroDeNegocio) as c:
            self.pr.adicionar_componente(d.produto.id, 1, self.opcao_emb("Saquinho Ficticio"), "1")
        self.assertEqual(c.exception.codigo, "PR_VERSAO_CONFLITO")
        self.assertEqual(len(self.pr.detalhe(d.produto.id).receita), 2)

    def test_materia_prima_inativa_continua_custando_e_nao_entra_em_linha_nova(self):
        d = self.vela()
        custo = d.resultado.custo_basico
        self.mp.inativar(self.cera.id, self.cera.versao)
        d2 = self.pr.detalhe(d.produto.id)
        self.assertEqual(d2.resultado.custo_basico, custo)
        self.assertFalse(next(l for l in d2.receita if l.nome == "Cera Ficticia").ativo)
        self.assertNotIn("Cera Ficticia", [o.nome for o in self.pr.opcoes_receita(d.produto.id)])
        outro = self.pr.criar("Outra Vela", "base", "20", "20")
        with self.assertRaises(ErroDeNegocio) as c:
            self.pr.repo.componente_adicionar("c0ffee00-0000-0000-0000-000000000002", outro.produto.id,
                                              outro.produto.versao, self.cera.id, None, 1000, "2026-01-01 00:00:00.000")
        self.assertEqual(c.exception.codigo, "PR_COMPONENTE_INVALIDO")

    def test_embalagem_individual_e_kit_no_mesmo_material(self):
        d = self.vela()
        d = self.pr.adicionar_embalagem(d.produto.id, d.produto.versao, self.opcao_emb("Saquinho Ficticio"), "1", "individual")
        d = self.pr.adicionar_embalagem(d.produto.id, d.produto.versao, self.opcao_emb("Saquinho Ficticio"), "2", "kit")
        self.assertEqual(len(d.embalagem), 2)
        with self.assertRaises(ErroDeNegocio) as c:
            self.pr.adicionar_embalagem(d.produto.id, d.produto.versao, self.opcao_emb("Saquinho Ficticio"), "1", "individual")
        self.assertEqual(c.exception.codigo, "PR_COMPONENTE_DUPLICADO")
        with self.assertRaises(ErroDeValidacao):
            self.pr.adicionar_embalagem(d.produto.id, d.produto.versao, self.opcao_emb("Saquinho Ficticio"), "1", "caixa")
        linha = d.embalagem[0]
        d = self.pr.alterar_embalagem(linha.id, d.produto.id, d.produto.versao, "3")
        d = self.pr.remover_embalagem(linha.id, d.produto.id, d.produto.versao)
        self.assertEqual(len(d.embalagem), 1)


class Kits(Base):
    def kit(self, nome="Kit Ficticio"):
        return self.pr.criar(nome, "kit", "20", "20")

    def test_kit_usa_custo_basico_do_produto(self):
        v = self.vela()
        v = self.pr.adicionar_embalagem(v.produto.id, v.produto.versao, self.opcao_emb("Saquinho Ficticio"), "1", "individual")
        k = self.kit()
        k = self.pr.adicionar_componente(k.produto.id, k.produto.versao, self.opcao(k.produto.id, "Vela Ficticia"), "3")
        self.assertEqual(k.resultado.custo_basico, 3 * v.resultado.custo_basico)  # sem embalagem da vela
        self.assertTrue(next(l for l in k.receita if l.e_produto))
        self.assertEqual(self.pr.detalhe(v.produto.id).usado_em, ["Kit Ficticio"])

    def test_produto_base_nao_aceita_produto(self):
        v = self.vela()
        outro = self.pr.criar("Outra", "base", "1", "1")
        self.assertNotIn("Vela Ficticia", [o.nome for o in self.pr.opcoes_receita(outro.produto.id)])
        with self.assertRaises(ErroDeNegocio) as c:
            self.pr.repo.componente_adicionar("c0ffee00-0000-0000-0000-000000000003", outro.produto.id,
                                              outro.produto.versao, None, v.produto.id, 1000, "2026-01-01 00:00:00.000")
        self.assertEqual(c.exception.codigo, "PR_BASE_SO_MATERIA")

    def test_ciclo_direto_e_indireto_sao_recusados(self):
        a, b, c = self.kit("Kit A"), self.kit("Kit B"), self.kit("Kit C")
        b = self.pr.adicionar_componente(b.produto.id, b.produto.versao, self.opcao(b.produto.id, "Kit A"), "1")  # B ⊃ A
        c = self.pr.adicionar_componente(c.produto.id, c.produto.versao, self.opcao(c.produto.id, "Kit B"), "1")  # C ⊃ B ⊃ A
        a = self.pr.detalhe(a.produto.id)
        # A não pode receber B nem C (fecharia o ciclo) nem a si mesmo
        self.assertEqual([o.nome for o in self.pr.opcoes_receita(a.produto.id) if o.tipo == "produto"], [])
        for alvo in (a.produto.id, b.produto.id, c.produto.id):
            with self.assertRaises(ErroDeNegocio) as e:
                self.pr.repo.componente_adicionar(str(uuid.uuid4()), a.produto.id, a.produto.versao,
                                                  None, alvo, 1000, "2026-01-01 00:00:00.000")
            self.assertEqual(e.exception.codigo, "PR_CICLO", alvo)
        # nada mudou
        self.assertEqual(self.pr.detalhe(a.produto.id).receita, [])
        self.assertEqual(self.pr.detalhe(a.produto.id).produto.versao, a.produto.versao)

    def test_ciclo_indireto_pelo_procedure(self):
        a, b = self.kit("Kit A"), self.kit("Kit B")
        self.pr.adicionar_componente(b.produto.id, b.produto.versao, self.opcao(b.produto.id, "Kit A"), "1")
        with self.assertRaises(ErroDeNegocio) as e:
            self.pr.repo.componente_adicionar("c0ffee00-0000-0000-0000-000000000009", a.produto.id, a.produto.versao,
                                              None, b.produto.id, 1000, "2026-01-01 00:00:00.000")
        self.assertEqual(e.exception.codigo, "PR_CICLO")

    def test_nao_inativa_produto_usado_em_kit_ativo(self):
        v = self.vela()
        k = self.kit()
        self.pr.adicionar_componente(k.produto.id, k.produto.versao, self.opcao(k.produto.id, "Vela Ficticia"), "1")
        with self.assertRaises(ErroDeNegocio) as c:
            self.pr.inativar(v.produto.id, v.produto.versao)
        self.assertEqual(c.exception.codigo, "PR_EM_USO")
        self.assertIn("Kit Ficticio", c.exception.mensagem)
        self.assertTrue(self.pr.detalhe(v.produto.id).produto.ativo)

    def test_inativa_se_o_kit_ja_esta_inativo(self):
        v = self.vela()
        k = self.kit()
        k = self.pr.adicionar_componente(k.produto.id, k.produto.versao, self.opcao(k.produto.id, "Vela Ficticia"), "1")
        self.pr.inativar(k.produto.id, k.produto.versao)
        self.assertFalse(self.pr.inativar(v.produto.id, v.produto.versao).produto.ativo)

    def test_kit_nao_vira_base_com_produtos_na_receita(self):
        self.vela()
        k = self.kit()
        k = self.pr.adicionar_componente(k.produto.id, k.produto.versao, self.opcao(k.produto.id, "Vela Ficticia"), "1")
        with self.assertRaises(ErroDeNegocio) as c:
            self.pr.atualizar(k.produto.id, k.produto.versao, "Kit Ficticio", "base", "20", "20")
        self.assertEqual(c.exception.codigo, "PR_TIPO_COM_PRODUTOS")
        self.assertEqual(self.pr.detalhe(k.produto.id).produto.tipo, "kit")

    def test_produto_inativo_nao_aparece_como_opcao(self):
        v = self.vela()
        self.pr.inativar(v.produto.id, v.produto.versao)
        k = self.kit()
        self.assertEqual([o for o in self.pr.opcoes_receita(k.produto.id) if o.tipo == "produto"], [])


class Seguranca(Base):
    def test_app_nao_le_nem_escreve_tabelas_de_produto(self):
        for sql in ("SELECT * FROM t_produto", "SELECT * FROM t_produto_componente",
                    "INSERT INTO t_configuracao VALUES ('x', 1)", "DELETE FROM t_produto_embalagem",
                    "UPDATE t_configuracao SET valor_inteiro = 1"):
            with self.assertRaises(sqlite3.DatabaseError, msg=sql):
                self.banco.con.execute(sql)

    def test_falha_no_meio_nao_grava_nada(self):
        d = self.vela()
        con = sqlite3.connect(self.caminho)
        antes = con.execute("SELECT (SELECT COUNT(*) FROM t_produto_componente), (SELECT versao FROM t_produto)").fetchone()
        con.close()
        with self.assertRaises(ErroDeNegocio):  # duplicado estoura no INSERT, depois de passar nas checagens
            self.pr.repo.componente_adicionar("c0ffee00-0000-0000-0000-000000000010", d.produto.id, d.produto.versao,
                                              self.pote.id, None, 1000, "2026-01-01 00:00:00.000")
        con = sqlite3.connect(self.caminho)
        depois = con.execute("SELECT (SELECT COUNT(*) FROM t_produto_componente), (SELECT versao FROM t_produto)").fetchone()
        con.close()
        self.assertEqual(antes, depois)

    def test_constraints_do_banco_valem_mesmo_sem_validacao_do_app(self):
        d = self.pr.criar("Vela", "base", "20", "20")
        con = sqlite3.connect(self.caminho)
        con.execute("PRAGMA foreign_keys = ON")
        casos = [  # (sql, trecho esperado na mensagem)
            ("INSERT INTO t_produto VALUES ('00000000-0000-0000-0000-000000000001','Ab','ab','base',6000,4000,1,1,'x','x')",
             "ck_produto_percentuais"),
            (f"INSERT INTO t_produto_componente VALUES ('00000000-0000-0000-0000-000000000002','{d.produto.id}',NULL,NULL,1000)",
             "ck_componente_um_so"),
            (f"INSERT INTO t_produto_componente VALUES ('00000000-0000-0000-0000-000000000003','{d.produto.id}',NULL,'{d.produto.id}',1000)",
             "ck_componente_nao_a_si"),
            (f"INSERT INTO t_produto_componente VALUES ('00000000-0000-0000-0000-000000000004','{d.produto.id}','{self.cera.id}',NULL,0)",
             "CHECK constraint failed"),
        ]
        for sql, trecho in casos:
            with self.assertRaises(sqlite3.IntegrityError, msg=sql) as e:
                con.execute(sql)
            self.assertIn(trecho, str(e.exception))
        con.close()


if __name__ == "__main__":
    unittest.main()
