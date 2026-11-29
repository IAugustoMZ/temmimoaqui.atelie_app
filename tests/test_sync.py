import io
import tempfile
import unittest
import zipfile
from decimal import Decimal
from pathlib import Path

from atelie.cli import sincronizar as cli
from atelie.domain.errors import ErroDePlanilha
from atelie.sync import ods, sincronizador as sync

from .support import banco_temporario, planilha_ficticia

ITENS = [
    ("Cera de coco", 47.9, 1, "kg", "https://loja.exemplo/cera?a=1&b=2"),
    ("Fita de juta", 33.52, 200, "m", None),
    ("Pote de vidro", 166.38, 50, "un", None),
]


def conteudo(caminho):
    with zipfile.ZipFile(caminho) as z:
        return z.read("content.xml").decode("utf-8")


class LeituraEGravacao(unittest.TestCase):
    def test_le_linhas_e_livres(self):
        p = ods.ler(planilha_ficticia(ITENS, livres=4))
        self.assertEqual([l.nome for l in p.linhas], ["Cera de coco", "Fita de juta", "Pote de vidro"])
        self.assertEqual(p.linhas[0].preco, Decimal("47.9"))
        self.assertEqual(p.linhas[0].link, "https://loja.exemplo/cera?a=1&b=2")
        self.assertIsNone(p.linhas[1].link)
        self.assertEqual(p.livres, (6, 7, 8, 9))

    def test_grava_so_a_aba_e_preserva_formula_e_resto(self):
        arq = planilha_ficticia(ITENS)
        antes = conteudo(arq)
        ods.escrever(arq, {4: ods.Gravacao("Fita de juta natural", 3500, 250500, "m", "https://x.exemplo/?q=1&r=2"),
                           6: ods.Gravacao("Item <novo> & cia", 1999, 3, "un", None)})
        depois = conteudo(arq)
        p = {l.linha: l for l in ods.ler(arq).linhas}
        self.assertEqual((p[4].nome, p[4].preco, p[4].qtd, p[4].link),
                         ("Fita de juta natural", Decimal("35"), Decimal("250.5"), "https://x.exemplo/?q=1&r=2"))
        self.assertEqual((p[6].nome, p[6].qtd, p[6].link), ("Item <novo> & cia", Decimal("0.003"), None))
        self.assertIn("&lt;novo&gt; &amp; cia", depois)
        self.assertIn('table:formula="of:=IF(OR([.A6]', depois)  # fórmula da coluna E mantida
        aba = lambda x: x[x.index("</table:table>"):]  # a aba "Composições" vem depois
        self.assertEqual(aba(antes), aba(depois))
        with zipfile.ZipFile(arq) as z:  # mimetype primeiro e sem compressão (exigência do formato)
            self.assertEqual(z.infolist()[0].filename, "mimetype")
            self.assertEqual(z.infolist()[0].compress_type, zipfile.ZIP_STORED)

    def test_remover_link_limpa_a_celula(self):
        arq = planilha_ficticia(ITENS)
        ods.escrever(arq, {3: ods.Gravacao("Cera de coco", 4790, 1000, "kg", None)})
        self.assertIsNone(ods.ler(arq).linhas[0].link)

    def test_linha_dentro_de_bloco_repetido_divide_o_bloco(self):
        arq = planilha_ficticia(ITENS, livres=0, repetidas=5)  # linhas 6..10 comprimidas
        ods.escrever(arq, {8: ods.Gravacao("No meio", 100, 1000, "un", None)})
        self.assertEqual([(l.linha, l.nome) for l in ods.ler(arq).linhas][-1], (8, "No meio"))
        x = conteudo(arq)
        self.assertIn('table:number-rows-repeated="2"', x)  # 6-7 antes e 9-10 depois

    def test_erro_nao_toca_no_arquivo(self):
        arq = planilha_ficticia(ITENS)
        original = arq.read_bytes()
        with self.assertRaises(ErroDePlanilha):
            ods.escrever(arq, {3: ods.Gravacao("Ok", 100, 1000, "un", None),
                               99999: ods.Gravacao("Fora da área", 100, 1000, "un", None)})
        self.assertEqual(arq.read_bytes(), original)
        self.assertEqual([f.name for f in arq.parent.iterdir()], [arq.name])  # sem sobras temporárias

    def test_arquivo_invalido(self):
        ruim = Path(tempfile.mkdtemp()) / "x.ods"
        ruim.write_text("não sou um zip")
        with self.assertRaises(ErroDePlanilha):
            ods.ler(ruim)


