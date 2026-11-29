"""Tela de matérias-primas: lista + formulário (criar, editar, inativar/reativar)."""
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk

from ..domain.errors import ErroDeNegocio, ErroDeValidacao
from ..domain.money import centavos_para_campo, fmt_brl, fmt_brl4, fmt_qtd, parse_centavos, parse_milesimos
from ..domain.money import preco_unitario
from .theme import T

CAMPOS = ("nome", "preco", "quantidade", "unidade", "link")


class PaginaMateriaPrima:
    def __init__(self, app, parent):
        self.app, self.kit, self.svc = app, app.kit, app.materias
        self.est = app.estado.setdefault("mp", dict(busca="", unidade=None, inativas=False, sel=None, rascunho=None))
        self.atual = None          # matéria-prima aberta no formulário (None = nova)
        self.base = None           # valores do formulário ao abrir (para saber se há alterações)
        self._silencio = False
        self.v = {c: tk.StringVar() for c in CAMPOS}
        self.v_busca = tk.StringVar(value=self.est["busca"])
        self.v_unitario = tk.StringVar(value="—")
        self.erros, self.entradas = {}, {}
        self._montar(parent)
        app.atalhos.update({"ctrl+n": self.novo, "ctrl+s": self.salvar, "ctrl+f": self._focar_busca})
        self.recarregar(selecionar=self.est["sel"])
        if self.est["rascunho"]:
            for c, val in self.est["rascunho"].items():
                self.v[c].set(val)
        self.est["rascunho"] = None

    # ------------------------------------------------------------------ montagem
    def _montar(self, p):
        k = self.kit
        k.header(p, "Custos", "Matérias-primas", "Preço do pacote ÷ itens no pacote = preço por unidade.",
                 action="✚  Nova matéria-prima", on_action=self.novo)
        tools = tk.Frame(p, bg=T["bg"])
        tools.pack(fill="x", pady=(0, 10))
        tk.Label(tools, text="Buscar:", bg=T["bg"], fg=T["muted"], font=k.sans(9, "bold")).pack(side="left", padx=(0, 6))
        self.busca = k.entry(tools, self.v_busca, width=24)
        self.busca.pack(side="left", ipady=4, padx=(0, 12))
        tk.Label(tools, text="Unidade:", bg=T["bg"], fg=T["muted"], font=k.sans(9, "bold")).pack(side="left", padx=(0, 6))
        self.chips = tk.Frame(tools, bg=T["bg"])
        self.chips.pack(side="left")
        self.contagem = tk.Label(tools, text="", bg=T["bg"], fg=T["muted"], font=k.sans(9))
        self.contagem.pack(side="right")
        self._chips()

        split = tk.Frame(p, bg=T["bg"])
        split.pack(fill="both", expand=True)
        painel = k.card(split, width=350)  # empacotado primeiro: mantém a largura; a tabela cede espaço
        painel.pack(side="right", fill="y", padx=(16, 0))
        painel.pack_propagate(False)
        self.wrap, self.tv = k.table(split, ["Material", "Preço pacote", "Itens", "Un.", "Preço por unidade", "Situação"],
                                     [196, 100, 52, 42, 125, 76], anchors={1: "e", 2: "e", 3: "center", 4: "e", 5: "center"})
        self.wrap.pack(side="left", fill="both", expand=True)
        self.vazio = tk.Label(self.wrap, text="", bg=T["surface"], fg=T["muted"], font=k.sans(11), justify="center")
        self.tv.bind("<<TreeviewSelect>>", self._ao_selecionar)
        self.tv.bind("<Double-1>", lambda e: self._abrir_link())

        self.titulo = tk.Label(painel, text="", bg=T["surface"], fg=T["primary"], font=k.serif(20, "bold"))
        self.titulo.pack(anchor="w", padx=16, pady=(12, 6))
        form = tk.Frame(painel, bg=T["surface"])
        form.pack(fill="x", padx=16)
        def campo_texto(pai, chave, rotulo):
            w, e = k.field(pai, rotulo, lambda b: k.entry(b, self.v[chave], width=8))
            self.entradas[chave], self.erros[chave] = w, e
            w.bind("<Return>", lambda ev: self.salvar())

        campo_texto(form, "nome", "Material")
        campo_texto(form, "preco", "Preço do pacote (R$)")
        linha = tk.Frame(form, bg=T["surface"])
        linha.pack(fill="x")
        esq, dir_ = tk.Frame(linha, bg=T["surface"]), tk.Frame(linha, bg=T["surface"])
        esq.pack(side="left", fill="x", expand=True, padx=(0, 8))
        dir_.pack(side="left", fill="x", expand=True)
        campo_texto(esq, "quantidade", "Itens no pacote")
        w, e = k.field(dir_, "Unidade de medida", lambda b: ttk.Combobox(
            b, textvariable=self.v["unidade"], values=self.svc.unidades(), state="readonly", width=6))
        self.entradas["unidade"], self.erros["unidade"] = w, e
        w.bind("<<ComboboxSelected>>", lambda ev: self._recalcular())
        w, e = k.field(form, "Link da compra (opcional)", lambda b: k.entry(b, self.v["link"]))
        self.entradas["link"], self.erros["link"] = w, e
        w.bind("<Return>", lambda ev: self.salvar())
        k.field(form, "Preço por unidade (automático)", lambda b: k.entry(b, self.v_unitario, readonly=True))
        self.v["preco"].trace_add("write", lambda *_: self._recalcular())
        self.v["quantidade"].trace_add("write", lambda *_: self._recalcular())
        self.v["unidade"].trace_add("write", lambda *_: self._recalcular())
        self.v_busca.trace_add("write", lambda *_: self._ao_buscar())

        self.botoes = tk.Frame(painel, bg=T["surface"])
        self.botoes.pack(fill="x", padx=16, pady=(2, 8))
        self.hist = tk.Label(painel, text="", bg=T["surface"], fg=T["muted"], font=k.sans(9), justify="left", anchor="w")
        self.hist.pack(fill="x", padx=16, pady=(0, 10))

    def _chips(self):
        for w in self.chips.winfo_children():
            w.destroy()
        k = self.kit
        for u in [None, *self.svc.unidades()]:
            k.filter_chip(self.chips, "todas" if u is None else u, self.est["unidade"] == u,
                          lambda u=u: self._filtrar_unidade(u)).pack(side="left", padx=2)
        tk.Frame(self.chips, bg=T["line"], width=1, height=22).pack(side="left", padx=8)
        k.filter_chip(self.chips, "Mostrar inativas", self.est["inativas"], self._alternar_inativas).pack(side="left")

    def _botoes(self):
        for w in self.botoes.winfo_children():
            w.destroy()
        k = self.kit
        linha1 = tk.Frame(self.botoes, bg=T["surface"])
        linha1.pack(fill="x")
        k.button(linha1, "Salvar", self.salvar, "primary").pack(side="left")
        if self.atual is None:
            k.button(linha1, "Limpar", self.novo, "ghost").pack(side="left", padx=6)
            return
        k.button(linha1, "Descartar alterações", self._descartar, "ghost").pack(side="left", padx=(6, 0))
        linha2 = tk.Frame(self.botoes, bg=T["surface"])
        linha2.pack(fill="x", pady=(6, 0))
        if self.atual.link_compra:
            k.button(linha2, "Abrir link ↗", self._abrir_link, "secondary").pack(side="left", padx=(0, 6))
        if self.atual.ativo:
            k.button(linha2, "Inativar", self._inativar, "secondary").pack(side="left")
        else:
            k.button(linha2, "Reativar", self._reativar, "secondary").pack(side="left")

    # ------------------------------------------------------------------ lista
    def recarregar(self, selecionar=None):
        itens = self.svc.listar(self.est["busca"], self.est["unidade"], self.est["inativas"])
        self._silencio = True
        self.tv.delete(*self.tv.get_children())
        for i, m in enumerate(itens):
            tags = ["odd" if i % 2 else "even"] + ([] if m.ativo else ["inativa"])
            self.tv.insert("", "end", iid=m.id, tags=tags, values=(
                m.nome, fmt_brl(m.preco_pacote_centavos), fmt_qtd(m.qtd_pacote_milesimos), m.unidade,
                fmt_brl4(m.preco_unitario), "Ativa" if m.ativo else "Inativa"))
        self._silencio = False
        n = len(itens)
        self.contagem.configure(text=f"{n} matéria{'s' if n != 1 else ''}-prima{'s' if n != 1 else ''}")
        filtrando = bool(self.est["busca"] or self.est["unidade"])
        if n == 0:
            self.vazio.configure(text=("Nenhum resultado para este filtro." if filtrando else
                                       "Nenhuma matéria-prima cadastrada ainda.\n\nPreencha o formulário ao lado\n"
                                       "e clique em Salvar para cadastrar a primeira."))
            self.vazio.place(relx=0.5, rely=0.4, anchor="center")
        else:
            self.vazio.place_forget()
        if selecionar and self.tv.exists(selecionar):
            self._silencio = True
            self.tv.selection_set(selecionar)
            self.tv.see(selecionar)
            self._silencio = False
            self._abrir(self.svc.repo.obter(selecionar))
        else:
            self._abrir(None)

    def _ao_buscar(self):
        self.est["busca"] = self.v_busca.get()
        self._com_guarda(lambda: self.recarregar())

    def _filtrar_unidade(self, u):
        def go():
            self.est["unidade"] = u
            self._chips()
            self.recarregar()
        self._com_guarda(go)

    def _alternar_inativas(self):
        def go():
            self.est["inativas"] = not self.est["inativas"]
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
        if self.atual is not None and alvo == self.atual.id:
            return

        def go():
            self._abrir(self.svc.repo.obter(alvo))
        if self.sujo() and not self._confirmar_descarte():
            self._silencio = True
            self.tv.selection_set(self.atual.id) if self.atual else self.tv.selection_remove(alvo)
            self._silencio = False
            return
        go()

    # ------------------------------------------------------------------ formulário
    def _abrir(self, m):
        """Carrega uma matéria-prima (ou formulário vazio) e redefine o estado 'limpo'."""
        self.atual = m
        self.est["sel"] = m.id if m else None
        self._limpar_erros()
        if m:
            vals = dict(nome=m.nome, preco=centavos_para_campo(m.preco_pacote_centavos),
                        quantidade=fmt_qtd(m.qtd_pacote_milesimos), unidade=m.unidade, link=m.link_compra or "")
            self.titulo.configure(text="Editar matéria-prima" if m.ativo else "Matéria-prima inativa")
        else:
            vals = dict(nome="", preco="", quantidade="", unidade="", link="")
            self.titulo.configure(text="Nova matéria-prima")
        for c, val in vals.items():
            self.v[c].set(val)
        self.base = self._valores()
        estado = "normal" if (m is None or m.ativo) else "disabled"
        for c in ("nome", "preco", "quantidade", "link"):
            self.entradas[c].configure(state=estado)
        self.entradas["unidade"].configure(state="readonly" if estado == "normal" else "disabled")
        self._recalcular()
        self._botoes()
        self._historico()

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
        if self.atual:
            self._abrir(self.svc.repo.obter(self.atual.id))

    def _focar_busca(self):
        self.busca.focus_set()
        self.busca.selection_range(0, "end")

    def _recalcular(self):
        try:
            c, q = parse_centavos(self.v["preco"].get()), parse_milesimos(self.v["quantidade"].get())
            self.v_unitario.set(fmt_brl4(preco_unitario(c, q)) + (f" / {self.v['unidade'].get()}" if self.v["unidade"].get() else "")
                                if q > 0 else "—")
        except ErroDeValidacao:
            self.v_unitario.set("—")

    def _limpar_erros(self):
        for c in CAMPOS:
            self.erros[c].configure(text="")
            self.erros[c].pack_forget()
            if c != "unidade":
                self.entradas[c].configure(highlightbackground=T["line"])

    def _mostrar_erro(self, e: ErroDeNegocio):
        self._limpar_erros()
        campo = getattr(e, "campo", None)
        if campo in self.erros:
            self.erros[campo].configure(text="▲ " + e.mensagem)
            self.erros[campo].pack(fill="x")
            if campo != "unidade":
                self.entradas[campo].configure(highlightbackground=T["chip_hot"][1])
            self.entradas[campo].focus_set()
        else:
            self.app.aviso(e.mensagem, "erro")
            messagebox.showwarning("Não foi possível salvar", e.mensagem, parent=self.app)

    def _historico(self):
        if not self.atual:
            self.hist.configure(text="")
            return
        linhas = ["HISTÓRICO DE PREÇOS"]
        for h in self.svc.historico(self.atual.id)[:3]:
            data = h.registrado_em[:16]
            d = f"{data[8:10]}/{data[5:7]}/{data[:4]} {data[11:]}"
            linhas.append(f"{d}  ·  {fmt_brl(h.preco_pacote_centavos)} ÷ {fmt_qtd(h.qtd_pacote_milesimos)} {h.unidade}")
        self.hist.configure(text="\n".join(linhas))

    # ------------------------------------------------------------------ ações
    def salvar(self):
        if self.atual is not None and not self.atual.ativo:
            self.app.aviso("Reative a matéria-prima para editar.", "erro")
            return
        v = {c: self.v[c].get() for c in CAMPOS}
        try:
            if self.atual is None:
                m = self.svc.criar(v["nome"], v["preco"], v["quantidade"], v["unidade"], v["link"])
            else:
                m = self.svc.atualizar(self.atual.id, self.atual.versao, v["nome"], v["preco"],
                                       v["quantidade"], v["unidade"], v["link"])
        except ErroDeNegocio as e:
            self._mostrar_erro(e)
            if e.codigo in ("MP_VERSAO_CONFLITO", "MP_NAO_ENCONTRADO", "MP_INATIVO"):
                self.base = self._valores()  # o aviso já foi dado; recarrega sem perguntar
                self.recarregar(selecionar=self.atual.id if self.atual else None)
            return
        self.app.aviso(f"✓ Salvo: {m.nome}", "ok")
        self.base = self._valores()
        self.recarregar(selecionar=m.id)

    def _inativar(self):
        if not self.atual or not messagebox.askyesno(
                "Inativar", f"Inativar “{self.atual.nome}”?\n\nEla some da lista (receitas antigas continuam "
                "funcionando) e pode ser reativada em “Mostrar inativas”.", parent=self.app):
            return
        self._mudar_situacao(self.svc.inativar)

    def _reativar(self):
        if self.atual:
            self._mudar_situacao(self.svc.reativar)

    def _mudar_situacao(self, funcao):
        try:
            m = funcao(self.atual.id, self.atual.versao)
        except ErroDeNegocio as e:
            self.app.aviso(e.mensagem, "erro")
            messagebox.showwarning("Não foi possível concluir", e.mensagem, parent=self.app)
            self.base = self._valores()
            self.recarregar(selecionar=self.atual.id)
            return
        self.app.aviso(f"✓ {m.nome}: {'ativa' if m.ativo else 'inativada'}", "ok")
        self.base = self._valores()
        self.recarregar(selecionar=m.id if self.tv.exists(m.id) or (m.ativo or self.est["inativas"]) else None)

    def _abrir_link(self):
        if self.atual and self.atual.link_compra:
            webbrowser.open(self.atual.link_compra)

    def rascunho(self):
        """Guarda o que foi digitado para sobreviver à troca de tema."""
        if self.sujo():
            self.est["rascunho"] = {c: self.v[c].get() for c in CAMPOS}
