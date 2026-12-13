"""Importação dos produtos da planilha (.ods FICTÍCIA) para o banco."""
import unittest
from fractions import Fraction

from atelie.cli import sincronizar
from atelie.sync import importar_produtos as imp
from atelie.sync import ods
from atelie.sync import embalagens
from tests.support import banco_com_produtos, ods_com_abas

F = ("", "", "", "")  # linhas de enchimento do topo das abas


def planilha(pasta=None, mp_aba=None):
    produtos = [["← voltar"], ["CADASTRO"], ["PRODUTO", "TIPO", "SITUAÇÃO"],
                ["Vela A", "Produto-base", "✓"], ["Vela B", "Produto-base"], ["Kit X", "Kit"],
                ["Kit Ciclo1", "Kit"], ["Kit Ciclo2", "Kit"], ["Vela Existente", "Produto-base"],
                ["Vela Sem Percentuais", "Produto-base"], ["Coisa Estranha", "Outro"], [None, None]]
    custos = [["← voltar"], ["Produto", "Categoria", "Custo", "Apres.", "Mat.", "Indiretos", "Lucro"],
              ["Vela A", "Produto-base", None, None, None, ("pct", 0.2), ("pct", 0.23)],
              ["Vela B", "Produto-base", None, None, None, ("pct", 0.2), ("pct", 0.2025)],
              ["Kit X", "Kit", None, None, None, ("pct", 0.2), ("pct", 0.15)],
              ["Kit Ciclo1", "Kit", None, None, None, ("pct", 0.1), ("pct", 0.1)],
              ["Kit Ciclo2", "Kit", None, None, None, ("pct", 0.1), ("pct", 0.1)],
              ["Vela Existente", "Produto-base", None, None, None, ("pct", 0.5), ("pct", 0.3)],
              ["Coisa Estranha", "Outro", None, None, None, ("pct", 0.2), ("pct", 0.2)]]
    comp = [["← voltar"], ["RECEITAS"], ["EDITE"], ["Produto", "Selecionar componente ▾", "Qtd."],
            ["Vela A", "MP • Cera Ficticia", 0.033], ["Vela A", "MP • Pote Ficticio", 1],
            ["Vela A", "MP • Cera Ficticia", 0.01],                       # repetida: soma 0,043
            ["Vela A", "MP • Material Que Nao Existe", 1],                # inexistente
            ["Vela A", "MP • Fita Inativa", 1],                           # inativa
            ["Vela A", "MP • Pote Ficticio", 0],                          # quantidade 0 (também repetida)
            ["Vela B", "MP • Cera Ficticia", 1], ["Vela B", "Produto • Vela A", 1],   # base não aceita produto
            ["Vela Existente", "MP • Cera Ficticia", 99],                 # produto existente: nunca tocado
            [None, None, None],
            ["MONTAGEM DE KITS • COMBINE PRODUTOS E MATÉRIAS-PRIMAS"], ["Kit", "Componente ▾", "Qtd."],
            ["Kit X", "Produto • Vela A", 2], ["Kit X", "Produto • Vela B", 1], ["Kit X", "Produto • Vela A", 1],
            ["Kit X", "MP • Caixa Ficticia", 1], ["Kit X", "Produto • Vela Fantasma", 1],
            ["Kit Ciclo1", "Produto • Kit Ciclo2", 1], ["Kit Ciclo2", "Produto • Kit Ciclo1", 1]]
    apres = [["← voltar"], ["EMBALAGENS"], ["EDITE"], ["Produto vendido", "Apresentação", "Material", "Qtd."],
             ["Vela A", "Individual", "MP • Saquinho Ficticio", 1], ["Vela A", "Individual", "MP • Saquinho Ficticio", 1],
             ["Kit X", "Kit", "MP • Caixa Ficticia", 1], ["Kit X", "Kit", "MP • Saquinho Ficticio", 0],
             ["Vela Existente", "Individual", "MP • Saquinho Ficticio", 1]]
    abas = {"MatériasPrimas": mp_aba} if mp_aba else {}
    abas.update({"Produtos": produtos, "CustosProdutos": custos, "Composições": comp, "Apresentações": apres})
    return ods_com_abas(abas, pasta)


class Base(unittest.TestCase):
    def setUp(self):
        self.caminho_db, self.banco, self.mp, self.pr = banco_com_produtos()
        self.addCleanup(self.banco.fechar)
        self.cera = self.mp.criar("Cera Ficticia", "47,90", "1", "kg")
        self.pote = self.mp.criar("Pote Ficticio", "166,38", "50", "un")
        self.saco = self.mp.criar("Saquinho Ficticio", "7,99", "10", "un")
        self.caixa = self.mp.criar("Caixa Ficticia", "73,73", "10", "un")
        inativa = self.mp.criar("Fita Inativa", "1", "1", "m")
        self.mp.inativar(inativa.id, inativa.versao)
        existente = self.pr.criar("Vela Existente", "base", "10", "10")
        self.existente = existente.produto
        self.arq = planilha()


