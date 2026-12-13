"""Regras puras do produto: validação e custo/preço (dados fictícios)."""
import unittest
from fractions import Fraction

from atelie.domain import custos
from atelie.domain.custos import Calculadora, CicloDeProdutos, Linha, ProdutoCusto
from atelie.domain.errors import ErroDeValidacao
from atelie.domain.money import fmt_percentual, parse_percentual_bp
from atelie.domain.produto import validar, validar_arredondamento, validar_quantidade


class Percentuais(unittest.TestCase):
    def test_formatos_aceitos(self):
        for texto, bp in (("20", 2000), ("20,5", 2050), ("20%", 2000), (" 12.34 % ", 1234), ("0", 0)):
            self.assertEqual(parse_percentual_bp(texto, "x", "o percentual"), bp, texto)

    def test_rejeita_invalidos(self):
        for texto in ("", "abc", "1,234", "-5"):
            with self.assertRaises(ErroDeValidacao, msg=texto):
                parse_percentual_bp(texto, "x", "o percentual")

    def test_formatacao(self):
        self.assertEqual([fmt_percentual(b) for b in (2000, 2050, 1234, 0)], ["20", "20,5", "12,34", "0"])


class Validacao(unittest.TestCase):
    def test_valido(self):
        d = validar("  Vela   40 mL - Baunilha ", "base", "20", "23")
        self.assertEqual((d.nome, d.nome_chave, d.tipo, d.indiretos_bp, d.lucro_bp),
                         ("Vela 40 mL - Baunilha", "vela 40 ml - baunilha", "base", 2000, 2300))

    def test_campos_invalidos(self):
        casos = [("A", "base", "20", "20", "nome"), ("Vela", "caixa", "20", "20", "tipo"),
                 ("Vela", "base", "x", "20", "indiretos"), ("Vela", "kit", "20", "", "lucro"),
                 ("Vela", "kit", "60", "40", "lucro"), ("Vela", "kit", "80", "30", "lucro"),
                 ("x" * 121, "base", "20", "20", "nome")]
        for nome, tipo, ind, luc, campo in casos:
            with self.assertRaises(ErroDeValidacao, msg=(nome, tipo, ind, luc)) as ctx:
                validar(nome, tipo, ind, luc)
            self.assertEqual(ctx.exception.campo, campo)

    def test_quantidade_e_arredondamento(self):
        self.assertEqual(validar_quantidade("0,033"), 33)
        self.assertEqual(validar_quantidade("0,0065"), Fraction(13, 2))
        for ruim in ("0", "", "-1", "1,23456"):
            with self.assertRaises(ErroDeValidacao, msg=ruim):
                validar_quantidade(ruim)
        self.assertEqual(validar_arredondamento("0,50"), 50)
        with self.assertRaises(ErroDeValidacao):
            validar_arredondamento("0")


def mp(qtd, preco_pacote, qtd_pacote):
    return Linha(qtd_milesimos=qtd, preco_pacote_centavos=preco_pacote, qtd_pacote_milesimos=qtd_pacote)


def prod(id_, tipo="base", ind=2000, luc=2000, linhas=(), emb=()):
    return ProdutoCusto(id_, tipo, ind, luc, tuple(linhas), tuple(emb))


