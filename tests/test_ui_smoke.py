"""Fumaça da interface: abre a janela de verdade e percorre os fluxos. Pula sem display/tkinter."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from atelie.ui import entrada

entrada.ajustar()   # ANTES do primeiro Tk() do processo: o X guarda o método de entrada do primeiro e ficaria lento (ibus)
try:
    import tkinter as tk
    _raiz = tk.Tk()
    _raiz.destroy()
    TEM_TELA = True
except Exception:  # sem python3-tk ou sem display
    TEM_TELA = False


@unittest.skipUnless(TEM_TELA, "sem tkinter/display")
class FluxosDaTela(unittest.TestCase):
    def setUp(self):
        from atelie.ui.app import App
        from .support import banco_temporario
        self.cfg = tempfile.mkdtemp()
        self._env = mock.patch.dict(os.environ, {"ATELIE_CONFIG_DIR": self.cfg})
        self._env.start()
        _, self.banco, self.svc = banco_temporario()
        self.msg = mock.patch("tkinter.messagebox.askyesno", return_value=True).start()
        mock.patch("tkinter.messagebox.showwarning").start()
        self.app = App(self.svc)
        self.app.update()
        self.pg = self.app.atual

    def tearDown(self):
        self.app.destroy()
        self.banco.fechar()
        mock.patch.stopall()

    def preencher(self, nome, preco, qtd, un, link=""):
        self.pg.novo()
        for c, v in zip(("nome", "preco", "quantidade", "unidade", "link"), (nome, preco, qtd, un, link)):
            self.pg.v[c].set(v)

    def test_tela_vazia_mostra_orientacao(self):
        self.assertEqual(len(self.pg.tv.get_children()), 0)
        self.assertIn("Nenhuma matéria-prima", self.pg.vazio.cget("text"))

    def test_criar_editar_e_preco_unitario_ao_vivo(self):
        self.preencher("Fio de Juta", "36,90", "200", "m")
        self.assertEqual(self.pg.v_unitario.get(), "R$ 0,1845 / m")
        self.pg.salvar()
        self.assertEqual(len(self.pg.tv.get_children()), 1)
        self.assertIn("✓ Salvo", self.app.lbl_msg.cget("text"))
        self.assertFalse(self.pg.sujo())
        self.pg.v["preco"].set("40,00")
        self.assertTrue(self.pg.sujo())
        self.pg.salvar()
        self.assertEqual(self.svc.listar()[0].versao, 2)

    def test_erro_aparece_no_campo_e_nada_e_salvo(self):
        self.preencher("Cera", "abc", "1", "kg")
        self.pg.salvar()
        self.assertIn("número válido", self.pg.erros["preco"].cget("text"))
        self.assertEqual(self.svc.listar(), [])

    def test_duplicado(self):
        self.preencher("Cera", "10", "1", "kg"); self.pg.salvar()
        self.preencher("CERA", "11", "1", "kg"); self.pg.salvar()
        self.assertIn("Já existe", self.pg.erros["nome"].cget("text"))
        self.assertEqual(len(self.svc.listar()), 1)

    def test_inativar_filtro_e_reativar(self):
        self.preencher("Cera", "10", "1", "kg"); self.pg.salvar()
        self.pg._inativar()
        self.assertEqual(len(self.pg.tv.get_children()), 0)
        self.pg._alternar_inativas()
        self.assertEqual(len(self.pg.tv.get_children()), 1)
        self.pg.tv.selection_set(self.pg.tv.get_children()[0]); self.app.update()
        self.assertFalse(self.pg.atual.ativo)
        self.pg._reativar()
        self.assertTrue(self.svc.listar()[0].ativo)

    def test_busca_e_filtro_de_unidade(self):
        for n, p, q, u in [("Fita de cetim", "12,45", "10", "m"), ("Álcool", "33,90", "1", "L")]:
            self.preencher(n, p, q, u); self.pg.salvar()
        self.pg.v_busca.set("alcool"); self.app.update()
        self.assertEqual(len(self.pg.tv.get_children()), 1)
        self.pg.v_busca.set(""); self.pg._filtrar_unidade("m"); self.app.update()
        self.assertEqual(len(self.pg.tv.get_children()), 1)

    def test_guarda_de_alteracoes_nao_salvas(self):
        self.preencher("Cera", "10", "1", "kg"); self.pg.salvar()
        self.pg.v["nome"].set("Cera alterada")
        self.msg.return_value = False  # usuário escolhe NÃO descartar
        self.pg.novo()
        self.assertEqual(self.pg.v["nome"].get(), "Cera alterada")
        self.msg.return_value = True
        self.pg.novo()
        self.assertEqual(self.pg.v["nome"].get(), "")

    def test_tema_alterna_e_persiste_sem_perder_rascunho(self):
        from atelie.ui import theme
        self.preencher("Rascunho", "1", "1", "un")
        self.app.alternar_tema(); self.app.update()
        self.assertEqual(theme.chave_atual(), "escuro")
        self.assertEqual(theme.carregar_preferencia(), "escuro")
        self.assertEqual(self.app.atual.v["nome"].get(), "Rascunho")
        self.app.alternar_tema(); self.app.update()
        self.assertEqual(theme.chave_atual(), "claro")

    def test_navegacao_para_telas_em_breve_e_volta(self):
        for k in ("inicio", "produtos", "pedidos", "mp"):
            self.app.ir(k); self.app.update()


@unittest.skipUnless(TEM_TELA, "sem tkinter/display")
class PaginaDeProdutos(unittest.TestCase):
    def setUp(self):
        from atelie.ui.app import App
        from .support import banco_com_produtos
        self.cfg = tempfile.mkdtemp()
        self._env = mock.patch.dict(os.environ, {"ATELIE_CONFIG_DIR": self.cfg})
        self._env.start()
        _, self.banco, self.mp, self.pr = banco_com_produtos()
        self.cera = self.mp.criar("Cera Ficticia", "47,90", "1", "kg")
        self.saco = self.mp.criar("Saquinho Ficticio", "7,99", "10", "un")
        self.msg = mock.patch("tkinter.messagebox.askyesno", return_value=True).start()
        self.aviso = mock.patch("tkinter.messagebox.showwarning").start()
        self.app = App(self.mp, self.pr)
        self.app.withdraw()   # a janela não precisa aparecer na tela durante os testes
        self.app.update()
        self.app.ir("produtos")
        self.app.update()
        self.pg = self.app.atual

    def tearDown(self):
        self.app.destroy()
        self.banco.fechar()
        mock.patch.stopall()

    def criar(self, nome="Vela Ficticia", tipo="Produto-base", ind="20", luc="20"):
        self.pg.novo()
        for c, v in zip(("nome", "tipo", "indiretos", "lucro"), (nome, tipo, ind, luc)):
            self.pg.v[c].set(v)
        self.pg.salvar()
        self.app.update()

    def adicionar(self, rotulo, qtd):
        self.pg.v_item.set(rotulo)
        self.pg.v_qtd.set(qtd)
        self.pg._acao_linha()
        self.app.update()

    def test_pagina_abre_vazia_com_orientacao(self):
        from atelie.ui.pagina_produto import PaginaProduto
        self.assertIsInstance(self.pg, PaginaProduto)
        self.assertEqual(len(self.pg.tv.get_children()), 0)
        self.assertIn("Nenhum produto", self.pg.vazio.cget("text"))
        self.assertIn("Salvar", self.pg.guia_textos[1].cget("text"))

    def test_menu_sem_embalagens_e_com_produtos_disponivel(self):
        from atelie.ui import app as modulo
        chaves = [c for _, itens in modulo.NAV for c, _, _ in itens]
        self.assertNotIn("embalagens", chaves)
        self.assertIn("produtos", modulo.DISPONIVEIS)

    def test_criar_produto_monta_receita_e_mostra_o_preco(self):
        self.criar()
        self.assertEqual(len(self.pg.tv.get_children()), 1)
        self.assertIn("pendente", self.pg.valor_preco.cget("text"))
        self.adicionar("Cera Ficticia (kg)", "0,5")
        self.assertEqual(len(self.pg.tv_linhas.get_children()), 1)
        # cera 0,5 kg × 47,90 = 23,95 ; 23,95 / 0,60 = 39,92 -> 40,00
        self.assertEqual(self.pg.valor_preco.cget("text"), "R$ 40,00")
        self.assertEqual(self.pg.celulas["Materiais"].cget("text"), "R$ 23,95")
        self.assertRegex(self.pg.celulas["Margem real"].cget("text"), r"^\d+,\d%$")
        self.assertEqual(self.pg.tv.item(self.pg.det.produto.id, "values")[2], "R$ 40,00")

    def test_embalagem_entra_no_preco_pela_outra_aba(self):
        self.criar()
        self.adicionar("Cera Ficticia (kg)", "0,5")
        antes = self.pg.det.resultado.preco_centavos
        self.pg._trocar_aba("embalagem")
        self.app.update()
        self.assertEqual(len(self.pg.tv_linhas.get_children()), 0)
        self.adicionar("Saquinho Ficticio (un)", "5")
        self.assertEqual(len(self.pg.tv_linhas.get_children()), 1)
        self.assertGreater(self.pg.det.resultado.preco_centavos, antes)
        # 5 × R$ 0,799 = R$ 3,995 exatos: a tela mostra R$ 4,00 (metade para cima), sem perder o valor exato por dentro
        self.assertEqual(self.pg.celulas["Embalagem"].cget("text"), "R$ 4,00")

    def test_observacao_de_embalagem_pode_ser_salva_e_editada(self):
        self.criar()
        self.pg._trocar_aba("embalagem")
        self.app.update()
        self.pg.v_observacao.set("Laço azul")
        self.adicionar("Saquinho Ficticio (un)", "1")
        linha = self.pg.det.embalagem[0]
        self.assertEqual(linha.observacao, "Laço azul")
        self.pg.tv_linhas.selection_set(linha.id)
        self.pg._ao_selecionar_linha()
        self.assertEqual(self.pg.v_observacao.get(), "Laço azul")
        self.pg.v_observacao.set("Laço rosa")
        self.pg._acao_linha()
        self.assertEqual(self.pg.det.embalagem[0].observacao, "Laço rosa")

    def test_erros_aparecem_no_lugar_certo_e_nada_e_salvo(self):
        self.criar("Vela", "Produto-base", "70", "40")
        self.assertIn("100%", self.pg.erros["lucro"].cget("text"))
        self.assertEqual(self.pg.svc.listar(incluir_inativos=True), [])
        self.criar("Vela", "Produto-base", "abc", "20")
        self.assertIn("número válido", self.pg.erros["indiretos"].cget("text"))

    def test_linha_com_quantidade_invalida_ou_sem_item(self):
        self.criar()
        self.pg.v_item.set("")
        self.pg.v_qtd.set("1")
        self.pg._acao_linha()
        self.assertIn("Escolha um item", self.pg.erro_linha.cget("text"))
        self.adicionar("Cera Ficticia (kg)", "0")
        self.assertIn("maior que zero", self.pg.erro_linha.cget("text"))
        self.assertEqual(len(self.pg.tv_linhas.get_children()), 0)

    def test_alterar_e_remover_linha_selecionada(self):
        self.criar()
        self.adicionar("Cera Ficticia (kg)", "1")
        iid = self.pg.tv_linhas.get_children()[0]
        self.pg.tv_linhas.selection_set(iid)
        self.app.update()
        self.assertEqual(self.pg.v_qtd.get(), "1")
        self.pg.v_qtd.set("2")
        self.pg._acao_linha()
        self.assertEqual(self.pg.det.receita[0].qtd_milesimos, 2000)
        self.pg.tv_linhas.selection_set(self.pg.tv_linhas.get_children()[0])
        self.app.update()
        self.pg._remover_linha()
        self.assertEqual(len(self.pg.tv_linhas.get_children()), 0)
        self.assertIn("pendente", self.pg.valor_preco.cget("text"))

    def test_kit_aceita_produto_e_base_nao(self):
        self.criar("Vela Ficticia")
        self.adicionar("Cera Ficticia (kg)", "1")
        base = self.pg.det.produto.id
        self.criar("Kit Ficticio", "Kit")
        self.pg._carregar_opcoes()
        self.assertIn("Produto • Vela Ficticia", self.pg._opcoes)
        self.adicionar("Produto • Vela Ficticia", "3")
        self.assertEqual(self.pg.det.resultado.custo_basico, 3 * self.pg.svc.detalhe(base).resultado.custo_basico)
        self.assertTrue(self.pg.tv_linhas.item(self.pg.tv_linhas.get_children()[0], "values")[0].startswith("Produto • "))
        self.pg.tv.selection_set(base)
        self.app.update()
        self.pg._carregar_opcoes()
        self.assertFalse([r for r in self.pg._opcoes if r.startswith("Produto •")])
        self.assertIn("Kit Ficticio", self.pg.botoes.winfo_children()[-1].cget("text"))  # "Usado em: ..."

    def test_busca_e_filtro_de_tipo(self):
        self.criar("Vela Ficticia")
        self.criar("Kit Ficticio", "Kit")
        self.pg.v_busca.set("kit"); self.app.update()
        self.assertEqual(len(self.pg.tv.get_children()), 1)
        self.pg.v_busca.set(""); self.pg._filtrar_tipo("base"); self.app.update()
        self.assertEqual([self.pg.tv.item(i, "values")[0] for i in self.pg.tv.get_children()], ["Vela Ficticia"])

    def test_inativar_bloqueado_quando_em_uso_e_arredondamento_global(self):
        self.criar("Vela Ficticia")
        self.adicionar("Cera Ficticia (kg)", "1")
        vela = self.pg.det.produto.id
        self.criar("Kit Ficticio", "Kit")
        self.pg._carregar_opcoes()
        self.adicionar("Produto • Vela Ficticia", "1")
        self.pg.tv.selection_set(vela); self.app.update()
        self.pg._inativar()
        self.assertTrue(self.aviso.called)
        self.assertIn("Kit Ficticio", self.aviso.call_args[0][1])
        self.assertTrue(self.pg.svc.detalhe(vela).produto.ativo)
        self.pg.v_passo.set("1,00")
        self.pg._aplicar_passo()
        self.assertEqual(self.pg.svc.arredondamento_centavos(), 100)
        self.pg.v_passo.set("0")
        self.pg._aplicar_passo()
        self.assertEqual(self.pg.svc.arredondamento_centavos(), 100)

    def test_arredondamento_nao_descarta_o_que_esta_sendo_digitado(self):
        self.criar("Vela Ficticia")
        self.adicionar("Cera Ficticia (kg)", "0,5")
        antes = self.pg.valor_preco.cget("text")
        self.pg.v["nome"].set("Vela Ficticia editada")      # alteração ainda não salva
        self.pg.v_passo.set("7,00")
        self.pg._aplicar_passo()
        self.assertEqual(self.pg.v["nome"].get(), "Vela Ficticia editada")
        self.assertEqual(self.pg.svc.arredondamento_centavos(), 700)
        self.assertNotEqual(self.pg.valor_preco.cget("text"), antes)
        self.assertEqual(self.pg.valor_preco.cget("text"), "R$ 42,00")  # 39,92 sobe para o múltiplo de 7,00 (6 × 7)

    # ---- troca de tela rápida: cada widget custa tempo, então as telas são criadas uma vez e reaproveitadas
    @staticmethod
    def _contar(w):
        return 1 + sum(PaginaDeProdutos._contar(c) for c in w.winfo_children())

    def test_voltar_para_tela_ja_visitada_reaproveita_a_tela_e_nao_cria_widgets(self):
        produtos = self.app.atual
        self.app.ir("mp"); self.app.update()
        self.app.ir("produtos"); self.app.update()
        antes = self._contar(self.app)
        for _ in range(3):
            self.app.ir("mp"); self.app.ir("produtos")
        self.app.update()
        self.assertIs(self.app.atual, produtos)
        self.assertEqual(self._contar(self.app), antes)

    def test_voltar_mostra_o_preco_novo_da_materia_prima(self):
        self.criar()
        self.adicionar("Cera Ficticia (kg)", "1")
        antes = self.pg.valor_preco.cget("text")
        self.app.ir("mp"); self.app.update()
        self.mp.atualizar(self.cera.id, self.cera.versao, "Cera Ficticia", "100,00", "1", "kg")
        self.app.ir("produtos"); self.app.update()
        self.assertIs(self.app.atual, self.pg)
        self.assertNotEqual(self.pg.valor_preco.cget("text"), antes)

    def test_menu_marca_a_tela_atual_sem_recriar_o_menu(self):
        from atelie.ui.theme import T
        itens = self.app._itens
        self.assertEqual(itens["produtos"]["partes"][0].cget("bg"), T["nav_active"])
        self.assertNotEqual(itens["mp"]["partes"][0].cget("bg"), T["nav_active"])
        menu = list(self.app.side.winfo_children())
        self.app.ir("mp"); self.app.update()
        self.assertEqual(itens["mp"]["partes"][0].cget("bg"), T["nav_active"])
        self.assertNotEqual(itens["produtos"]["partes"][0].cget("bg"), T["nav_active"])
        self.assertEqual(list(self.app.side.winfo_children()), menu)

    def test_sair_descartando_nao_deixa_rascunho_quando_voltar(self):
        self.criar()
        self.pg.v["nome"].set("Alterado sem salvar")
        self.app.ir("mp"); self.app.update()           # askyesno mockado devolve True: descarta
        self.assertEqual(self.app.pagina, "mp")
        self.app.ir("produtos"); self.app.update()
        self.assertEqual(self.pg.v["nome"].get(), "Vela Ficticia")
        self.assertFalse(self.pg.sujo())

    def test_nao_sai_da_tela_se_o_usuario_nao_quer_descartar(self):
        self.criar()
        self.pg.v["nome"].set("Alterado sem salvar")
        self.msg.return_value = False
        self.app.ir("mp"); self.app.update()
        self.assertEqual(self.app.pagina, "produtos")
        self.assertEqual(self.pg.v["nome"].get(), "Alterado sem salvar")

    def test_aquecer_prepara_as_outras_telas_e_preserva_os_atalhos(self):
        self.assertNotIn("inicio", self.app.paginas)
        self.app._aquecer(); self.app._aquecer()
        self.assertIn("inicio", self.app.paginas)
        self.assertEqual(self.app.pagina, "produtos")
        self.assertEqual(self.app.atalhos["ctrl+n"].__self__, self.pg)    # atalhos continuam os da tela atual
        self.app.ir("inicio"); self.app.update()
        self.assertEqual(self.app.pagina, "inicio")

    def test_inicio_mostra_o_numero_atualizado(self):
        self.app.ir("inicio"); self.app.update()
        inicio = self.app.paginas["inicio"][1]
        self.assertEqual(inicio.numero.cget("text"), "2")
        self.app.ir("mp"); self.mp.criar("Outra Ficticia", "1", "1", "un")
        self.app.ir("inicio"); self.app.update()
        self.assertEqual(inicio.numero.cget("text"), "3")

    def test_produto_novo_mostra_o_guia_no_lugar_do_resumo_zerado(self):
        self.pg.novo(); self.app.update()
        self.assertEqual(self.pg.guia.winfo_manager(), "pack")
        self.assertEqual(self.pg.resumo.winfo_manager(), "")
        self.assertEqual(self.pg.area.winfo_manager(), "")
        self.criar()
        self.assertEqual(self.pg.guia.winfo_manager(), "")
        self.assertEqual(self.pg.resumo.winfo_manager(), "pack")
        self.assertEqual(self.pg.area.winfo_manager(), "pack")
        self.pg.novo(); self.app.update()          # e volta ao guia
        self.assertEqual(self.pg.guia.winfo_manager(), "pack")
        self.assertEqual(self.pg.resumo.winfo_manager(), "")

    def test_marca_do_menu_mostra_o_nome_inteiro_dentro_do_menu(self):
        from atelie.ui.app import LARGURA_MENU
        brand = self.app.side.winfo_children()[0]
        textos = []
        def coletar(w):
            if w.winfo_class() == "Label" and w.cget("text").strip():
                textos.append(w)
            for c in w.winfo_children():
                coletar(c)
        coletar(brand)
        nome = "".join(l.cget("text") for l in textos if l.cget("text").strip() not in ("ateliê",))
        self.assertEqual(nome, "Tem Mimo Aqui")
        largura_nome = sum(l.winfo_reqwidth() for l in textos if l.cget("text").strip() != "ateliê")
        logo = self.app.logo.width() if self.app.logo else 0
        self.assertLessEqual(largura_nome + logo + 10 + 2 * 18, LARGURA_MENU)

    def test_formulario_tem_campos_alinhados_na_mesma_altura(self):
        self.pg.novo(); self.app.update()
        alturas = {c: self.pg.entradas[c].winfo_reqheight() for c in ("nome", "tipo", "indiretos", "lucro")}
        self.assertLessEqual(max(alturas.values()) - min(alturas.values()), 4, alturas)   # combo = campo de texto

    # ---- velocidade: o método de entrada do ibus custava ~200 ms por widget (ver ui/entrada.py)
    def test_app_nao_usa_o_ibus_por_padrao(self):
        import sys
        if not sys.platform.startswith("linux"):
            self.skipTest("só no Linux/X11")
        self.assertEqual(os.environ.get("XMODIFIERS"), "@im=local")

    def test_ajuste_do_metodo_de_entrada_respeita_a_saida_de_emergencia(self):
        import sys
        from atelie.ui import entrada
        if not sys.platform.startswith("linux"):
            self.skipTest("só no Linux/X11")
        with mock.patch.dict(os.environ, {"XMODIFIERS": "@im=ibus", "ATELIE_USAR_IBUS": "1"}):
            entrada.ajustar()
            self.assertEqual(os.environ["XMODIFIERS"], "@im=ibus")      # quem pediu o ibus fica com ele
        with mock.patch.dict(os.environ, {"XMODIFIERS": "@im=ibus"}, clear=False):
            os.environ.pop("ATELIE_USAR_IBUS", None)
            entrada.ajustar()
            self.assertEqual(os.environ["XMODIFIERS"], "@im=local")

    def test_criar_e_mostrar_muitos_widgets_e_rapido(self):
        import time
        import tkinter as tk
        quadro = tk.Frame(self.app.body)
        quadro.place(x=-2000, y=0, width=500, height=400)
        t0 = time.time()
        for _ in range(150):
            tk.Frame(quadro, width=4, height=4).pack()
        self.app.update_idletasks()
        gasto = time.time() - t0
        quadro.destroy()
        # com o ibus eram ~0,2 s por widget (30 s); sem ele, milissegundos. Folga grande para máquinas lentas.
        self.assertLess(gasto, 6.0, f"150 widgets levaram {gasto:.1f}s: o método de entrada voltou a ser lento?")

    def test_tema_alterna_sem_perder_rascunho(self):
        self.pg.novo()
        self.pg.v["nome"].set("Rascunho")
        self.app.alternar_tema(); self.app.update()
        self.assertEqual(self.app.atual.v["nome"].get(), "Rascunho")
        self.app.alternar_tema(); self.app.update()


@unittest.skipUnless(TEM_TELA, "sem tkinter/display")
class PaginaDeMateriaPrima(unittest.TestCase):
    """Layout e comportamento do painel de edição de matéria-prima (janela escondida: rápido)."""

    def setUp(self):
        from atelie.ui.app import App
        from .support import banco_temporario
        self._env = mock.patch.dict(os.environ, {"ATELIE_CONFIG_DIR": tempfile.mkdtemp()})
        self._env.start()
        _, self.banco, self.svc = banco_temporario()
        self.msg = mock.patch("tkinter.messagebox.askyesno", return_value=True).start()
        mock.patch("tkinter.messagebox.showwarning").start()
        self.app = App(self.svc)
        self.app.withdraw()
        self.app.update()
        self.pg = self.app.atual

    def tearDown(self):
        self.app.destroy()
        self.banco.fechar()
        mock.patch.stopall()

    def test_campos_do_formulario_tem_a_mesma_altura(self):
        alturas = {c: self.pg.entradas[c].winfo_reqheight() for c in ("nome", "preco", "quantidade", "unidade", "link")}
        self.assertLessEqual(max(alturas.values()) - min(alturas.values()), 4, alturas)   # combo = campo de texto

    def test_preco_por_unidade_e_um_resultado_em_destaque_e_nao_um_campo(self):
        entradas = [w for w in self._todos(self.app.atual.wrap.master.master) if w.winfo_class() == "Entry"]
        self.assertEqual(len(entradas), 4)        # nome, preço, itens e link no painel; o resultado é um Label
        self.pg.v["preco"].set("36,90"); self.pg.v["quantidade"].set("200"); self.pg.v["unidade"].set("m")
        self.assertEqual(self.pg.v_unitario.get(), "R$ 0,1845 / m")

    @staticmethod
    def _todos(w):
        yield w
        for c in w.winfo_children():
            yield from PaginaDeMateriaPrima._todos(c)

    def test_botao_abrir_so_aparece_com_link_e_o_campo_ocupa_a_linha_quando_nao_tem(self):
        self.assertEqual(self.pg.btn_link.winfo_manager(), "")                       # matéria-prima nova
        self.assertEqual(int(self.pg._cel_link.grid_info()["columnspan"]), 3)
        self.pg.v["nome"].set("Cera"); self.pg.v["preco"].set("10"); self.pg.v["quantidade"].set("1")
        self.pg.v["unidade"].set("kg"); self.pg.v["link"].set("https://loja.exemplo/cera"); self.pg.salvar(); self.app.update()
        self.assertEqual(self.pg.btn_link.winfo_manager(), "pack")                   # editando, com link
        self.assertEqual(int(self.pg._cel_link.grid_info()["columnspan"]), 2)
        self.pg.v["link"].set(""); self.pg.salvar(); self.app.update()
        self.assertEqual(self.pg.btn_link.winfo_manager(), "")                       # link removido
        self.assertEqual(int(self.pg._cel_link.grid_info()["columnspan"]), 3)

    def test_chip_de_situacao_botoes_numa_linha_e_inativa_na_lista(self):
        self.pg.v["nome"].set("Cera"); self.pg.v["preco"].set("10"); self.pg.v["quantidade"].set("1")
        self.pg.v["unidade"].set("kg"); self.pg.salvar(); self.app.update()
        self.assertEqual([c.winfo_class() for c in self.pg.chips_topo.winfo_children()], ["Canvas"])
        self.assertEqual({b.winfo_manager() for b in self.pg.botoes.winfo_children()}, {"pack"})
        self.assertEqual(len(self.pg.botoes.winfo_children()), 3)          # Salvar, Descartar, Inativar: uma linha só
        self.pg._inativar(); self.pg._alternar_inativas(); self.app.update()
        iid = self.pg.tv.get_children()[0]
        self.assertIn("(inativa)", self.pg.tv.item(iid, "values")[0])
        self.assertEqual(len(self.pg.tv["columns"]), 5)                      # sem a coluna "Situação"

    def test_historico_mostra_hora_local_e_so_aparece_para_item_salvo(self):
        import time
        self.assertEqual(self.pg.hist_titulo.winfo_manager(), "")
        antigo = os.environ.get("TZ")
        os.environ["TZ"] = "America/Sao_Paulo"; time.tzset()
        try:
            self.assertEqual(self.pg._data_local("2026-11-30 12:00:00.000"), "30/11/2026 09:00")
        finally:
            if antigo is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = antigo
            time.tzset()
        self.pg.v["nome"].set("Cera"); self.pg.v["preco"].set("10"); self.pg.v["quantidade"].set("1")
        self.pg.v["unidade"].set("kg"); self.pg.salvar(); self.app.update()
        self.assertEqual(self.pg.hist_titulo.winfo_manager(), "pack")
        self.assertIn("R$ 10,00 ÷ 1 kg", self.pg.hist.cget("text"))


if __name__ == "__main__":
    unittest.main()