class Plano(unittest.TestCase):
    def setUp(self):
        self.caminho, self.banco, self.svc = banco_temporario()
        self.addCleanup(self.banco.fechar)

    def plano(self, itens, **kw):
        return sync.conferir(planilha_ficticia(itens, **kw), self.svc)

    def test_so_planilha_so_banco_e_iguais(self):
        self.svc.criar("Cera de coco", "47,90", "1", "kg", "https://loja.exemplo/cera?a=1&b=2")
        self.svc.criar("Só no banco", "10", "1", "un")
        pl = self.plano(ITENS)
        self.assertEqual(pl.iguais, 1)
        self.assertEqual({d.nome for _, d in pl.criar_no_banco}, {"Fita de juta", "Pote de vidro"})
        self.assertEqual([m.nome for m in pl.adicionar_na_planilha], ["Só no banco"])

    def test_conflito_lista_campos_que_diferem(self):
        self.svc.criar("Cera de coco", "50", "1", "kg", "https://loja.exemplo/cera?a=1&b=2")
        pl = self.plano(ITENS)
        self.assertEqual(len(pl.conflitos), 1)
        self.assertEqual(pl.conflitos[0].campos, ("preco_pacote_centavos",))

    def test_diferenca_so_de_caixa_no_nome_e_conflito_de_nome(self):
        self.svc.criar("cera de coco", "47,90", "1", "kg", "https://loja.exemplo/cera?a=1&b=2")
        pl = self.plano(ITENS[:1])
        self.assertEqual(pl.conflitos[0].campos, ("nome",))

    def test_inativa_no_banco_pede_decisao(self):
        m = self.svc.criar("Cera de coco", "47,90", "1", "kg", "https://loja.exemplo/cera?a=1&b=2")
        self.svc.inativar(m.id, m.versao)
        pl = self.plano(ITENS[:1])
        self.assertEqual((len(pl.reativacoes), len(pl.conflitos), len(pl.criar_no_banco)), (1, 0, 0))

    def test_inativa_fora_da_planilha_nao_vai_para_ela(self):
        m = self.svc.criar("Velha", "1", "1", "un")
        self.svc.inativar(m.id, m.versao)
        pl = self.plano(ITENS[:1])
        self.assertEqual(pl.adicionar_na_planilha, [])
        self.assertEqual([x.nome for x in pl.inativas_fora_da_planilha], ["Velha"])

    def test_linhas_com_problema_sao_reportadas_e_nao_duplicadas(self):
        self.svc.criar("Preço estranho", "10", "1", "un")
        pl = self.plano([("Preço estranho", 33.333, 1, "un", None), ("Unidade ruim", 5, 1, "xx", None),
                         ("Cera de coco", 47.9, 1, "kg", None), ("CERA DE COCO", 1, 1, "kg", None),
                         (None, 5, 1, "un", None)])
        motivos = {p.linha: p.nome for p in pl.problemas}
        self.assertEqual(set(motivos), {3, 4, 6, 7})
        self.assertEqual(pl.adicionar_na_planilha, [])  # "Preço estranho" já tem linha: não duplica
        self.assertEqual([d.nome for _, d in pl.criar_no_banco], ["Cera de coco"])

    def test_aceita_unidade_em_outra_caixa_e_texto_em_reais(self):
        pl = self.plano([("Item", "R$ 1.234,56", "1,5", "ML", None)])
        d = pl.criar_no_banco[0][1]
        self.assertEqual((d.preco_pacote_centavos, d.qtd_pacote_milesimos, d.unidade), (123456, 1500, "mL"))

    def test_sem_linhas_livres_vira_problema(self):
        for i in range(3):
            self.svc.criar(f"Banco {i}", "1", "1", "un")
        pl = self.plano([], livres=2)
        self.assertEqual(len(pl.adicionar_na_planilha), 2)
        self.assertEqual(len(pl.problemas), 1)