class Custos(unittest.TestCase):
    def test_linha_de_materia_prima_e_exata(self):
        # 0,033 kg de um pacote de 1 kg a R$ 47,90 = R$ 1,5807 -> 158,07 centavos, sem arredondar antes
        self.assertEqual(custos.custo_linha(mp(33, 4790, 1000), None), Fraction(33 * 4790, 1000))

    def test_produto_base_e_preco_arredondado_para_cima(self):
        # materiais 8,40; indiretos 20% + lucro 23% -> 8,40 / 0,57 = 14,7368 -> R$ 15,00 (passo 0,50)
        p = prod("a", ind=2000, luc=2300, linhas=[mp(1000, 760, 1000)], emb=[mp(1000, 80, 1000)])
        r = Calculadora({"a": p}, 50).resultado("a")
        self.assertEqual((r.custo_basico, r.embalagem, r.materiais), (Fraction(760), Fraction(80), Fraction(840)))
        self.assertEqual(r.preco_centavos, 1500)
        self.assertFalse(r.pendente)
        # lucro líquido = preço − materiais − preço × indiretos = 1500 − 840 − 300
        self.assertEqual(r.lucro_liquido, Fraction(360))
        self.assertEqual(r.margem, Fraction(360, 1500))

    def test_preco_exato_nao_sobe_um_passo(self):
        # 8,50 / (1 − 0,15) = 10,00 exato: o teto de 0,50 deve manter 10,00 (nada de erro de ponto flutuante)
        p = prod("a", ind=1000, luc=500, linhas=[mp(1000, 850, 1000)])
        self.assertEqual(Calculadora({"a": p}, 50).resultado("a").preco_centavos, 1000)

    def test_passo_diferente(self):
        p = prod("a", ind=2000, luc=2000, linhas=[mp(1000, 1000, 1000)])  # 10,00/0,6 = 16,67
        self.assertEqual(Calculadora({"a": p}, 100).resultado("a").preco_centavos, 1700)
        self.assertEqual(Calculadora({"a": p}, 1).resultado("a").preco_centavos, 1667)

    def test_receita_vazia_fica_pendente(self):
        r = Calculadora({"a": prod("a")}, 50).resultado("a")
        self.assertTrue(r.pendente)
        self.assertEqual((r.preco_centavos, r.lucro_liquido, r.margem), (None, None, None))

    def test_so_embalagem_nao_pendente_mas_receita_vazia_sim(self):
        # a planilha só olha materiais totais > 0
        p = prod("a", emb=[mp(1000, 80, 1000)])
        self.assertFalse(Calculadora({"a": p}, 50).resultado("a").pendente)

    def test_kit_usa_custo_basico_do_produto_sem_embalagem_nem_margem(self):
        vela = prod("vela", linhas=[mp(1000, 760, 1000)], emb=[mp(1000, 80, 1000)])
        kit = prod("kit", "kit", linhas=[Linha(3000, produto_id="vela"), mp(1000, 100, 1000)],
                   emb=[mp(1000, 737, 1000)])
        c = Calculadora({"vela": vela, "kit": kit}, 50)
        r = c.resultado("kit")
        self.assertEqual(r.custo_basico, Fraction(3 * 760 + 100))  # nada de 80 de embalagem da vela
        self.assertEqual(r.embalagem, Fraction(737))

    def test_kit_dentro_de_kit(self):
        a = prod("a", linhas=[mp(1000, 100, 1000)])
        k1 = prod("k1", "kit", linhas=[Linha(2000, produto_id="a")])
        k2 = prod("k2", "kit", linhas=[Linha(1000, produto_id="k1"), Linha(1000, produto_id="a")])
        self.assertEqual(Calculadora({"a": a, "k1": k1, "k2": k2}, 50).custo_basico("k2"), Fraction(300))

    def test_ciclo_e_detectado(self):
        k1 = prod("k1", "kit", linhas=[Linha(1000, produto_id="k2")])
        k2 = prod("k2", "kit", linhas=[Linha(1000, produto_id="k1")])
        with self.assertRaises(CicloDeProdutos):
            Calculadora({"k1": k1, "k2": k2}, 50).custo_basico("k1")

    def test_arredondar_para_exibir(self):
        self.assertEqual([custos.arredondar_centavos(Fraction(x)) for x in ("158.07", "0.5", "1.5", "2.4999")],
                         [158, 1, 2, 2])

    def test_preco_nunca_menor_que_o_custo_e_multiplo_do_passo(self):
        for centavos in (1, 99, 337, 12345):
            for ind, luc in ((0, 0), (500, 1500), (2000, 4000), (4999, 5000)):
                p = prod("a", ind=ind, luc=luc, linhas=[mp(1000, centavos, 1000)])
                r = Calculadora({"a": p}, 50).resultado("a")
                self.assertEqual(r.preco_centavos % 50, 0)
                self.assertGreaterEqual(r.preco_centavos, centavos)
                self.assertGreaterEqual(r.lucro_liquido, 0)


if __name__ == "__main__":
    unittest.main()
