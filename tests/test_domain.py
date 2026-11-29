import unittest
from decimal import Decimal

from atelie.domain.errors import ErroDeValidacao
from atelie.domain.materia_prima import chave_nome, validar
from atelie.domain.money import (fmt_brl, fmt_brl4, fmt_qtd, parse_centavos, parse_milesimos,
                                 preco_unitario)


class Dinheiro(unittest.TestCase):
    def test_formatos_aceitos(self):
        for txt, esperado in [("78,99", 7899), ("78.99", 7899), ("R$ 1.234,56", 123456), ("1.234", 123400),
                              ("0", 0), ("12", 1200), (" 5,5 ", 550)]:
            self.assertEqual(parse_centavos(txt), esperado, txt)

    def test_rejeita(self):
        for txt in ["", "abc", "-1", "1,234", "1,2,3", "R$"]:
            with self.assertRaises(ErroDeValidacao, msg=txt):
                parse_centavos(txt)

    def test_quantidade(self):
        self.assertEqual(parse_milesimos("0,033"), 33)
        self.assertEqual(parse_milesimos("1.000"), 1_000_000)
        self.assertEqual(parse_milesimos("50"), 50_000)
        with self.assertRaises(ErroDeValidacao):
            parse_milesimos("0,0001")

    def test_preco_unitario_igual_a_planilha(self):
        self.assertEqual(preco_unitario(7899, 10_000), Decimal("7.8990"))      # Vidro cubo
        self.assertEqual(preco_unitario(16638, 50_000), Decimal("3.3276"))     # Potes
        self.assertEqual(preco_unitario(2990, 200_000), Decimal("0.1495"))     # Fitilho
        self.assertEqual(preco_unitario(4790, 1_000), Decimal("47.9000"))      # Cera (kg)

    def test_formatacao(self):
        self.assertEqual(fmt_brl(123456), "R$ 1.234,56")
        self.assertEqual(fmt_brl4(Decimal("0.1495")), "R$ 0,1495")
        self.assertEqual((fmt_qtd(1000), fmt_qtd(33), fmt_qtd(1500)), ("1", "0,033", "1,5"))


class Validacao(unittest.TestCase):
    def test_chave_ignora_acento_caixa_espacos(self):
        self.assertEqual(chave_nome("  Álcool   de Cereais "), chave_nome("alcool de cereais"))

    def test_campos_com_erro_apontam_o_campo(self):
        casos = [(dict(nome="a"), "nome"), (dict(preco="x"), "preco"), (dict(qtd="0"), "quantidade"),
                 (dict(unidade="xx"), "unidade"), (dict(link="ftp://a"), "link")]
        base = dict(nome="Cera", preco="10", qtd="1", unidade="kg", link="")
        for troca, campo in casos:
            with self.assertRaises(ErroDeValidacao) as c:
                validar(**{**base, **troca})
            self.assertEqual(c.exception.campo, campo)

    def test_valido(self):
        d = validar("  Cera  de coco ", "47,90", "1", "kg", " https://loja.com/x ")
        self.assertEqual((d.nome, d.preco_pacote_centavos, d.qtd_pacote_milesimos, d.link_compra),
                         ("Cera de coco", 4790, 1000, "https://loja.com/x"))


if __name__ == "__main__":
    unittest.main()