class Plano(Base):
    def test_le_aba_qualquer_sem_alterar_o_arquivo(self):
        antes = self.arq.read_bytes()
        linhas = ods.ler_aba(self.arq, "Composições")
        self.assertEqual(linhas[4][:3], ["Vela A", "MP • Cera Ficticia", linhas[4][2]])
        self.assertEqual(str(linhas[4][2]), "0.033")
        self.assertEqual(ods.ler_aba(self.arq, "produtos")[3][0], "Vela A")  # aba sem acento/maiúscula
        self.assertEqual(self.arq.read_bytes(), antes)

    def test_produtos_novos_existentes_e_problemas(self):
        plano = imp.montar_plano(self.arq, self.mp, self.pr)
        self.assertEqual([p.nome for p in plano.criar], ["Vela A", "Vela B", "Kit X", "Kit Ciclo1", "Kit Ciclo2"])
        self.assertEqual(plano.existentes, ["Vela Existente"])
        texto = "\n".join(plano.problemas)
        for esperado in ("Vela Sem Percentuais", "Coisa Estranha", "Material Que Nao Existe", "Fita Inativa",
                         "quantidade “0” inválida", "produto-base não aceita produto", "Vela Fantasma", "ciclo"):
            self.assertIn(esperado, texto)

    def test_percentuais_viram_pontos_base_e_linhas_repetidas_somam(self):
        plano = imp.montar_plano(self.arq, self.mp, self.pr)
        a, b, kit = plano.criar[0], plano.criar[1], plano.criar[2]
        self.assertEqual((a.indiretos_bp, a.lucro_bp, b.lucro_bp), (2000, 2300, 2025))
        self.assertEqual(a.componentes[("mp", "cera ficticia")][1], 43)           # 0,033 + 0,010
        self.assertEqual(a.embalagens[("individual", "saquinho ficticio")][1], 2000)  # duas linhas de 1
        self.assertEqual(kit.componentes[("produto", "vela a")][1], 3000)         # 2 + 1
        self.assertEqual(sum("somada" in x for x in plano.avisos), 3)

    def test_ciclo_entre_kits_pula_so_a_linha_que_fecha(self):
        plano = imp.montar_plano(self.arq, self.mp, self.pr)
        c1, c2 = plano.criar[3], plano.criar[4]
        self.assertEqual(len(c1.componentes) + len(c2.componentes), 1)


