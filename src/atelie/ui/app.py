"""Janela principal: menu lateral, barra de status, tema claro/escuro (Ctrl+T)."""
import tkinter as tk
from pathlib import Path

from . import theme
from .kit import Kit, Pill
from .pagina_materia_prima import PaginaMateriaPrima
from .theme import T, THEMES

ASSETS = Path(__file__).parent / "assets"

NAV = [  # (grupo, [(chave, ícone, rótulo)])  — glifos de texto: emoji colorido pode derrubar o Tk 8.6
    (None, [("inicio", "✿", "Início")]),
    ("Custos", [("mp", "❀", "Matérias-primas"), ("produtos", "♡", "Produtos e receitas"),
                ("embalagens", "❖", "Embalagens"), ("precos", "✦", "Preços e lucro")]),
    ("Vendas", [("pedidos", "❒", "Pedidos"), ("clientes", "☺", "Clientes")]),
]
DISPONIVEIS = {"inicio", "mp"}
TITULOS = {k: r for _, items in NAV for k, _, r in items}


class App(tk.Tk):
    def __init__(self, materias):
        super().__init__()
        self.materias = materias
        self.title("Tem Mimo Aqui · Ateliê")
        self.geometry("1320x800")
        self.minsize(1100, 720)
        self.kit = Kit(self)
        try:
            self.logo = tk.PhotoImage(file=str(ASSETS / "logo-64.png"))
        except tk.TclError:
            self.logo = None
        self.estado = {}      # estado das telas (sobrevive à troca de tema)
        self.atalhos = {}
        self.pagina, self.shell, self.atual = "mp", None, None
        self._msg = ""
        theme.aplicar(theme.carregar_preferencia())
        for seq, nome in (("<Control-n>", "ctrl+n"), ("<Control-s>", "ctrl+s"), ("<Control-f>", "ctrl+f")):
            self.bind(seq, lambda e, n=nome: self.atalhos.get(n, lambda: None)())
        self.bind("<Control-t>", lambda e: self.alternar_tema())
        self.bind("<Control-q>", lambda e: self.destroy())
        self.rebuild()

    # ----- tema
    def definir_tema(self, chave):
        if self.atual and hasattr(self.atual, "rascunho"):
            self.atual.rascunho()
        theme.aplicar(chave)
        theme.salvar_preferencia(chave)
        self.rebuild()

    def alternar_tema(self):
        self.definir_tema("claro" if theme.chave_atual() == "escuro" else "escuro")

    # ----- construção
    def rebuild(self):
        if self.shell is not None:
            self.shell.destroy()
        self.configure(bg=T["bg"])
        self.kit.apply_ttk()
        self.shell = tk.Frame(self, bg=T["bg"])
        self.shell.pack(fill="both", expand=True)
        self.side = tk.Frame(self.shell, bg=T["sidebar_bg"], width=252)
        self.side.pack(side="left", fill="y")
        self.side.pack_propagate(False)
        tk.Frame(self.shell, bg=T["line"], width=1).pack(side="left", fill="y")
        self.main = tk.Frame(self.shell, bg=T["bg"])
        self.main.pack(side="left", fill="both", expand=True)
        self.show(self.pagina)

    def show(self, chave):
        k = self.kit
        self.pagina = chave
        for w in self.main.winfo_children() + self.side.winfo_children():
            w.destroy()
        self.atalhos.clear()
        self.atual = None
        self._sidebar()
        status = tk.Frame(self.main, bg=T["cream"], height=28)
        status.pack(side="bottom", fill="x")
        self.lbl_msg = tk.Label(status, text="  " + self._msg, bg=T["cream"], fg=T["muted"], font=k.sans(9))
        self.lbl_msg.pack(side="left", pady=4)
        tk.Label(status, text=f"Tema: {T['nome']} (Ctrl+T)  ·  Ctrl+N novo · Ctrl+S salvar · Ctrl+F buscar  ",
                 bg=T["cream"], fg=T["muted"], font=k.sans(9)).pack(side="right", pady=4)
        body = tk.Frame(self.main, bg=T["bg"])
        body.pack(fill="both", expand=True, padx=30, pady=(24, 14))
        if chave == "mp":
            self.atual = PaginaMateriaPrima(self, body)
        elif chave == "inicio":
            self._inicio(body)
        else:
            self._em_breve(body, chave)

    def aviso(self, texto, tipo="ok"):
        self._msg = texto
        if self.lbl_msg.winfo_exists():
            self.lbl_msg.configure(text="  " + texto, fg=T["chip_ok"][1] if tipo == "ok" else T["chip_hot"][1])

    def ir(self, chave):
        if self.atual and hasattr(self.atual, "sujo") and self.atual.sujo():
            from tkinter import messagebox
            if not messagebox.askyesno("Alterações não salvas", "Há alterações não salvas.\n\nDescartar e sair desta tela?",
                                       icon="warning", parent=self):
                return
        self._msg = ""
        self.show(chave)

    # ----- menu lateral
    def _sidebar(self):
        k, sb = self.kit, self.side
        brand = tk.Frame(sb, bg=T["sidebar_bg"])
        brand.pack(fill="x", padx=18, pady=(20, 14))
        if self.logo:
            tk.Label(brand, image=self.logo, bg=T["sidebar_bg"]).pack(side="left", padx=(0, 10))
        words = tk.Frame(brand, bg=T["sidebar_bg"])
        words.pack(side="left")
        line = tk.Frame(words, bg=T["sidebar_bg"])
        line.pack(anchor="w")
        for txt, cor, slant in (("Tem ", T["primary"], "roman"), ("Mimo", T["accent"], "italic"), (" Aqui", T["primary"], "roman")):
            tk.Label(line, text=txt, bg=T["sidebar_bg"], fg=cor, font=k.serif(19, "bold", slant), pady=0).pack(side="left")
        sub = tk.Frame(words, bg=T["sidebar_bg"])
        sub.pack(anchor="w", fill="x")
        tk.Frame(sub, bg=T["gold"], width=14, height=1).pack(side="left", pady=(2, 0))
        tk.Label(sub, text=" ateliê ", bg=T["sidebar_bg"], fg=T["accent"], font=k.serif(12, "bold", "italic")).pack(side="left")
        tk.Frame(sub, bg=T["gold"], width=14, height=1).pack(side="left", pady=(2, 0))

        nav = tk.Frame(sb, bg=T["sidebar_bg"])
        nav.pack(fill="both", expand=True, pady=(4, 0))
        for grupo, items in NAV:
            if grupo:
                tk.Label(nav, text=grupo.upper(), bg=T["sidebar_bg"], fg=T["gold"], anchor="w",
                         font=k.sans(8, "bold")).pack(fill="x", padx=22, pady=(14, 3))
            for chave, icone, rotulo in items:
                self._item(nav, chave, icone, rotulo)

        foot = tk.Frame(sb, bg=T["sidebar_bg"])
        foot.pack(side="bottom", fill="x", padx=16, pady=14)
        tk.Label(foot, text="APARÊNCIA  (Ctrl+T alterna)", bg=T["sidebar_bg"], fg=T["gold"], anchor="w",
                 font=k.sans(8, "bold")).pack(fill="x", pady=(0, 6))
        row = tk.Frame(foot, bg=T["sidebar_bg"])
        row.pack(anchor="w")
        for chave, th in THEMES.items():
            on = th["nome"] == T["nome"]
            Pill(row, th["nome"], lambda c=chave: self.definir_tema(c), font=k.sans(9, "bold"), radius=14,
                 padx=11, pady=5, fill=T["primary"] if on else T["sidebar_bg"],
                 fg=T["on_primary"] if on else T["accent"], outline=T["primary"] if on else T["line"],
                 hover=T["primary"] if on else T["cream"]).pack(side="left", padx=(0, 5))

    def _item(self, parent, chave, icone, rotulo):
        k = self.kit
        ativo = chave == self.pagina
        pronto = chave in DISPONIVEIS
        bg = T["nav_active"] if ativo else T["sidebar_bg"]
        row = tk.Frame(parent, bg=bg, cursor="hand2")
        row.pack(fill="x", pady=1)
        barra = tk.Frame(row, bg=T["gold"] if ativo else bg, width=3)
        barra.pack(side="left", fill="y")
        ic = tk.Label(row, text=icone, bg=bg, fg=T["accent"] if pronto else T["muted"], font=(k.SYM, 12), width=2)
        ic.pack(side="left", padx=(15, 4), pady=7)
        lb = tk.Label(row, text=rotulo, bg=bg, anchor="w", fg=T["accent"] if ativo else (T["ink"] if pronto else T["muted"]),
                      font=k.sans(10, "bold" if ativo else "normal"))
        lb.pack(side="left", fill="x", expand=True)
        if not pronto:
            tk.Label(row, text="em breve", bg=bg, fg=T["muted"], font=k.sans(8)).pack(side="right", padx=10)
        partes = [row, barra, ic, lb, *[w for w in row.winfo_children() if w not in (barra, ic, lb)]]
        for w in partes:
            w.bind("<Button-1>", lambda e, c=chave: self.ir(c))
            if not ativo:
                w.bind("<Enter>", lambda e, p=partes: [x.configure(bg=T["cream"]) for x in p])
                w.bind("<Leave>", lambda e, p=partes: [x.configure(bg=T["sidebar_bg"]) for x in p])

    # ----- telas simples
    def _inicio(self, p):
        k = self.kit
        k.header(p, "Resumo do ateliê", "Tem Mimo Aqui Ateliê", "Pequenos detalhes, grandes afetos.")
        n = len(self.materias.listar())
        c = k.card(p)
        c.pack(fill="x")
        tk.Label(c, text="❀", bg=T["surface"], fg=T["gold"], font=(k.SYM, 14)).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(c, text=str(n), bg=T["surface"], fg=T["primary"], font=k.serif(28, "bold")).pack(anchor="w", padx=16)
        tk.Label(c, text="matérias-primas ativas", bg=T["surface"], fg=T["muted"], font=k.sans(9)).pack(anchor="w", padx=16)
        k.button(c, "Ver matérias-primas", lambda: self.ir("mp"), "primary").pack(anchor="w", padx=16, pady=14)

    def _em_breve(self, p, chave):
        k = self.kit
        k.header(p, "Em breve", TITULOS[chave])
        c = k.card(p)
        c.pack(fill="both", expand=True)
        tk.Label(c, text="✿", bg=T["surface"], fg=T["gold"], font=(k.SYM, 40)).pack(pady=(70, 6))
        tk.Label(c, text="Esta tela ainda será construída", bg=T["surface"], fg=T["primary"], font=k.serif(24, "bold")).pack()
        k.button(c, "Ir para matérias-primas", lambda: self.ir("mp"), "secondary").pack(pady=16)
