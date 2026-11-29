"""Fumaça da interface: abre a janela de verdade e percorre os fluxos. Pula sem display/tkinter."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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


if __name__ == "__main__":
    unittest.main()