class Aplicar(Base):
    def importar(self):
        plano = imp.montar_plano(self.arq, self.mp, self.pr)
        return plano, imp.aplicar(plano, self.mp, self.pr)

    def por_nome(self):
        return {i.produto.nome: self.pr.detalhe(i.produto.id) for i in self.pr.listar(incluir_inativos=True)}

    def test_cria_produtos_receitas_e_embalagens(self):
        plano, res = self.importar()
        self.assertEqual((res.criados, res.problemas), (5, []))
        d = self.por_nome()
        a = d["Vela A"]
        self.assertEqual({l.nome: l.qtd_milesimos for l in a.receita}, {"Cera Ficticia": 43, "Pote Ficticio": 1000})
        self.assertEqual([(l.nome, l.apresentacao, l.qtd_milesimos) for l in a.embalagem],
                         [("Saquinho Ficticio", "individual", 2000)])
        self.assertEqual((a.produto.indiretos_bp, a.produto.lucro_bp, a.produto.tipo), (2000, 2300, "base"))
        kit = d["Kit X"]
        self.assertEqual(kit.produto.tipo, "kit")
        self.assertEqual({(l.nome, l.e_produto): l.qtd_milesimos for l in kit.receita},
                         {("Vela A", True): 3000, ("Vela B", True): 1000, ("Caixa Ficticia", False): 1000})
        self.assertEqual(a.usado_em, ["Kit X"])

    def test_custo_importado_confere_com_conta_a_mao(self):
        self.importar()
        a = self.por_nome()["Vela A"]
        esperado = Fraction(43 * 4790, 1000) + Fraction(16638, 50) + Fraction(2000 * 799, 1000 * 10)
        self.assertEqual(a.resultado.materiais, esperado)

    def test_produto_existente_nao_e_tocado_e_segunda_rodada_nao_muda_nada(self):
        antes = self.pr.detalhe(self.existente.id)
        self.importar()
        depois = self.pr.detalhe(self.existente.id)
        self.assertEqual((antes.produto, antes.receita, antes.embalagem), (depois.produto, depois.receita, depois.embalagem))
        total = len(self.pr.listar(incluir_inativos=True))
        plano2 = imp.montar_plano(self.arq, self.mp, self.pr)
        self.assertTrue(plano2.sem_mudancas)
        self.assertEqual(len(self.pr.listar(incluir_inativos=True)), total)

    def test_planilha_nao_e_alterada(self):
        antes = self.arq.read_bytes()
        self.importar()
        self.assertEqual(self.arq.read_bytes(), antes)

    def test_sincroniza_embalagem_existente_e_e_idempotente(self):
        plano = embalagens.conferir(self.arq, self.mp, self.pr)
        self.assertEqual(len(plano.alteracoes), 1)
        embalagens.aplicar(plano, self.pr)
        linha = self.pr.detalhe(self.existente.id).embalagem[0]
        self.assertEqual((linha.nome, linha.qtd_milesimos), ("Saquinho Ficticio", 1000))
        self.assertEqual(embalagens.conferir(self.arq, self.mp, self.pr).alteracoes, [])
        self.pr.alterar_embalagem(linha.id, self.existente.id,
                                  self.pr.detalhe(self.existente.id).produto.versao, "2")
        plano = embalagens.conferir(self.arq, self.mp, self.pr)
        embalagens.aplicar(plano, self.pr)
        self.assertEqual(self.pr.detalhe(self.existente.id).embalagem[0].qtd_milesimos, 1000)

    def test_embalagem_so_no_banco_e_reportada_e_preservada(self):
        from atelie.services.produto_service import Opcao
        self.pr.adicionar_embalagem(self.existente.id, self.existente.versao,
                                   Opcao("mp", self.caixa.id, self.caixa.nome, self.caixa.unidade), "1", "individual")
        plano = embalagens.conferir(self.arq, self.mp, self.pr)
        self.assertTrue(any("Caixa Ficticia" in a and "só no banco" in a for a in plano.avisos))
        embalagens.aplicar(plano, self.pr)
        self.assertEqual(len(self.pr.detalhe(self.existente.id).embalagem), 2)

    def test_linha_invalida_impede_alteracao_parcial_do_produto(self):
        arq = ods_com_abas({"Apresentações": [["topo"], [], [], ["Produto"],
            ["Vela Existente", "Individual", "MP • Saquinho Ficticio", 1],
            ["Vela Existente", "Individual", "MP • Saquinho Ficticio", 0]]})
        plano = embalagens.conferir(arq, self.mp, self.pr)
        self.assertTrue(plano.problemas)
        self.assertEqual(plano.alteracoes, [])

    def test_observacoes_sao_importadas_e_atualizadas(self):
        arq = ods_com_abas({"Apresentações": [["topo"], [], [], ["Produto"],
            ["Vela Existente", "Individual", "MP • Saquinho Ficticio", 1, None, None, "Laço azul"],
            ["Vela Existente", "Individual", "MP • Saquinho Ficticio", 2, None, None, "Etiqueta"]]})
        plano = embalagens.conferir(arq, self.mp, self.pr)
        embalagens.aplicar(plano, self.pr)
        linha = self.pr.detalhe(self.existente.id).embalagem[0]
        self.assertEqual((linha.qtd_milesimos, linha.observacao), (3000, "Laço azul\nEtiqueta"))
        self.assertFalse(embalagens.conferir(arq, self.mp, self.pr).alteracoes)
        self.pr.observar_embalagem(linha.id, self.existente.id,
                                   self.pr.detalhe(self.existente.id).produto.versao, "outra")
        embalagens.aplicar(embalagens.conferir(arq, self.mp, self.pr), self.pr)
        self.assertEqual(self.pr.detalhe(self.existente.id).embalagem[0].observacao, "Laço azul\nEtiqueta")


class Terminal(Base):
    def rodar(self, *extra):
        saida = []
        # a aba MatériasPrimas espelha o banco: a sincronização das matérias-primas fica "já iguais"
        mp_aba = [["início"], ["Material", "Preço", "Itens", "Unidade", "Preço/un", "Link"]] + [
            [m.nome, m.preco_pacote_centavos / 100, m.qtd_pacote_milesimos / 1000, m.unidade, None, None]
            for m in self.mp.listar()]
        self.arq = planilha(mp_aba=mp_aba)
        codigo = sincronizar.main([str(self.arq), "--db", str(self.caminho_db), *extra], saida=saida.append)
        return codigo, "\n".join(saida)

    def test_simular_mostra_o_plano_e_nao_grava(self):
        codigo, texto = self.rodar("--importar-produtos", "--simular")
        self.assertIn("+ Vela A", texto)
        self.assertIn("(--simular) Nada foi alterado.", texto)
        self.assertEqual(len(self.pr.listar(incluir_inativos=True)), 1)

    def test_importa_com_backup_e_avisa_problemas(self):
        codigo, texto = self.rodar("--importar-produtos")
        self.assertEqual(codigo, 3)  # há linhas puladas: o código de saída avisa
        self.assertIn("5 produto(s) criado(s)", texto)
        self.assertIn("Cópia de segurança do banco", texto)
        self.assertEqual(len(self.pr.listar(incluir_inativos=True)), 6)
        self.assertEqual(len(list(self.caminho_db.parent.glob("*.backup-*"))), 1)

    def test_sem_a_flag_nada_de_produtos_e_segunda_rodada_nao_cria_nada(self):
        self.rodar()
        self.assertEqual(len(self.pr.listar(incluir_inativos=True)), 1)
        self.rodar("--importar-produtos")
        codigo, texto = self.rodar("--importar-produtos")
        self.assertIn("Nenhum produto novo para importar.", texto)
        self.assertEqual(len(self.pr.listar(incluir_inativos=True)), 6)


if __name__ == "__main__":
    unittest.main()
