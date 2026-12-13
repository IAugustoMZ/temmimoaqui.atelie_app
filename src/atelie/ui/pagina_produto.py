"""Tela "Produtos e receitas": lista à esquerda; à direita o produto, a receita, a embalagem e o preço sugerido."""
import tkinter as tk
from tkinter import messagebox, ttk

from ..domain.custos import arredondar_centavos, reais
from ..domain.errors import ErroDeNegocio
from ..domain.materia_prima import chave_nome
from ..domain.money import centavos_para_campo, fmt_brl, fmt_percentual, fmt_qtd
from ..domain.produto import APRESENTACOES, ROTULO_APRESENTACAO, ROTULO_TIPO, TIPOS
from .theme import T

CAMPOS = ("nome", "tipo", "indiretos", "lucro")
COD_TIPO = {v: k for k, v in ROTULO_TIPO.items()}
TIPO_CURTO = {"base": "Base", "kit": "Kit"}    # na lista cabe só o curto; o detalhe mostra "Produto-base"
COD_APRES = {v: k for k, v in ROTULO_APRESENTACAO.items()}


def _brl(valor) -> str:
    return fmt_brl(arredondar_centavos(valor))


def _brl4(valor) -> str:
    return "R$ " + f"{reais(valor, 4):,.4f}".replace(",", "X").replace(".", ",").replace("X", ".")