class AplicarDeVerdade(unittest.TestCase):
    def setUp(self):
        self.caminho, self.banco, self.svc = banco_temporario()
        self.addCleanup(self.banco.fechar)
        self.arq = planilha_ficticia(ITENS)
        self.svc.criar("Cera de coco", "50", "1", "kg", "https://loja.exemplo/cera?a=1&b=2")  # conflito de preço
        self.svc.criar("Pote de vidro", "166,38", "50", "un")                                  # igual
        self.svc.criar("Só no banco", "7,5", "2", "m", "https://banco.exemplo/")               # só no banco
        # "Fita de juta" só na planilha

    def rodar(self, escolha):
        pl = sync.conferir(self.arq, self.svc)
        dec = {c.linha: escolha for c in pl.decisoes_pendentes}
        return pl, sync.aplicar(pl, dec, self.svc, self.arq)

    def estado(self):
        return sorted((m.nome, m.preco_pacote_centavos, m.qtd_pacote_milesimos, m.unidade, m.link_compra)
                      for m in self.svc.listar(incluir_inativos=True))

    def test_planilha_vence_e_ao_final_sao_iguais(self):
        _, res = self.rodar("planilha")
        self.assertEqual((res.criadas_no_banco, res.atualizadas_no_banco, res.acrescentadas_na_planilha), (1, 1, 1))
        self.assertEqual(res.falhas, [])
        final = sync.conferir(self.arq, self.svc)
        self.assertTrue(final.sem_mudancas and not final.problemas)
        self.assertEqual(len(ods.ler(self.arq).linhas), 4)
        cera = self.svc.repo.obter_por_chave("cera de coco")
        self.assertEqual(cera.preco_pacote_centavos, 4790)
        self.assertEqual(len(self.svc.historico(cera.id)), 2)  # mudança de preço entrou no histórico

    def test_banco_vence_e_ao_final_sao_iguais(self):
        _, res = self.rodar("banco")
        self.assertEqual(res.atualizadas_na_planilha, 1)
        final = sync.conferir(self.arq, self.svc)
        self.assertTrue(final.sem_mudancas and not final.problemas)
        cera = [l for l in ods.ler(self.arq).linhas if l.nome == "Cera de coco"][0]
        self.assertEqual(cera.preco, Decimal("50"))

    def test_segunda_rodada_nao_muda_nada(self):
        self.rodar("planilha")
        antes, estado = self.arq.read_bytes(), self.estado()
        pl = sync.conferir(self.arq, self.svc)
        self.assertTrue(pl.sem_mudancas)
        sync.aplicar(pl, {}, self.svc, self.arq)
        self.assertEqual(self.arq.read_bytes(), antes)
        self.assertEqual(self.estado(), estado)

    def test_reativar_pela_planilha(self):
        m = self.svc.repo.obter_por_chave("pote de vidro")
        self.svc.inativar(m.id, m.versao)
        pl = sync.conferir(self.arq, self.svc)
        res = sync.aplicar(pl, {c.linha: "planilha" for c in pl.decisoes_pendentes}, self.svc, self.arq)
        self.assertEqual(res.reativadas_no_banco, 1)
        self.assertTrue(self.svc.repo.obter_por_chave("pote de vidro").ativo)

    def test_ignorar_reativacao_deixa_pendencia_visivel(self):
        m = self.svc.repo.obter_por_chave("pote de vidro")
        self.svc.inativar(m.id, m.versao)
        pl = sync.conferir(self.arq, self.svc)
        sync.aplicar(pl, {c.linha: "ignorar" if c.inativa else "planilha" for c in pl.decisoes_pendentes},
                     self.svc, self.arq)
        self.assertEqual(len(sync.conferir(self.arq, self.svc).reativacoes), 1)

    def test_falha_no_banco_e_reportada_sem_derrubar_o_resto(self):
        arq = planilha_ficticia([("Item A", 1, 1, "un", None), ("item  a", 2, 1, "un", None)])
        pl = sync.conferir(arq, self.svc)
        self.assertEqual(len(pl.problemas), 1)  # duplicata na própria planilha
        res = sync.aplicar(pl, {}, self.svc, arq)
        self.assertEqual(res.criadas_no_banco, 1)


class Terminal(unittest.TestCase):
    def setUp(self):
        self.caminho, self.banco, self.svc = banco_temporario()
        self.addCleanup(self.banco.fechar)
        self.arq = planilha_ficticia(ITENS)
        self.svc.criar("Cera de coco", "50", "1", "kg", "https://loja.exemplo/cera?a=1&b=2")  # conflito de preço
        self.svc.criar("Só no banco", "7,5", "2", "m")
        self.banco.fechar()

    def rodar(self, respostas=(), extra=()):
        respostas, saida = iter(respostas), io.StringIO()

        def entrada(pergunta):
            saida.write(pergunta)
            return next(respostas)
        codigo = cli.main(["--db", str(self.caminho), *extra], entrada=entrada, saida=lambda t="": saida.write(t + "\n"))
        return codigo, saida.getvalue()

    def abrir(self):
        from atelie.data.database import Banco
        from atelie.data.materia_prima_repo import MateriaPrimaRepo
        from atelie.services.materia_prima_service import MateriaPrimaService
        b = Banco(self.caminho)
        self.addCleanup(b.fechar)
        return MateriaPrimaService(MateriaPrimaRepo(b))

    def test_pergunta_so_o_caminho_e_sincroniza_sem_confirmar(self):
        codigo, txt = self.rodar([f"'{self.arq}'"])  # nenhuma outra pergunta: faltaria resposta e daria StopIteration
        self.assertEqual(codigo, 0, txt)
        self.assertIn("estão IGUAIS", txt)
        for pasta in (self.arq.parent, self.caminho.parent):  # cópia de segurança da planilha e do banco
            self.assertEqual(len([f for f in pasta.iterdir() if ".backup-" in f.name]), 1, pasta)

    def test_padrao_banco_vence_no_conflito(self):
        self.rodar(extra=[str(self.arq)])
        cera = [l for l in ods.ler(self.arq).linhas if l.nome == "Cera de coco"][0]
        self.assertEqual(cera.preco, Decimal("50"))
        self.assertEqual(self.abrir().repo.obter_por_chave("cera de coco").preco_pacote_centavos, 5000)

    def test_prefere_planilha(self):
        codigo, _ = self.rodar(extra=[str(self.arq), "--prefere", "planilha"])
        self.assertEqual(codigo, 0)
        self.assertEqual(self.abrir().repo.obter_por_chave("cera de coco").preco_pacote_centavos, 4790)

    def test_inativo_continua_inativo_e_nao_conta_como_diferenca(self):
        svc = self.abrir()
        m = svc.repo.obter_por_chave("cera de coco")
        svc.inativar(m.id, m.versao)
        codigo, txt = self.rodar(extra=[str(self.arq)])
        self.assertEqual(codigo, 0, txt)
        self.assertFalse(svc.repo.obter_por_chave("cera de coco").ativo)
        codigo, txt = self.rodar(extra=[str(self.arq), "--prefere", "planilha"])
        self.assertTrue(self.abrir().repo.obter_por_chave("cera de coco").ativo)

    def test_caminho_errado_pergunta_de_novo(self):
        codigo, txt = self.rodar(["/nao/existe.ods", f"{self.arq}"])
        self.assertEqual(codigo, 0, txt)
        self.assertIn("Não encontrei", txt)

    def test_aceita_a_pasta_e_acha_o_arquivo_pelo_nome(self):
        pasta = Path(tempfile.mkdtemp())
        (pasta / "outra coisa.ods").write_bytes(b"x")
        (pasta / "Tem Mimo Aqui · Custos (Google Sheets).backup-20260101-000000.ods").write_bytes(b"x")
        alvo = pasta / "Tem Mimo Aqui · Custos (Google Sheets).ods"
        alvo.write_bytes(self.arq.read_bytes())
        codigo, txt = self.rodar([f"{pasta}"])
        self.assertEqual(codigo, 0, txt)
        self.assertIn(f"Planilha: {alvo}", txt)
        self.assertIn("estão IGUAIS", txt)

    def test_pasta_como_argumento(self):
        pasta = self.arq.parent
        (pasta / "Tem Mimo Aqui · Custos (Google Sheets).ods").write_bytes(self.arq.read_bytes())
        self.arq.unlink()
        codigo, txt = self.rodar(extra=[str(pasta), "--simular"])
        self.assertEqual(codigo, 0, txt)
        self.assertIn("Custos (Google Sheets).ods", txt)

    def test_enter_usa_a_pasta_downloads(self):
        casa = Path(tempfile.mkdtemp())
        (casa / "Downloads").mkdir()
        (casa / "Downloads" / "Tem Mimo Aqui · Custos (Google Sheets).ods").write_bytes(self.arq.read_bytes())
        from unittest import mock
        with mock.patch.object(Path, "home", return_value=casa):
            codigo, txt = self.rodar([""])
        self.assertEqual(codigo, 0, txt)
        self.assertIn("estão IGUAIS", txt)

    def test_pasta_sem_planilha_explica_o_que_achou(self):
        pasta = Path(tempfile.mkdtemp())
        (pasta / "receitas.ods").write_bytes(b"x")
        codigo, txt = self.rodar(extra=[str(pasta)])
        self.assertEqual(codigo, 1)
        self.assertIn("receitas.ods", txt)

    def test_varios_candidatos_vale_o_mais_recente(self):
        import os
        pasta = Path(tempfile.mkdtemp())
        velho = pasta / "Tem Mimo Aqui · Custos (Google Sheets).ods"
        novo = pasta / "Tem Mimo Aqui · Custos (Google Sheets) (1).ods"
        velho.write_bytes(b"x"); novo.write_bytes(b"x")
        os.utime(velho, (1, 1))
        arq, msg = cli.localizar_planilha(pasta)
        self.assertEqual(arq, novo)
        self.assertIn("mais recente", msg)

    def test_simular_nao_altera_nada(self):
        antes = self.arq.read_bytes()
        codigo, txt = self.rodar(extra=[str(self.arq), "--simular"])
        self.assertEqual(codigo, 0)
        self.assertIn("(--simular)", txt)
        self.assertEqual(self.arq.read_bytes(), antes)
        self.assertEqual(len(self.abrir().listar()), 2)

    def test_planilha_aberta_no_libreoffice_e_recusada(self):
        (self.arq.parent / f".~lock.{self.arq.name}#").write_text("x")
        codigo, txt = self.rodar(extra=[str(self.arq)])
        self.assertEqual(codigo, 1)
        self.assertIn("aberta", txt)

    def test_rejeita_arquivo_que_nao_e_ods(self):
        xlsx = self.arq.with_suffix(".xlsx")
        xlsx.write_bytes(b"x")
        codigo, txt = self.rodar(extra=[str(xlsx)])
        self.assertEqual(codigo, 1)
        self.assertIn(".ods", txt)


if __name__ == "__main__":
    unittest.main()