class PaginaProduto:
    def __init__(self, app, parent):
        self.app, self.kit, self.svc = app, app.kit, app.produtos
        self.est = app.estado.setdefault("produtos", dict(busca="", tipo=None, inativos=False, sel=None,
                                                          aba="receita", rascunho=None))
        self.det = None            # detalhe do produto aberto (None = produto novo)
        self.base = None           # valores do formulário ao abrir
        self._silencio = False
        self._opcoes: dict[str, object] = {}
        self._linha_sel = None     # linha de receita/embalagem selecionada
        self.v = {c: tk.StringVar() for c in CAMPOS}
        self.v_busca = tk.StringVar(value=self.est["busca"])
        self.v_item, self.v_qtd = tk.StringVar(), tk.StringVar()
        self.v_apres = tk.StringVar(value=ROTULO_APRESENTACAO["individual"])
        self.v_passo = tk.StringVar(value=centavos_para_campo(self.svc.arredondamento_centavos()))
        self.erros, self.entradas = {}, {}
        # o que cada grupo de widgets mostra agora: só recriamos quando muda (cada widget custa tempo de tela)
        self._chaves = {"botoes": None, "chips": None, "abas": None, "acoes": None}
        self._montar(parent)
        self.registrar_atalhos()
        self.recarregar(selecionar=self.est["sel"])
        if self.est["rascunho"]:
            for c, val in self.est["rascunho"].items():
                self.v[c].set(val)
        self.est["rascunho"] = None

    def registrar_atalhos(self):
        self.app.atalhos.update({"ctrl+n": self.novo, "ctrl+s": self.salvar, "ctrl+f": self._focar_busca})

    def ativar(self):
        """Volta a esta tela (já criada): reaplica atalhos e relê o banco (preços podem ter mudado)."""
        self.registrar_atalhos()
        self.v_passo.set(centavos_para_campo(self.svc.arredondamento_centavos()))
        self.recarregar(selecionar=self.est["sel"])

    # ------------------------------------------------------------------ montagem
    def _montar(self, p):
        k = self.kit
        k.header(p, "Custos", "Produtos e receitas", "Escolha um produto para ver a receita, a embalagem e o preço sugerido.",
                 action="✚  Novo produto", on_action=self.novo)
        tools = tk.Frame(p, bg=T["bg"])
        tools.pack(fill="x", pady=(0, 10))
        tk.Label(tools, text="Buscar:", bg=T["bg"], fg=T["muted"], font=k.sans(9, "bold")).pack(side="left", padx=(0, 6))
        self.busca = k.entry(tools, self.v_busca, width=24)
        self.busca.pack(side="left", ipady=4, padx=(0, 12))
        self.chips = tk.Frame(tools, bg=T["bg"])
        self.chips.pack(side="left")
        self.contagem = tk.Label(tools, text="", bg=T["bg"], fg=T["muted"], font=k.sans(9))
        self.contagem.pack(side="right")
        self._chips()
        self.v_busca.trace_add("write", lambda *_: self._ao_buscar())

        split = tk.Frame(p, bg=T["bg"])
        split.pack(fill="both", expand=True)
        esq = tk.Frame(split, bg=T["bg"], width=400)
        esq.pack(side="left", fill="y")
        esq.pack_propagate(False)

        def ajustar_lista(e):   # a lista ocupa ~40% da largura (entre 340 e 460 px); o resto é do detalhe
            alvo = max(340, min(460, int(e.width * 0.40)))
            if abs(alvo - int(esq.cget("width"))) > 3:
                esq.configure(width=alvo)
        split.bind("<Configure>", ajustar_lista)
        self.wrap, self.tv = k.table(esq, ["Produto", "Tipo", "Preço"], [120, 54, 100], anchors={2: "e"})
        self.tv.column("c0", minwidth=100)
        self.wrap.pack(fill="both", expand=True)
        self.vazio = tk.Label(self.wrap, text="", bg=T["surface"], fg=T["muted"], font=k.sans(11), justify="center")
        self.tv.bind("<<TreeviewSelect>>", self._ao_selecionar)
        rodape = tk.Frame(esq, bg=T["bg"])
        rodape.pack(fill="x", pady=(8, 0))
        tk.Label(rodape, text="Arredondamento do preço (R$):", bg=T["bg"], fg=T["muted"],
                 font=k.sans(9)).pack(side="left")
        self.entrada_passo = k.entry(rodape, self.v_passo, width=6)
        self.entrada_passo.pack(side="left", padx=6, ipady=2)
        self.entrada_passo.bind("<Return>", lambda e: self._aplicar_passo())
        k.button(rodape, "Aplicar", self._aplicar_passo, "secondary").pack(side="left")
        self.det_card = k.card(split)
        self.det_card.pack(side="left", fill="both", expand=True, padx=(16, 0))
        self._montar_detalhe(self.det_card)

    def _montar_detalhe(self, card):
        k = self.kit
        topo = tk.Frame(card, bg=T["surface"])
        topo.pack(fill="x", padx=18, pady=(8, 0))
        self.titulo = tk.Label(topo, text="", bg=T["surface"], fg=T["primary"], font=k.serif(16, "bold"))
        self.titulo.pack(side="left")
        self.chips_topo = tk.Frame(topo, bg=T["surface"])
        self.chips_topo.pack(side="left", padx=10)

        # o resumo é empacotado ANTES das áreas que crescem: o preço sugerido nunca sai da janela
        self.resumo = tk.Frame(card, bg=T["cream"])
        self.resumo.pack(side="bottom", fill="x", padx=18, pady=(4, 10))

        form = tk.Frame(card, bg=T["surface"])
        form.pack(fill="x", padx=18, pady=(2, 0))
        self._form = form
        for col in range(3):
            form.columnconfigure(col, weight=1, uniform="campos")

        def celula(linha, col, largura=1):
            f = tk.Frame(form, bg=T["surface"])
            f.grid(row=linha, column=col, columnspan=largura, sticky="ew", padx=(0, 0 if col + largura == 3 else 10))
            return f
        w, e = k.field(celula(0, 0, 3), "Produto", lambda b: k.entry(b, self.v["nome"], width=20))
        w.bind("<Return>", lambda ev: self.salvar())
        self.entradas["nome"], self.erros["nome"] = w, e
        w, e = k.field(celula(1, 0), "Tipo", lambda b: ttk.Combobox(b, textvariable=self.v["tipo"], state="readonly",
                                                                    style="Campo.TCombobox", width=10,
                                                                    values=[ROTULO_TIPO[t] for t in TIPOS]))
        self.entradas["tipo"], self.erros["tipo"] = w, e
        for col, (chave, rotulo) in enumerate((("indiretos", "Indiretos (%)"), ("lucro", "Lucro (%)")), 1):
            w, e = k.field(celula(1, col), rotulo, lambda b, c=chave: k.entry(b, self.v[c], width=8))
            w.bind("<Return>", lambda ev: self.salvar())
            self.entradas[chave], self.erros[chave] = w, e
        for e in self.erros.values():
            e.configure(wraplength=200)
        self.erros["nome"].configure(wraplength=420)
        self.botoes = tk.Frame(card, bg=T["surface"])
        self.botoes.pack(fill="x", padx=18, pady=(2, 0))

        # guia mostrado só em produto novo: explica o fluxo e os percentuais em vez de deixar o espaço vazio
        self.guia = tk.Frame(card, bg=T["cream"])
        self.guia_textos = []
        for texto, fonte, cor, antes in (
                ("Como montar um produto", k.serif(14, "bold"), T["primary"], (10, 4)),
                ("1   Preencha os dados acima e clique em Salvar.\n"
                 "2   Receita: matérias-primas e, no Kit, produtos.\n"
                 "3   Embalagem: sacolas, caixas e adesivos.\n"
                 "4   O preço sugerido aparece sozinho.",
                 k.sans(10), T["ink"], (0, 8)),
                ("Indiretos (%): energia, taxas e mão de obra. Lucro (%): o que você quer ganhar.\n"
                 "Preço = materiais ÷ (1 − indiretos − lucro), arredondado para cima.",
                 k.sans(10), T["muted"], (0, 12))):
            lb = tk.Label(self.guia, text=texto, bg=T["cream"], fg=cor, font=fonte, justify="left", anchor="w")
            lb.pack(fill="x", padx=16, pady=antes)
            self.guia_textos.append(lb)
        self.guia.bind("<Configure>", lambda e: [t.configure(wraplength=max(200, e.width - 36)) for t in self.guia_textos])

        self.area = tk.Frame(card, bg=T["surface"])      # receita / embalagem (some em produto novo)
        self.abas = tk.Frame(self.area, bg=T["surface"])
        self.abas.pack(side="top", fill="x", pady=(0, 4))
        # a barra de adicionar vem antes da tabela na ordem de empacotamento (side=bottom): nunca é espremida
        self.erro_linha = tk.Label(self.area, text="", bg=T["surface"], fg=T["chip_hot"][1], font=k.sans(9),
                                   anchor="w", justify="left", wraplength=340)
        self.linha_add = tk.Frame(self.area, bg=T["surface"])
        self.linha_add.pack(side="bottom", fill="x", pady=(6, 0))
        self.v_observacao = tk.StringVar()
        self.linha_observacao = tk.Frame(self.area, bg=T["surface"])
        tk.Label(self.linha_observacao, text="Observação", bg=T["surface"], fg=T["muted"], font=k.sans(9)).pack(side="left")
        k.entry(self.linha_observacao, self.v_observacao).pack(side="left", fill="x", expand=True, padx=6)
        self.wrap_linhas, self.tv_linhas = k.table(self.area, ["Componente", "Qtd.", "Un.", "Custo un.", "Custo"],
                                                   [100, 46, 34, 72, 62], anchors={1: "e", 2: "center", 3: "e", 4: "e"})
        self.tv_linhas.column("c0", minwidth=80)
        self.tv_linhas.configure(height=4)
        self.wrap_linhas.pack(side="top", fill="both", expand=True)
        self.tv_linhas.bind("<<TreeviewSelect>>", self._ao_selecionar_linha)
        # barra de adicionar: numa linha só quando há largura; senão o item em cima e quantidade/botões embaixo
        self.linha_add.columnconfigure(0, weight=1)
        self.combo = ttk.Combobox(self.linha_add, textvariable=self.v_item, style="Campo.TCombobox")
        self.combo.bind("<KeyRelease>", self._filtrar_opcoes)
        resto = tk.Frame(self.linha_add, bg=T["surface"])
        self._resto_add = resto
        tk.Label(resto, text="Qtd.", bg=T["surface"], fg=T["muted"], font=k.sans(9, "bold")).pack(side="left")
        self.entrada_qtd = k.entry(resto, self.v_qtd, width=6)
        self.entrada_qtd.pack(side="left", padx=6, ipady=3)
        self.entrada_qtd.bind("<Return>", lambda e: self._acao_linha())
        self.combo_apres = ttk.Combobox(resto, textvariable=self.v_apres, width=9, state="readonly",
                                        style="Campo.TCombobox", values=[ROTULO_APRESENTACAO[a] for a in APRESENTACOES])
        self.botoes_linha = tk.Frame(resto, bg=T["surface"])
        self.botoes_linha.pack(side="left", padx=(4, 0))
        self._layout_add = None
        self.linha_add.bind("<Configure>", self._organizar_add)
        self._organizar_add()

        self.celulas = {}
        linha1 = tk.Frame(self.resumo, bg=T["cream"])
        linha1.pack(fill="x")
        for i, nome in enumerate(("Materiais", "Embalagem", "Lucro líquido", "Margem real")):
            linha1.columnconfigure(i, weight=1, uniform="r")
            b = tk.Frame(linha1, bg=T["cream"])
            b.grid(row=0, column=i, sticky="w", padx=10, pady=(6, 0))
            tk.Label(b, text=nome, bg=T["cream"], fg=T["muted"], font=k.sans(8, "bold")).pack(anchor="w")
            lb = tk.Label(b, text="—", bg=T["cream"], fg=T["ink"], font=k.sans(10, "bold"))
            lb.pack(anchor="w")
            self.celulas[nome] = lb
        barra = tk.Frame(self.resumo, bg=T["primary"])
        barra.pack(fill="x", padx=8, pady=(6, 8))
        self.rotulo_preco = tk.Label(barra, text="PREÇO SUGERIDO", bg=T["primary"], fg=T["on_primary"], font=k.sans(9, "bold"))
        self.rotulo_preco.pack(side="left", padx=12, pady=6)
        self.valor_preco = tk.Label(barra, text="—", bg=T["primary"], fg=T["on_primary"], font=k.serif(22, "bold"))
        self.valor_preco.pack(side="right", padx=12)

    def _organizar_add(self, e=None):
        largura = e.width if e is not None else self.linha_add.winfo_width()
        larga = largura >= (520 if self.est["aba"] == "embalagem" else 320)
        if larga == self._layout_add:
            return
        self._layout_add = larga
        if larga:
            self.combo.grid(row=0, column=0, columnspan=1, sticky="ew", ipady=2)
            self._resto_add.grid(row=0, column=1, columnspan=1, sticky="", padx=(10, 0), pady=0)
        else:
            self.combo.grid(row=0, column=0, columnspan=2, sticky="ew", ipady=2)
            self._resto_add.grid(row=1, column=0, columnspan=2, sticky="w", padx=0, pady=(6, 0))

    def _chips(self):
        for w in self.chips.winfo_children():
            w.destroy()
        k = self.kit
        for t, rot in ((None, "Todos"), ("base", "Produto-base"), ("kit", "Kit")):
            k.filter_chip(self.chips, rot, self.est["tipo"] == t, lambda t=t: self._filtrar_tipo(t)).pack(side="left", padx=2)
        tk.Frame(self.chips, bg=T["line"], width=1, height=22).pack(side="left", padx=8)
        k.filter_chip(self.chips, "Mostrar inativos", self.est["inativos"], self._alternar_inativos).pack(side="left")

    # ------------------------------------------------------------------ lista
    def recarregar(self, selecionar=None):
        itens = self.svc.listar(self.est["busca"], self.est["tipo"], self.est["inativos"])
        self._silencio = True
        self.tv.delete(*self.tv.get_children())
        for i, it in enumerate(itens):
            p, r = it.produto, it.resultado
            tags = ["odd" if i % 2 else "even"] + ([] if p.ativo else ["inativa"])
            self.tv.insert("", "end", iid=p.id, tags=tags, values=(p.nome, TIPO_CURTO[p.tipo], self._texto_preco(p, r)))
        self._silencio = False
        n = len(itens)
        self.contagem.configure(text=f"{n} produto{'s' if n != 1 else ''}")
        filtrando = bool(self.est["busca"] or self.est["tipo"])
        if n == 0:
            self.vazio.configure(text=("Nenhum resultado para este filtro." if filtrando else
                                       "Nenhum produto cadastrado ainda.\n\nPreencha o formulário ao lado\n"
                                       "e clique em Salvar para criar o primeiro."))
            self.vazio.place(relx=0.5, rely=0.4, anchor="center")
        else:
            self.vazio.place_forget()
        if selecionar and self.tv.exists(selecionar):
            self._silencio = True
            self.tv.selection_set(selecionar)
            self.tv.see(selecionar)
            self._silencio = False
            self._abrir(self.svc.detalhe(selecionar))
        else:
            self._abrir(None)

    def _ao_buscar(self):
        self.est["busca"] = self.v_busca.get()
        self._com_guarda(lambda: self.recarregar())

    def _filtrar_tipo(self, t):
        def go():
            self.est["tipo"] = t
            self._chips()
            self.recarregar()
        self._com_guarda(go)

    def _alternar_inativos(self):
        def go():
            self.est["inativos"] = not self.est["inativos"]
            self._chips()
            self.recarregar()
        self._com_guarda(go)

    def _ao_selecionar(self, _e=None):
        if self._silencio:
            return
        sel = self.tv.selection()
        if not sel:
            return
        alvo = sel[0]
        if self.det is not None and alvo == self.det.produto.id:
            return
        if self.sujo() and not self._confirmar_descarte():
            self._silencio = True
            self.tv.selection_set(self.det.produto.id) if self.det else self.tv.selection_remove(alvo)
            self._silencio = False
            return
        self._abrir(self.svc.detalhe(alvo))

    # ------------------------------------------------------------------ detalhe
    def _abrir(self, det):
        """Carrega um produto (ou formulário vazio) e redefine o estado 'limpo'."""
        self.det = det
        self.est["sel"] = det.produto.id if det else None
        self._limpar_erros()
        self._linha_sel = None
        if det:
            p = det.produto
            vals = dict(nome=p.nome, tipo=ROTULO_TIPO[p.tipo], indiretos=fmt_percentual(p.indiretos_bp),
                        lucro=fmt_percentual(p.lucro_bp))
            self.titulo.configure(text="Editar produto")
        else:
            vals = dict(nome="", tipo=ROTULO_TIPO["base"], indiretos="20", lucro="20")
            self.titulo.configure(text="Novo produto")
        for c, val in vals.items():
            self.v[c].set(val)
        self.base = self._valores()
        ativo = det is None or det.produto.ativo
        for c in ("nome", "indiretos", "lucro"):
            self.entradas[c].configure(state="normal" if ativo else "disabled")
        self.entradas["tipo"].configure(state="readonly" if ativo else "disabled")
        self._botoes()
        self._chips_topo()
        self._atualizar_area()
        self._resumo()

    def _atualizar_detalhe(self, det):
        """Depois de editar a receita/embalagem: troca o detalhe sem mexer no formulário do produto."""
        self.det = det
        self._linha_sel = None
        self._chips_topo()
        self._atualizar_area()
        self._resumo()
        self._atualizar_lista_item()

    def _atualizar_lista_item(self):
        if not self.det or not self.tv.exists(self.det.produto.id):
            return
        p, r = self.det.produto, self.det.resultado
        self.tv.item(p.id, values=(p.nome, TIPO_CURTO[p.tipo], self._texto_preco(p, r)))

    @staticmethod
    def _texto_preco(p, r) -> str:
        if not p.ativo:
            return "inativo"
        return "▲ pendente" if r.pendente else fmt_brl(r.preco_centavos)

    def _chips_topo(self):
        chave = None if not self.det else (self.det.produto.tipo, self.det.produto.ativo, self.det.resultado.pendente)
        if chave == self._chaves["chips"]:
            return
        self._chaves["chips"] = chave
        for w in self.chips_topo.winfo_children():
            w.destroy()
        if not self.det:
            return
        k, p, r = self.kit, self.det.produto, self.det.resultado
        k.chip(self.chips_topo, ROTULO_TIPO[p.tipo], "chip_off").pack(side="left", padx=(0, 6))
        if not p.ativo:
            k.chip(self.chips_topo, "Inativo", "chip_off").pack(side="left")
        elif r.pendente:
            k.chip(self.chips_topo, "▲ Receita pendente", "chip_hot").pack(side="left")
        else:
            k.chip(self.chips_topo, "✓ Preço disponível", "chip_ok").pack(side="left")

    def _botoes(self):
        chave = (self.det is None, None if self.det is None else self.det.produto.ativo,
                 () if self.det is None else tuple(self.det.usado_em))
        if chave == self._chaves["botoes"]:
            return
        self._chaves["botoes"] = chave
        for w in self.botoes.winfo_children():
            w.destroy()
        k = self.kit
        k.button(self.botoes, "Salvar produto", self.salvar, "primary").pack(side="left")
        if self.det is None:
            k.button(self.botoes, "Limpar", self.novo, "ghost").pack(side="left", padx=6)
            return
        k.button(self.botoes, "Descartar", self._descartar, "ghost").pack(side="left", padx=(6, 0))
        if self.det.produto.ativo:
            k.button(self.botoes, "Inativar", self._inativar, "secondary").pack(side="left", padx=6)
        else:
            k.button(self.botoes, "Reativar", self._reativar, "secondary").pack(side="left", padx=6)
        if self.det.usado_em:
            tk.Label(self.botoes, text="Usado em: " + ", ".join(self.det.usado_em), bg=T["surface"], fg=T["muted"],
                     font=k.sans(9)).pack(side="left", padx=8)

    def _atualizar_area(self):
        if self.det is None:       # produto novo: nada a somar ainda, mostra o guia no lugar da receita e do resumo
            self.area.pack_forget()
            self.resumo.pack_forget()
            self.guia.pack(fill="x", padx=18, pady=(8, 0), anchor="n")
            return
        self.guia.pack_forget()
        if not self.resumo.winfo_manager():
            self.resumo.pack(side="bottom", fill="x", padx=18, pady=(4, 10), before=self._form)
        self.area.pack(fill="both", expand=True, padx=18, pady=(2, 0))
        self._montar_abas()
        self._preencher_linhas()
        self._preparar_acoes()

    def _montar_abas(self):
        d = self.det
        chave = (self.est["aba"], len(d.receita), len(d.embalagem))
        if chave == self._chaves["abas"]:
            return
        self._chaves["abas"] = chave
        for w in self.abas.winfo_children():
            w.destroy()
        for chave, rot, n in (("receita", "Receita", len(d.receita)), ("embalagem", "Embalagem", len(d.embalagem))):
            self.kit.filter_chip(self.abas, f"{rot} ({n})", self.est["aba"] == chave,
                                 lambda c=chave: self._trocar_aba(c)).pack(side="left", padx=(0, 6))

    def _trocar_aba(self, chave):
        self.est["aba"] = chave
        self._layout_add = None
        self._organizar_add()
        self._linha_sel = None
        self._montar_abas()
        self._preencher_linhas()
        self._preparar_acoes()

    def _linhas(self):
        return self.det.receita if self.est["aba"] == "receita" else self.det.embalagem

    def _preencher_linhas(self):
        emb = self.est["aba"] == "embalagem"
        self.tv_linhas.delete(*self.tv_linhas.get_children())
        for i, l in enumerate(self._linhas()):
            nome = ("Produto • " if l.e_produto else "") + l.nome
            if emb:
                nome += f" · {ROTULO_APRESENTACAO[l.apresentacao]}"
            if not l.ativo:
                nome += " (inativa)"
            tags = ["odd" if i % 2 else "even"] + ([] if l.ativo else ["inativa"])
            self.tv_linhas.insert("", "end", iid=l.id, tags=tags, values=(
                nome, fmt_qtd(l.qtd_milesimos), l.unidade, _brl4(l.custo_unitario), _brl(l.custo)))

    def _resumo(self):
        c, v = self.celulas, self.valor_preco
        if not self.det:
            for lb in c.values():
                lb.configure(text="—")
            v.configure(text="—")
            return
        r = self.det.resultado
        c["Materiais"].configure(text=_brl(r.custo_basico))
        c["Embalagem"].configure(text=_brl(r.embalagem))
        if r.pendente:
            c["Lucro líquido"].configure(text="—")
            c["Margem real"].configure(text="—")
            v.configure(text="Receita pendente", font=self.kit.serif(15, "bold"))
        else:
            c["Lucro líquido"].configure(text=_brl(r.lucro_liquido))
            c["Margem real"].configure(text=f"{float(r.margem) * 100:.1f}%".replace(".", ","))
            v.configure(text=fmt_brl(r.preco_centavos), font=self.kit.serif(22, "bold"))

    # ------------------------------------------------------------------ linhas (receita / embalagem)
    def _preparar_acoes(self):
        """Mostra o formulário de adicionar, ou o de alterar/remover quando há linha selecionada."""
        k = self.kit
        self.erro_linha.pack_forget()
        ativo = self.det.produto.ativo
        emb = self.est["aba"] == "embalagem"
        sel = self._linha_sel
        modo = "inativo" if not ativo else ("adicionar" if sel is None else "alterar")
        refazer = modo != self._chaves["acoes"]      # os botões só mudam quando o modo muda
        if refazer:
            self._chaves["acoes"] = modo
            for w in self.botoes_linha.winfo_children():
                w.destroy()
        if emb and not self.combo_apres.winfo_ismapped():
            self.combo_apres.pack(side="left", padx=(4, 0), before=self.botoes_linha)
            self.linha_observacao.pack(side="bottom", fill="x", before=self.linha_add)
        if not emb:
            self.combo_apres.pack_forget()
            self.linha_observacao.pack_forget()
        if not ativo:
            self.combo.configure(state="disabled")
            self.entrada_qtd.configure(state="disabled")
            return
        self.entrada_qtd.configure(state="normal")
        if sel is None:
            self._carregar_opcoes()
            self.combo.configure(state="normal")
            self.v_item.set("")
            self.v_qtd.set("")
            self.v_observacao.set("")
            if refazer:
                k.button(self.botoes_linha, "Adicionar", self._acao_linha, "primary").pack(side="left")
        else:
            linha = next(l for l in self._linhas() if l.id == sel)
            self.combo.configure(state="disabled")
            self.v_item.set(linha.nome)
            self.v_qtd.set(fmt_qtd(linha.qtd_milesimos))
            if emb:
                self.v_observacao.set(linha.observacao)
                self.v_apres.set(ROTULO_APRESENTACAO[linha.apresentacao])
                self.combo_apres.configure(state="disabled")
            if refazer:
                k.button(self.botoes_linha, "Atualizar", self._acao_linha, "primary").pack(side="left")
                k.button(self.botoes_linha, "Remover", self._remover_linha, "secondary").pack(side="left", padx=4)
                k.button(self.botoes_linha, "✕", self._limpar_selecao_linha, "ghost").pack(side="left")
        if emb and sel is None:
            self.combo_apres.configure(state="readonly")

    def _carregar_opcoes(self):
        ops = (self.svc.opcoes_embalagem() if self.est["aba"] == "embalagem"
               else self.svc.opcoes_receita(self.det.produto.id))
        self._opcoes = {(f"Produto • {o.nome}" if o.tipo == "produto" else f"{o.nome} ({o.unidade})"): o for o in ops}
        self.combo.configure(values=list(self._opcoes))

    def _filtrar_opcoes(self, _e=None):
        if self._linha_sel is not None:
            return
        chave = chave_nome(self.v_item.get())
        self.combo.configure(values=[r for r in self._opcoes if chave in chave_nome(r)])

    def _ao_selecionar_linha(self, _e=None):
        sel = self.tv_linhas.selection()
        if not sel or sel[0] == self._linha_sel:
            return
        self._linha_sel = sel[0]
        self._preparar_acoes()

    def _limpar_selecao_linha(self):
        self._linha_sel = None
        self.tv_linhas.selection_remove(*self.tv_linhas.selection())
        self._preparar_acoes()

    def _erro_linha(self, msg):
        self.erro_linha.configure(text="▲ " + msg)
        self.erro_linha.pack(fill="x", pady=(4, 0))

    def _acao_linha(self):
        if self.det is None or not self.det.produto.ativo:
            return
        d, p = self.det, self.det.produto
        emb = self.est["aba"] == "embalagem"
        try:
            if self._linha_sel is not None:
                f = self.svc.alterar_embalagem if emb else self.svc.alterar_componente
                novo = f(self._linha_sel, p.id, p.versao, self.v_qtd.get())
            else:
                opcao = self._opcoes.get(self.v_item.get())
                if opcao is None:
                    self._erro_linha("Escolha um item da lista.")
                    self.combo.focus_set()
                    return
                if emb:
                    novo = self.svc.adicionar_embalagem(p.id, p.versao, opcao, self.v_qtd.get(),
                                                        COD_APRES[self.v_apres.get()])
                else:
                    novo = self.svc.adicionar_componente(p.id, p.versao, opcao, self.v_qtd.get())
            if emb:
                linha = (next(l for l in novo.embalagem if l.id == self._linha_sel) if self._linha_sel else
                         next(l for l in novo.embalagem if l.nome == opcao.nome and l.apresentacao == COD_APRES[self.v_apres.get()]))
                if linha.observacao != self.v_observacao.get().strip():
                    novo = self.svc.observar_embalagem(linha.id, p.id, novo.produto.versao, self.v_observacao.get())
        except ErroDeNegocio as e:
            self._falha_linha(e)
            return
        self.app.aviso("✓ " + ("Embalagem" if emb else "Receita") + " atualizada", "ok")
        self._atualizar_detalhe(novo)

    def _remover_linha(self):
        if self._linha_sel is None:
            return
        p, emb = self.det.produto, self.est["aba"] == "embalagem"
        try:
            f = self.svc.remover_embalagem if emb else self.svc.remover_componente
            novo = f(self._linha_sel, p.id, p.versao)
        except ErroDeNegocio as e:
            self._falha_linha(e)
            return
        self.app.aviso("✓ Linha removida", "ok")
        self._atualizar_detalhe(novo)

    def _falha_linha(self, e: ErroDeNegocio):
        self.app.aviso(e.mensagem, "erro")
        if e.codigo in ("PR_VERSAO_CONFLITO", "PR_NAO_ENCONTRADO", "PR_INATIVO", "PR_LINHA_NAO_ENCONTRADA"):
            messagebox.showwarning("Não foi possível salvar", e.mensagem, parent=self.app)
            self.recarregar(selecionar=self.det.produto.id)
            return
        self._erro_linha(e.mensagem)
        (self.entrada_qtd if getattr(e, "campo", None) == "quantidade" else self.combo).focus_set()

    # ------------------------------------------------------------------ formulário do produto
    def _valores(self):
        return tuple(self.v[c].get() for c in CAMPOS)

    def sujo(self) -> bool:
        return self.base is not None and self._valores() != self.base

    def _confirmar_descarte(self) -> bool:
        return messagebox.askyesno("Alterações não salvas", "Há alterações não salvas neste formulário.\n\nDescartar?",
                                   icon="warning", parent=self.app)

    def _com_guarda(self, acao):
        if self.sujo() and not self._confirmar_descarte():
            self.v_busca.set(self.est["busca"])
            return
        acao()

    def novo(self):
        def go():
            self._silencio = True
            self.tv.selection_remove(*self.tv.selection())
            self._silencio = False
            self._abrir(None)
            self.entradas["nome"].focus_set()
        self._com_guarda(go)

    def _descartar(self):
        if self.det:
            self._abrir(self.svc.detalhe(self.det.produto.id))

    def _focar_busca(self):
        self.busca.focus_set()
        self.busca.selection_range(0, "end")

    def _limpar_erros(self):
        for c in CAMPOS:
            self.erros[c].configure(text="")
            self.erros[c].pack_forget()
            if c != "tipo":
                self.entradas[c].configure(highlightbackground=T["line"])

    def _mostrar_erro(self, e: ErroDeNegocio):
        self._limpar_erros()
        campo = getattr(e, "campo", None)
        if campo in self.erros:
            self.erros[campo].configure(text="▲ " + e.mensagem)
            self.erros[campo].pack(fill="x")
            if campo != "tipo":
                self.entradas[campo].configure(highlightbackground=T["chip_hot"][1])
            self.entradas[campo].focus_set()
        else:
            self.app.aviso(e.mensagem, "erro")
            messagebox.showwarning("Não foi possível salvar", e.mensagem, parent=self.app)

    def salvar(self):
        if self.det is not None and not self.det.produto.ativo:
            self.app.aviso("Reative o produto para editar.", "erro")
            return
        v = {c: self.v[c].get() for c in CAMPOS}
        tipo = COD_TIPO.get(v["tipo"], v["tipo"])
        try:
            if self.det is None:
                d = self.svc.criar(v["nome"], tipo, v["indiretos"], v["lucro"])
            else:
                d = self.svc.atualizar(self.det.produto.id, self.det.produto.versao, v["nome"], tipo,
                                       v["indiretos"], v["lucro"])
        except ErroDeNegocio as e:
            self._mostrar_erro(e)
            if e.codigo in ("PR_VERSAO_CONFLITO", "PR_NAO_ENCONTRADO", "PR_INATIVO"):
                self.base = self._valores()
                self.recarregar(selecionar=self.det.produto.id if self.det else None)
            return
        self.app.aviso(f"✓ Salvo: {d.produto.nome}", "ok")
        self.base = self._valores()
        self.recarregar(selecionar=d.produto.id)

    def _inativar(self):
        if not self.det or not messagebox.askyesno(
                "Inativar", f"Inativar “{self.det.produto.nome}”?\n\nEle some da lista e pode ser reativado em "
                "“Mostrar inativos”.", parent=self.app):
            return
        self._mudar_situacao(self.svc.inativar)

    def _reativar(self):
        if self.det:
            self._mudar_situacao(self.svc.reativar)

    def _mudar_situacao(self, funcao):
        try:
            d = funcao(self.det.produto.id, self.det.produto.versao)
        except ErroDeNegocio as e:
            self.app.aviso(e.mensagem, "erro")
            messagebox.showwarning("Não foi possível concluir", e.mensagem, parent=self.app)
            self.base = self._valores()
            self.recarregar(selecionar=self.det.produto.id)
            return
        self.app.aviso(f"✓ {d.produto.nome}: {'ativo' if d.produto.ativo else 'inativado'}", "ok")
        self.base = self._valores()
        self.recarregar(selecionar=d.produto.id if (d.produto.ativo or self.est["inativos"]) else None)

    def _aplicar_passo(self):
        try:
            self.svc.definir_arredondamento(self.v_passo.get())
        except ErroDeNegocio as e:
            self.app.aviso(e.mensagem, "erro")
            self.entrada_passo.configure(highlightbackground=T["chip_hot"][1])
            return
        self.entrada_passo.configure(highlightbackground=T["line"])
        self.v_passo.set(centavos_para_campo(self.svc.arredondamento_centavos()))
        self.app.aviso("✓ Arredondamento atualizado: todos os preços foram recalculados", "ok")
        if self.sujo():   # não joga fora o que está sendo digitado: só atualiza a lista e o resumo
            self.recarregar_lista_e_resumo()
        else:
            self.recarregar(selecionar=self.est["sel"])

    def recarregar_lista_e_resumo(self):
        sel = self.est["sel"]
        self._silencio = True
        for i in self.tv.get_children():
            it = next(x for x in self.svc.listar(self.est["busca"], self.est["tipo"], self.est["inativos"])
                      if x.produto.id == i)
            self.tv.item(i, values=(it.produto.nome, TIPO_CURTO[it.produto.tipo], self._texto_preco(it.produto, it.resultado)))
        self._silencio = False
        if sel and self.det:
            self.det = self.svc.detalhe(sel)
            self._resumo()
            self._chips_topo()

    def rascunho(self):
        """Guarda o que foi digitado para sobreviver à troca de tema."""
        if self.sujo():
            self.est["rascunho"] = {c: self.v[c].get() for c in CAMPOS}
