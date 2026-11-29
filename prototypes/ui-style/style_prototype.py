#!/usr/bin/env python3
"""Protótipo de ESTILO do app desktop do ateliê Tem Mimo Aqui (Tkinter).

Só serve para decidir cores, tipografia, navegação e aparência dos componentes.
Os dados são de exemplo (inspirados na planilha de custos) e nada é salvo.

Uso:  python3 prototypes/ui-style/style_prototype.py
      Ctrl+T alterna entre claro e escuro; Ctrl+Q fecha.
Requer: python3-tk (sudo apt install python3-tk). Sem outras dependências.
"""
import tkinter as tk
from decimal import ROUND_CEILING, Decimal, InvalidOperation
from pathlib import Path
from tkinter import font as tkfont
from tkinter import ttk

HERE = Path(__file__).resolve().parent

# --------------------------------------------------------------------------- temas
# Tokens com os mesmos nomes do site (website/css/styles.css) quando existem.
THEMES = {
    "claro": dict(  # tirado do logotipo: turquesa, rosa e dourado
        nome="Claro", desc="Turquesa, rosa e dourado sobre fundo creme",
        bg="#fdf6ee", surface="#fffefb", cream="#f6ebe0", rose="#f9dcd8", champagne="#f3e2c2",
        line="#e8d9c8", ink="#34302c", muted="#6b6058",
        primary="#2b7f77", on_primary="#fffefb", accent="#b4524c", gold="#b8892a",
        sidebar_bg="#fffaf4", nav_active="#fbe3df", zebra="#fdf9f3", select="#d6efe9",
        chip_ok=("#d6efe9", "#1f6b63"), chip_warn=("#f7e8c4", "#7a5a12"),
        chip_hot=("#fbdcd8", "#a3443e"), chip_off=("#efe7de", "#6b6058"),
    ),
    "escuro": dict(  # mesma identidade, fundo verde-petróleo profundo
        nome="Escuro", desc="Verde-petróleo profundo com turquesa, rosa e dourado",
        bg="#182322", surface="#213030", cream="#2a3b3a", rose="#4a3335", champagne="#3d3a2a",
        line="#37504e", ink="#f3ece2", muted="#a9bdb8",
        primary="#5cbdb0", on_primary="#10211f", accent="#f0a9a3", gold="#d9b25a",
        sidebar_bg="#141e1d", nav_active="#213030", zebra="#1d2b2a", select="#2f4b48",
        chip_ok=("#1f4a44", "#9be0d3"), chip_warn=("#4a3d1c", "#ecd08a"),
        chip_hot=("#52302f", "#f4b6b0"), chip_off=("#2c3a38", "#a9bdb8"),
    ),
}
T = dict(THEMES["claro"])  # tema atual (mutável; a interface é reconstruída ao trocar)


def mix(a, b, t):
    """Mistura duas cores #rrggbb (t=0 -> a, t=1 -> b)."""
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))


# --------------------------------------------------------------------------- dados de exemplo
def brl(v):
    s = f"{Decimal(v):,.2f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def dec(txt):
    try:
        return Decimal(str(txt).strip().replace(".", "").replace(",", ".")) if "," in str(txt) \
            else Decimal(str(txt).strip())
    except InvalidOperation:
        return None


def preco_sugerido(materiais, indiretos, lucro, passo=Decimal("0.50")):
    """Regra da planilha: preço = materiais / (1 - indiretos% - lucro%), arredondado PARA CIMA."""
    bruto = Decimal(materiais) / (1 - Decimal(indiretos) - Decimal(lucro))
    return (bruto / passo).to_integral_value(rounding=ROUND_CEILING) * passo


MATERIAIS = [  # nome, preço do pacote, itens no pacote, unidade
    ("50 Potes p/ Vela c/ Rolha + 50 Pavios", "166.38", "50", "un"),
    ("Cera de Coco Solven para Velas Artesanais", "47.90", "1", "kg"),
    ("Kit 4 Essências Óleo para Velas e Aromatizadores", "44.96", "200", "mL"),
    ("Adesivos Dupla Face Autocolantes 1 cm", "19.59", "100", "un"),
    ("Adesivo decorativo – retangular 2 x 4 cm", "0.80", "1", "un"),
    ("Adesivo decorativo – retangular 4 x 4 cm", "1.60", "1", "un"),
    ("Vidro Aromatizador Cubo 100 ml Tampa Luxo", "78.99", "10", "un"),
    ("Caixas para 1 Mini Bolo 9x9x9 Tampa Acetato", "25.90", "10", "un"),
    ("Sacola de Presente Transparente Fosca", "39.90", "12", "un"),
    ("Saquinhos 15x10 cm de Tecido Organza", "7.99", "10", "un"),
    ("Fio de Juta Natural Lurex Dourado", "18.45", "100", "m"),
    ("Chaton de Coração Prateado", "11.00", "100", "un"),
]
RECEITA_VELA40 = [  # componente, qtd, unidade, custo unitário
    ("50 Potes p/ Vela c/ Rolha + 50 Pavios", "1", "un", "3.3276"),
    ("Cera de Coco Solven para Velas Artesanais", "0.033", "kg", "47.9"),
    ("Kit 4 Essências Óleo para Velas", "3.3", "mL", "0.2248"),
    ("Adesivos Dupla Face Autocolantes 1 cm", "1", "un", "0.1959"),
    ("Adesivo decorativo – retangular 2 x 4 cm", "2", "un", "0.80"),
    ("Fio de Juta Natural Lurex Dourado", "0.25", "m", "0.1845"),
    ("Chaton de Coração Prateado", "1", "un", "0.11"),
]
PRODUTOS = [  # nome, tipo, materiais, embalagem, indiretos, lucro, situação   (valores ilustrativos, exceto a 1ª linha)
    ("Vela 40 mL - Baunilha", "Produto-base", "7.6021", "0.80", "0.20", "0.23", "ok"),
    ("Vela 40 mL - Lavanda", "Produto-base", "7.6021", "0.80", "0.20", "0.23", "ok"),
    ("Vela 150 mL - Lavanda", "Produto-base", "17.40", "0.80", "0.20", "0.25", "ok"),
    ("Aromatizador 100 mL - Baunilha", "Produto-base", "14.10", "2.59", "0.20", "0.25", "ok"),
    ("HomeSpray - Baunilha", "Produto-base", "9.30", "0.80", "0.20", "0.25", "ok"),
    ("Kit 3 velas sortidas - 40 mL", "Kit", "22.80", "2.59", "0.00", "0.23", "ok"),
    ("Kit Sacolinha pequena", "Kit", "0", "0", "0.00", "0.00", "pendente"),
]
PEDIDOS = [  # nº, cliente fictício, entrega, etapa, total, recebido
    ("PED-00017", "Cliente Exemplo A", "02/12/2026", "Em produção", "126.00", "63.00"),
    ("PED-00016", "Cliente Exemplo B", "03/12/2026", "Aguardando", "46.50", "0.00"),
    ("PED-00015", "Cliente Exemplo C", "05/12/2026", "Em produção", "210.00", "100.00"),
    ("PED-00014", "Cliente Exemplo D", "28/11/2026", "Entregue", "87.00", "87.00"),
    ("PED-00013", "Cliente Exemplo E", "24/11/2026", "Entregue", "46.50", "46.50"),
    ("PED-00012", "Cliente Exemplo F", "30/11/2026", "Atrasado", "60.00", "0.00"),
    ("PED-00011", "Cliente Exemplo G", "20/11/2026", "Cancelado", "30.00", "0.00"),
]
ETAPA_CHIP = {"Entregue": "chip_ok", "Em produção": "chip_warn", "Aguardando": "chip_off",
              "Atrasado": "chip_hot", "Cancelado": "chip_off"}

NAV = [  # (grupo, [(chave, ícone, rótulo)])  — glifos de texto: emoji colorido pode derrubar o Tk 8.6
    (None, [("inicio", "✿", "Início")]),
    ("Custos", [("mp", "❀", "Matérias-primas"), ("produtos", "♡", "Produtos e receitas"),
                ("embalagens", "❖", "Embalagens"), ("precos", "✦", "Preços e lucro")]),
    ("Vendas", [("pedidos", "❒", "Pedidos"), ("clientes", "☺", "Clientes")]),
    ("Ajustes", [("config", "⚙", "Configurações"), ("estilo", "◐", "Guia de estilo"),
                 ("guia", "?", "Ajuda")]),
]
TITULOS = {k: r for _, items in NAV for k, _, r in items}


# --------------------------------------------------------------------------- widgets
class Pill(tk.Canvas):
    """Botão/chip arredondado desenhado em Canvas (ttk não arredonda no Linux)."""

    def __init__(self, parent, text, command=None, *, fill, fg, outline=None, hover=None,
                 font, radius=6, padx=16, pady=8, bg=None):
        f = tkfont.Font(font=font)
        w, h = f.measure(text) + 2 * padx, f.metrics("linespace") + 2 * pady
        super().__init__(parent, width=w, height=h, bg=bg or parent.cget("bg"),
                         highlightthickness=0, cursor="hand2" if command else "")
        r = min(radius, h // 2)
        x1, y1, x2, y2 = 1, 1, w - 1, h - 1
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
               x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        self._fill, self._hover = fill, hover or fill
        self._shape = self.create_polygon(pts, smooth=True, fill=fill, outline=outline or fill)
        self._text = self.create_text(w / 2, h / 2, text=text, fill=fg, font=font)
        if command:
            self.bind("<Button-1>", lambda e: command())
            self.bind("<Enter>", lambda e: self.itemconfigure(self._shape, fill=self._hover))
            self.bind("<Leave>", lambda e: self.itemconfigure(self._shape, fill=self._fill))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Tem Mimo Aqui · Ateliê — protótipo de estilo")
        self.geometry("1220x780")
        self.minsize(1040, 660)
        fam = set(tkfont.families())
        pick = lambda opts: next((o for o in opts if o in fam), opts[-1])
        self.SERIF = pick(["Cormorant Garamond", "Georgia", "Noto Serif", "DejaVu Serif"])
        self.SANS = pick(["DM Sans", "Noto Sans", "Liberation Sans", "DejaVu Sans"])
        self.SYM = pick(["DejaVu Sans", self.SANS])
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        try:
            self.logo = tk.PhotoImage(file=str(HERE / "assets" / "logo-64.png"))
        except tk.TclError:
            self.logo = None
        self.page, self.shell = "inicio", None
        self.bind("<Control-t>", lambda e: self.toggle_theme())
        self.bind("<Control-q>", lambda e: self.destroy())
        self.rebuild()

    # ----- fontes helpers
    def sans(self, size=10, weight="normal", slant="roman"):
        return (self.SANS, size, weight, slant) if slant != "roman" else (self.SANS, size, weight)

    def serif(self, size=14, weight="normal", slant="roman"):
        return (self.SERIF, size, weight, slant) if slant != "roman" else (self.SERIF, size, weight)

    # ----- tema / construção
    def set_theme(self, key):
        T.clear()
        T.update(THEMES[key])
        self.rebuild()

    def toggle_theme(self):
        self.set_theme("claro" if T["nome"] == "Escuro" else "escuro")

    def apply_ttk(self):
        s = self.style
        s.configure(".", background=T["bg"], foreground=T["ink"], font=self.sans(10))
        s.configure("Treeview", background=T["surface"], fieldbackground=T["surface"], foreground=T["ink"],
                    rowheight=32, borderwidth=0, font=self.sans(10))
        s.configure("Treeview.Heading", background=T["cream"], foreground=T["accent"], relief="flat",
                    font=self.sans(9, "bold"), padding=(8, 7), borderwidth=0)
        s.map("Treeview.Heading", background=[("active", T["champagne"])])
        s.map("Treeview", background=[("selected", T["select"])], foreground=[("selected", T["ink"])])
        s.configure("Vertical.TScrollbar", background=T["line"], troughcolor=T["surface"], bordercolor=T["surface"],
                    arrowcolor=T["muted"], lightcolor=T["line"], darkcolor=T["line"], gripcount=0)
        s.configure("TCombobox", fieldbackground=T["surface"], background=T["cream"], foreground=T["ink"],
                    arrowcolor=T["accent"], bordercolor=T["line"], lightcolor=T["line"], darkcolor=T["line"],
                    padding=6, selectbackground=T["surface"], selectforeground=T["ink"])
        s.map("TCombobox", fieldbackground=[("readonly", T["surface"])], bordercolor=[("focus", T["accent"])])
        self.option_add("*TCombobox*Listbox.background", T["surface"])
        self.option_add("*TCombobox*Listbox.foreground", T["ink"])
        self.option_add("*TCombobox*Listbox.selectBackground", T["select"])
        self.option_add("*TCombobox*Listbox.selectForeground", T["ink"])
        self.option_add("*TCombobox*Listbox.font", self.sans(10))

    def rebuild(self):
        if self.shell is not None:
            self.shell.destroy()
        self.configure(bg=T["bg"])
        self.apply_ttk()
        self.shell = tk.Frame(self, bg=T["bg"])
        self.shell.pack(fill="both", expand=True)
        self.side = tk.Frame(self.shell, bg=T["sidebar_bg"], width=252)
        self.side.pack(side="left", fill="y")
        self.side.pack_propagate(False)
        self.build_sidebar(self.side)
        tk.Frame(self.shell, bg=T["line"], width=1).pack(side="left", fill="y")
        self.main = tk.Frame(self.shell, bg=T["bg"])
        self.main.pack(side="left", fill="both", expand=True)
        self.show(self.page)

    # ----- sidebar
    def build_sidebar(self, sb):
        brand = tk.Frame(sb, bg=T["sidebar_bg"])
        brand.pack(fill="x", padx=18, pady=(20, 14))
        if self.logo:
            tk.Label(brand, image=self.logo, bg=T["sidebar_bg"]).pack(side="left", padx=(0, 10))
        words = tk.Frame(brand, bg=T["sidebar_bg"])
        words.pack(side="left")
        line = tk.Frame(words, bg=T["sidebar_bg"])
        line.pack(anchor="w")
        for txt, color, slant in (("Tem ", T["primary"], "roman"), ("Mimo", T["accent"], "italic"),
                                  (" Aqui", T["primary"], "roman")):
            tk.Label(line, text=txt, bg=T["sidebar_bg"], fg=color,
                     font=self.serif(19, "bold", slant), pady=0).pack(side="left")
        sub = tk.Frame(words, bg=T["sidebar_bg"])
        sub.pack(anchor="w", fill="x")
        tk.Frame(sub, bg=T["gold"], width=14, height=1).pack(side="left", pady=(2, 0))
        tk.Label(sub, text=" ateliê ", bg=T["sidebar_bg"], fg=T["accent"],
                 font=self.serif(12, "bold", "italic")).pack(side="left")
        tk.Frame(sub, bg=T["gold"], width=14, height=1).pack(side="left", pady=(2, 0))

        nav = tk.Frame(sb, bg=T["sidebar_bg"])
        nav.pack(fill="both", expand=True, pady=(4, 0))
        for group, items in NAV:
            if group:
                tk.Label(nav, text=group.upper(), bg=T["sidebar_bg"], fg=T["gold"], anchor="w",
                         font=self.sans(8, "bold")).pack(fill="x", padx=22, pady=(14, 3))
            for key, icon, label in items:
                self.nav_item(nav, key, icon, label)

        foot = tk.Frame(sb, bg=T["sidebar_bg"])
        foot.pack(side="bottom", fill="x", padx=16, pady=14)
        tk.Label(foot, text="APARÊNCIA  (Ctrl+T alterna)", bg=T["sidebar_bg"], fg=T["gold"], anchor="w",
                 font=self.sans(8, "bold")).pack(fill="x", pady=(0, 6))
        row = tk.Frame(foot, bg=T["sidebar_bg"])
        row.pack(anchor="w")
        for key, th in THEMES.items():
            on = th["nome"] == T["nome"]
            Pill(row, th["nome"], lambda k=key: self.set_theme(k), font=self.sans(9, "bold"), radius=14,
                 padx=11, pady=5, fill=T["primary"] if on else T["sidebar_bg"],
                 fg=T["on_primary"] if on else T["accent"], outline=T["primary"] if on else T["line"],
                 hover=T["primary"] if on else T["cream"]).pack(side="left", padx=(0, 5))

    def nav_item(self, parent, key, icon, label):
        active = key == self.page
        bg = T["nav_active"] if active else T["sidebar_bg"]
        row = tk.Frame(parent, bg=bg, cursor="hand2")
        row.pack(fill="x", pady=1)
        bar = tk.Frame(row, bg=T["gold"] if active else bg, width=3)
        bar.pack(side="left", fill="y")
        ic = tk.Label(row, text=icon, bg=bg, fg=T["accent"], font=(self.SYM, 12), width=2)
        ic.pack(side="left", padx=(15, 4), pady=7)
        lb = tk.Label(row, text=label, bg=bg, anchor="w",
                      fg=T["accent"] if active else T["ink"], font=self.sans(10, "bold" if active else "normal"))
        lb.pack(side="left", fill="x", expand=True)
        parts = (row, bar, ic, lb)
        for w in parts:
            w.bind("<Button-1>", lambda e, k=key: self.show(k))
            if not active:
                w.bind("<Enter>", lambda e, p=parts: [x.configure(bg=T["cream"]) for x in p])
                w.bind("<Leave>", lambda e, p=parts: [x.configure(bg=T["sidebar_bg"]) for x in p])

    # ----- páginas
    def show(self, key):
        self.page = key
        for w in self.main.winfo_children():
            w.destroy()
        for w in self.side.winfo_children():  # redesenha o menu para marcar a página ativa
            w.destroy()
        self.build_sidebar(self.side)
        status = tk.Frame(self.main, bg=T["cream"], height=28)
        status.pack(side="bottom", fill="x")
        tk.Label(status, text="  Dados de exemplo · protótipo de estilo", bg=T["cream"], fg=T["muted"],
                 font=self.sans(9)).pack(side="left", pady=4)
        tk.Label(status, text=f"Tema: {T['nome']}  ·  ✓ Tudo salvo  ", bg=T["cream"], fg=T["muted"],
                 font=self.sans(9)).pack(side="right", pady=4)
        body = tk.Frame(self.main, bg=T["bg"])
        body.pack(fill="both", expand=True, padx=30, pady=(24, 14))
        (getattr(self, f"page_{key}", None) or self.page_vazia)(body)

    def header(self, parent, eyebrow, title, subtitle="", action=None):
        top = tk.Frame(parent, bg=T["bg"])
        top.pack(fill="x", pady=(0, 18))
        left = tk.Frame(top, bg=T["bg"])
        left.pack(side="left")
        e = tk.Frame(left, bg=T["bg"])
        e.pack(anchor="w")
        tk.Frame(e, bg=T["gold"], width=26, height=1).pack(side="left", padx=(0, 8), pady=(2, 0))
        tk.Label(e, text=eyebrow.upper(), bg=T["bg"], fg=T["accent"], font=self.sans(8, "bold")).pack(side="left")
        tk.Label(left, text=title, bg=T["bg"], fg=T["primary"], font=self.serif(30, "bold")).pack(anchor="w")
        if subtitle:
            tk.Label(left, text=subtitle, bg=T["bg"], fg=T["muted"], font=self.sans(10)).pack(anchor="w")
        if action:
            self.button(top, action, kind="primary").pack(side="right", anchor="s", pady=4)

    def button(self, parent, text, command=None, kind="primary"):
        f = self.sans(10, "bold")
        if kind == "primary":
            return Pill(parent, text, command or (lambda: None), font=f, fill=T["primary"], fg=T["on_primary"],
                        hover=mix(T["primary"], T["ink"], 0.18), radius=6, padx=18, pady=9)
        if kind == "secondary":
            return Pill(parent, text, command or (lambda: None), font=f, fill=T["surface"], fg=T["accent"],
                        outline=mix(T["accent"], T["surface"], 0.35), hover=T["cream"], radius=6, padx=18, pady=9)
        return Pill(parent, text, command or (lambda: None), font=f, fill=parent.cget("bg"), fg=T["accent"],
                    hover=T["cream"], radius=6, padx=12, pady=9)

    def chip(self, parent, text, kind="chip_ok"):
        bg, fg = T[kind]
        return Pill(parent, text, None, font=self.sans(9, "bold"), fill=bg, fg=fg, radius=12, padx=10, pady=3)

    def filter_chip(self, parent, text, on, command):
        return Pill(parent, text, command, font=self.sans(9, "bold"), radius=16, padx=13, pady=6,
                    fill=T["primary"] if on else T["surface"], fg=T["on_primary"] if on else T["accent"],
                    outline=T["primary"] if on else mix(T["accent"], T["surface"], 0.4),
                    hover=T["primary"] if on else T["cream"])

    def card(self, parent, **kw):
        return tk.Frame(parent, bg=T["surface"], highlightthickness=1, highlightbackground=T["line"],
                        highlightcolor=T["line"], **kw)

    def entry(self, parent, var=None, width=26, readonly=False):
        return tk.Entry(parent, textvariable=var, width=width, relief="flat", bg=T["surface"], fg=T["ink"],
                        insertbackground=T["ink"], highlightthickness=1, highlightbackground=T["line"],
                        highlightcolor=T["accent"], font=self.sans(11), state="readonly" if readonly else "normal",
                        readonlybackground=T["cream"])

    def field(self, parent, label, widget_factory):
        box = tk.Frame(parent, bg=parent.cget("bg"))
        box.pack(fill="x", pady=(0, 10))
        tk.Label(box, text=label, bg=parent.cget("bg"), fg=T["muted"], font=self.sans(9, "bold"),
                 anchor="w").pack(fill="x", pady=(0, 3))
        w = widget_factory(box)
        w.pack(fill="x", ipady=5)
        return w

    def table(self, parent, cols, widths, rows, anchors=None, tags=None):
        wrap = self.card(parent)
        tv = ttk.Treeview(wrap, columns=[f"c{i}" for i in range(len(cols))], show="headings", selectmode="browse")
        for i, (c, w) in enumerate(zip(cols, widths)):
            a = (anchors or {}).get(i, "w")
            tv.heading(f"c{i}", text=c, anchor=a)
            tv.column(f"c{i}", width=w, anchor=a, stretch=(i == 0))
        sb = ttk.Scrollbar(wrap, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        tv.pack(side="left", fill="both", expand=True, padx=1, pady=1)
        tv.tag_configure("odd", background=T["zebra"])
        tv.tag_configure("even", background=T["surface"])
        for k in ("chip_ok", "chip_warn", "chip_hot", "chip_off"):
            tv.tag_configure(k, foreground=T[k][1])
        self.fill(tv, rows, tags)
        return wrap, tv

    @staticmethod
    def fill(tv, rows, tags=None):
        tv.delete(*tv.get_children())
        for i, r in enumerate(rows):
            t = ["odd" if i % 2 else "even"] + ([tags[i]] if tags and tags[i] else [])
            tv.insert("", "end", values=r, tags=t)

    # ===== Início
    def page_inicio(self, p):
        self.header(p, "Resumo do ateliê", "Tem Mimo Aqui Ateliê", "Pequenos detalhes, grandes afetos.")
        kp = tk.Frame(p, bg=T["bg"])
        kp.pack(fill="x")
        dados = [("❀", "40", "matérias-primas"), ("♡", "13", "produtos cadastrados"),
                 ("✦", "13", "preços calculados"), ("❒", brl("797.50"), "a receber de pedidos")]
        for i, (ic, val, lab) in enumerate(dados):
            kp.columnconfigure(i, weight=1, uniform="k")
            c = self.card(kp)
            c.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0))
            tk.Label(c, text=ic, bg=T["surface"], fg=T["gold"], font=(self.SYM, 14)).pack(anchor="w", padx=16, pady=(12, 0))
            tk.Label(c, text=val, bg=T["surface"], fg=T["primary"], font=self.serif(28, "bold")).pack(anchor="w", padx=16)
            tk.Label(c, text=lab, bg=T["surface"], fg=T["muted"], font=self.sans(9)).pack(anchor="w", padx=16, pady=(0, 12))

        row = tk.Frame(p, bg=T["bg"])
        row.pack(fill="both", expand=True, pady=(16, 0))
        row.columnconfigure(0, weight=3)
        row.columnconfigure(1, weight=2)
        row.rowconfigure(0, weight=1)
        left = self.card(row)
        left.grid(row=0, column=0, sticky="nsew")
        tk.Label(left, text="O que você quer fazer?", bg=T["surface"], fg=T["primary"],
                 font=self.serif(20, "bold")).pack(anchor="w", padx=18, pady=(14, 8))
        grid = tk.Frame(left, bg=T["surface"])
        grid.pack(fill="x", padx=18, pady=(0, 16))
        tiles = [("✚", "Cadastrar material", "mp"), ("❀", "Ver / atualizar materiais", "mp"),
                 ("♡", "Criar novo produto", "produtos"), ("✿", "Receitas e kits", "produtos"),
                 ("❖", "Embalagens", "embalagens"), ("✦", "Preços e lucro", "precos"),
                 ("❒", "Cadastrar pedido", "pedidos"), ("☺", "Cadastrar cliente", "clientes")]
        for i, (ic, txt, key) in enumerate(tiles):
            grid.columnconfigure(i % 2, weight=1, uniform="t")
            self.tile(grid, ic, txt, key).grid(row=i // 2, column=i % 2, sticky="ew", padx=4, pady=4)
        right = self.card(row)
        right.grid(row=0, column=1, sticky="nsew", padx=(16, 0))
        tk.Label(right, text="Próximas entregas", bg=T["surface"], fg=T["primary"],
                 font=self.serif(20, "bold")).pack(anchor="w", padx=18, pady=(14, 6))
        for num, cli, ent, etapa, *_ in PEDIDOS[:5]:
            r = tk.Frame(right, bg=T["surface"])
            r.pack(fill="x", padx=18, pady=5)
            col = tk.Frame(r, bg=T["surface"])
            col.pack(side="left")
            tk.Label(col, text=f"{num} · {cli}", bg=T["surface"], fg=T["ink"], font=self.sans(10, "bold")).pack(anchor="w")
            tk.Label(col, text=f"entrega em {ent}", bg=T["surface"], fg=T["muted"], font=self.sans(9)).pack(anchor="w")
            self.chip(r, etapa, ETAPA_CHIP[etapa]).pack(side="right")
            tk.Frame(right, bg=T["line"], height=1).pack(fill="x", padx=18)

    def tile(self, parent, icon, text, key):
        f = tk.Frame(parent, bg=T["cream"], cursor="hand2")
        ic = tk.Label(f, text=icon, bg=T["cream"], fg=T["accent"], font=(self.SYM, 14), width=2)
        ic.pack(side="left", padx=(10, 2), pady=12)
        lb = tk.Label(f, text=text, bg=T["cream"], fg=T["ink"], font=self.sans(10, "bold"), anchor="w")
        lb.pack(side="left", fill="x", expand=True)
        parts = (f, ic, lb)
        for w in parts:
            w.bind("<Button-1>", lambda e, k=key: self.show(k))
            w.bind("<Enter>", lambda e: [x.configure(bg=T["champagne"]) for x in parts])
            w.bind("<Leave>", lambda e: [x.configure(bg=T["cream"]) for x in parts])
        return f

    # ===== Matérias-primas
    def page_mp(self, p):
        self.header(p, "Custos", "Matérias-primas", "Preço do pacote ÷ itens no pacote = preço por unidade.",
                    action="✚  Nova matéria-prima")
        tools = tk.Frame(p, bg=T["bg"])
        tools.pack(fill="x", pady=(0, 10))
        self.q = tk.StringVar()
        self.unit = "todas"
        se = self.entry(tools, self.q, width=34)
        se.pack(side="left", ipady=5, padx=(0, 12))
        tk.Label(tools, text="Unidade:", bg=T["bg"], fg=T["muted"], font=self.sans(9, "bold")).pack(side="left", padx=(0, 6))
        chips = tk.Frame(tools, bg=T["bg"])
        chips.pack(side="left")

        def draw_chips():
            for w in chips.winfo_children():
                w.destroy()
            for u in ("todas", "un", "kg", "mL", "m"):
                self.filter_chip(chips, u, self.unit == u, lambda u=u: set_unit(u)).pack(side="left", padx=3)

        def set_unit(u):
            self.unit = u
            draw_chips()
            refresh()

        def rows():
            q = self.q.get().lower()
            return [m for m in MATERIAIS if q in m[0].lower() and (self.unit == "todas" or m[3] == self.unit)]

        def refresh(*_):
            r = rows()
            self.fill(tv, [(m[0], brl(m[1]), m[2], m[3], "R$ " + f"{Decimal(m[1]) / Decimal(m[2]):.4f}".replace(".", ","))
                           for m in r])

        split = tk.Frame(p, bg=T["bg"])
        split.pack(fill="both", expand=True)
        wrap, tv = self.table(split, ["Material", "Preço do pacote", "Itens", "Un.", "Preço por unidade"],
                              [330, 110, 60, 50, 120], [], anchors={1: "e", 2: "e", 3: "center", 4: "e"})
        wrap.pack(side="left", fill="both", expand=True)
        panel = self.card(split, width=300)
        panel.pack(side="left", fill="y", padx=(16, 0))
        panel.pack_propagate(False)
        tk.Label(panel, text="Detalhes", bg=T["surface"], fg=T["primary"], font=self.serif(20, "bold")).pack(anchor="w", padx=16, pady=(12, 8))
        form = tk.Frame(panel, bg=T["surface"])
        form.pack(fill="x", padx=16)
        v_nome, v_preco, v_qtd, v_un = (tk.StringVar() for _ in range(4))
        self.field(form, "Material", lambda b: self.entry(b, v_nome))
        self.field(form, "Preço do pacote (R$)", lambda b: self.entry(b, v_preco))
        self.field(form, "Itens no pacote", lambda b: self.entry(b, v_qtd))
        cb = self.field(form, "Unidade de medida", lambda b: ttk.Combobox(b, textvariable=v_un, values=["un", "kg", "g", "mL", "m"], state="readonly"))
        out = tk.StringVar()
        self.field(form, "Preço por unidade (automático)", lambda b: self.entry(b, out, readonly=True))

        def recalc(*_):
            a, b = dec(v_preco.get()), dec(v_qtd.get())
            out.set("R$ " + f"{a / b:.4f}".replace(".", ",") if a is not None and b else "—")

        v_preco.trace_add("write", recalc)
        v_qtd.trace_add("write", recalc)

        def pick(_e=None):
            sel = tv.selection()
            if not sel:
                return
            nome = tv.item(sel[0], "values")[0]
            m = next(x for x in MATERIAIS if x[0] == nome)
            v_nome.set(m[0]); v_preco.set(m[1]); v_qtd.set(m[2]); v_un.set(m[3])

        tv.bind("<<TreeviewSelect>>", pick)
        btns = tk.Frame(panel, bg=T["surface"])
        btns.pack(fill="x", padx=16, pady=(4, 12))
        self.button(btns, "Salvar", kind="primary").pack(side="left")
        self.button(btns, "Cancelar", kind="ghost").pack(side="left", padx=6)
        self.q.trace_add("write", refresh)
        draw_chips()
        refresh()
        first = tv.get_children()
        if first:
            tv.selection_set(first[0])

    # ===== Produtos e receitas
    def page_produtos(self, p):
        self.header(p, "Custos", "Produtos e receitas", "Escolha um produto para ver a receita e o preço sugerido.",
                    action="✚  Novo produto")
        split = tk.Frame(p, bg=T["bg"])
        split.pack(fill="both", expand=True)
        rows = [(n, t, "✓ Preço disponível" if s == "ok" else "▲ Receita pendente") for n, t, *_x, s in PRODUTOS]
        wrap, tv = self.table(split, ["Produto", "Tipo", "Situação"], [230, 90, 130], rows,
                              tags=["chip_ok" if r[2].startswith("✓") else "chip_hot" for r in rows])
        wrap.configure(width=470)
        wrap.pack(side="left", fill="y")
        wrap.pack_propagate(False)
        det = tk.Frame(split, bg=T["bg"])
        det.pack(side="left", fill="both", expand=True, padx=(16, 0))
        card = self.card(det)
        card.pack(fill="both", expand=True)
        top = tk.Frame(card, bg=T["surface"])
        top.pack(fill="x", padx=18, pady=(14, 6))
        tk.Label(top, text="Vela 40 mL – Baunilha", bg=T["surface"], fg=T["primary"], font=self.serif(22, "bold")).pack(side="left")
        self.chip(top, "Produto-base", "chip_off").pack(side="left", padx=10)
        rec = [(n, q.replace(".", ","), u, "R$ " + c.replace(".", ","), brl(Decimal(q) * Decimal(c)))
               for n, q, u, c in RECEITA_VELA40]
        w2, _tv = self.table(card, ["Componente", "Qtd.", "Un.", "Custo un.", "Custo"], [250, 60, 40, 80, 80], rec,
                             anchors={1: "e", 2: "center", 3: "e", 4: "e"})
        w2.pack(fill="both", expand=True, padx=18, pady=4)
        mat = sum(Decimal(q) * Decimal(c) for _, q, _, c in RECEITA_VELA40)
        emb, ind, luc = Decimal("0.80"), Decimal("0.20"), Decimal("0.23")
        preco = preco_sugerido(mat + emb, ind, luc)
        liquido = preco - mat - emb - preco * ind
        sumario = tk.Frame(card, bg=T["cream"])
        sumario.pack(fill="x", padx=18, pady=(8, 16))
        info = [("Materiais", brl(mat)), ("Embalagem", brl(emb)), ("Indiretos", f"{ind:.0%}"), ("Lucro", f"{luc:.0%}"),
                ("Lucro líquido", brl(liquido)), ("Margem real", f"{liquido / preco:.1%}".replace(".", ","))]
        for i, (k, v) in enumerate(info):
            sumario.columnconfigure(i, weight=1)
            b = tk.Frame(sumario, bg=T["cream"])
            b.grid(row=0, column=i, sticky="w", padx=10, pady=8)
            tk.Label(b, text=k, bg=T["cream"], fg=T["muted"], font=self.sans(8, "bold")).pack(anchor="w")
            tk.Label(b, text=v, bg=T["cream"], fg=T["ink"], font=self.sans(10, "bold")).pack(anchor="w")
        pr = tk.Frame(sumario, bg=T["primary"])
        pr.grid(row=1, column=0, columnspan=len(info), sticky="ew", padx=8, pady=(0, 8))
        tk.Label(pr, text="PREÇO SUGERIDO", bg=T["primary"], fg=T["on_primary"], font=self.sans(9, "bold")).pack(side="left", padx=14, pady=8)
        tk.Label(pr, text=brl(preco), bg=T["primary"], fg=T["on_primary"], font=self.serif(24, "bold")).pack(side="right", padx=14)

    # ===== Preços e lucro
    def page_precos(self, p):
        self.header(p, "Custos", "Preços e lucro", "Preço = materiais ÷ (1 − indiretos% − lucro%), arredondado para cima de R$ 0,50 em R$ 0,50.",
                    action="Exportar tabela")
        rows = []
        for n, t, mat, emb, ind, luc, s in PRODUTOS:
            if s != "ok":
                rows.append((n, t, "—", "—", "—", "—", "—", "—"))
                continue
            mat, emb, ind, luc = map(Decimal, (mat, emb, ind, luc))
            total = mat + emb
            pr = preco_sugerido(total, ind, luc)
            liq = pr - total - pr * ind
            rows.append((n, t, brl(total), f"{ind:.0%}", f"{luc:.0%}", brl(pr), brl(liq), f"{liq / pr:.1%}".replace(".", ",")))
        wrap, tv = self.table(p, ["Produto", "Tipo", "Materiais totais", "Indiretos", "Lucro", "Preço sugerido", "Lucro líquido", "Margem"],
                              [250, 100, 120, 80, 70, 120, 110, 80], rows,
                              anchors={2: "e", 3: "center", 4: "center", 5: "e", 6: "e", 7: "e"})
        wrap.pack(fill="both", expand=True)
        note = tk.Label(p, text="Valores ilustrativos, exceto a 1ª linha (conferida com a planilha: R$ 15,00 · lucro líquido R$ 3,60 · margem 24,0%).",
                        bg=T["bg"], fg=T["muted"], font=self.sans(9, slant="italic"), anchor="w")
        note.pack(fill="x", pady=(8, 0))

    # ===== Pedidos
    def page_pedidos(self, p):
        self.header(p, "Vendas", "Pedidos", "Acompanhe etapas, entregas e pagamentos.", action="✚  Novo pedido")
        tools = tk.Frame(p, bg=T["bg"])
        tools.pack(fill="x", pady=(0, 10))
        estado = {"f": "Todos"}
        chips = tk.Frame(tools, bg=T["bg"])
        chips.pack(side="left")
        rows_of = lambda f: [r for r in PEDIDOS if f == "Todos" or r[3] == f]

        def refresh():
            for w in chips.winfo_children():
                w.destroy()
            for f in ("Todos", "Aguardando", "Em produção", "Atrasado", "Entregue"):
                self.filter_chip(chips, f, estado["f"] == f, lambda f=f: (estado.update(f=f), refresh())).pack(side="left", padx=3)
            r = rows_of(estado["f"])
            self.fill(tv, [(n, c, e, et, brl(t), brl(rec), brl(Decimal(t) - Decimal(rec))) for n, c, e, et, t, rec in r],
                      [ETAPA_CHIP[x[3]] for x in r])

        wrap, tv = self.table(p, ["Nº", "Cliente", "Entrega", "Etapa", "Total", "Recebido", "A receber"],
                              [100, 210, 100, 110, 100, 100, 100], [], anchors={4: "e", 5: "e", 6: "e"})
        wrap.pack(fill="both", expand=True)
        refresh()

    # ===== Configurações
    def page_config(self, p):
        self.header(p, "Ajustes", "Configurações", "Aparência (claro ou escuro) e regras de preço.")
        row = tk.Frame(p, bg=T["bg"])
        row.pack(fill="x")
        for i, (key, th) in enumerate(THEMES.items()):
            row.columnconfigure(i, weight=1, uniform="th")
            on = th["nome"] == T["nome"]
            c = tk.Frame(row, bg=th["surface"], highlightthickness=2 if on else 1, cursor="hand2",
                         highlightbackground=T["primary"] if on else T["line"])
            c.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 10, 0))
            sw = tk.Frame(c, bg=th["surface"])
            sw.pack(anchor="w", padx=14, pady=(14, 6))
            for col in (th["primary"], th["accent"], th["gold"], th["cream"], th["bg"]):
                tk.Frame(sw, bg=col, width=26, height=26, highlightthickness=1, highlightbackground=th["line"]).pack(side="left", padx=2)
            tk.Label(c, text=th["nome"], bg=th["surface"], fg=th["primary"], font=self.serif(20, "bold")).pack(anchor="w", padx=14)
            tk.Label(c, text=th["desc"], bg=th["surface"], fg=th["muted"], font=self.sans(9)).pack(anchor="w", padx=14, pady=(0, 14))
            for w in [c, *c.winfo_children()]:
                w.bind("<Button-1>", lambda e, k=key: self.set_theme(k))
        regras = self.card(p)
        regras.pack(fill="x", pady=(16, 0))
        tk.Label(regras, text="Arredondamento de preço", bg=T["surface"], fg=T["primary"], font=self.serif(20, "bold")).pack(anchor="w", padx=18, pady=(14, 6))
        f = tk.Frame(regras, bg=T["surface"])
        f.pack(fill="x", padx=18, pady=(0, 14))
        self.field(f, "Arredondar para múltiplos de (R$)", lambda b: self.entry(b, tk.StringVar(value="0,50"), width=12))
        tk.Label(f, text="Indiretos e lucro são definidos por produto, em Preços e lucro.", bg=T["surface"], fg=T["muted"], font=self.sans(9)).pack(anchor="w")

    # ===== Guia de estilo
    def page_estilo(self, p):
        self.header(p, "Ajustes", "Guia de estilo", f"Tema atual: {T['nome']} — {T['desc']}. Use Ctrl+T para alternar entre claro e escuro.")
        cols = tk.Frame(p, bg=T["bg"])
        cols.pack(fill="both", expand=True)
        cols.columnconfigure(0, weight=1, uniform="c")
        cols.columnconfigure(1, weight=1, uniform="c")
        a = self.card(cols)
        a.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        b = self.card(cols)
        b.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        def title(parent, t):
            tk.Label(parent, text=t.upper(), bg=T["surface"], fg=T["gold"], font=self.sans(8, "bold")).pack(anchor="w", padx=18, pady=(14, 6))

        title(a, "Cores")
        sw = tk.Frame(a, bg=T["surface"])
        sw.pack(fill="x", padx=18)
        for i, k in enumerate(("bg", "surface", "cream", "champagne", "rose", "line", "ink", "muted", "primary", "accent", "gold", "sidebar_bg")):
            cell = tk.Frame(sw, bg=T["surface"])
            cell.grid(row=i // 4, column=i % 4, padx=(0, 10), pady=4, sticky="w")
            tk.Frame(cell, bg=T[k], width=58, height=32, highlightthickness=1, highlightbackground=T["line"]).pack(anchor="w")
            tk.Label(cell, text=k, bg=T["surface"], fg=T["ink"], font=self.sans(8, "bold")).pack(anchor="w")
            tk.Label(cell, text=T[k], bg=T["surface"], fg=T["muted"], font=self.sans(8)).pack(anchor="w")
        title(a, "Tipografia")
        tk.Label(a, text="Mimos que cuidam", bg=T["surface"], fg=T["primary"], font=self.serif(32, "bold")).pack(anchor="w", padx=18)
        tk.Label(a, text="Títulos em serifada (Cormorant Garamond no site)", bg=T["surface"], fg=T["accent"], font=self.serif(14, "bold", "italic")).pack(anchor="w", padx=18)
        tk.Label(a, text=f"Texto e tabelas em sem serifa (DM Sans no site)\nFontes em uso aqui: {self.SERIF} / {self.SANS}",
                 bg=T["surface"], fg=T["muted"], font=self.sans(10), justify="left").pack(anchor="w", padx=18, pady=(6, 14))

        title(b, "Botões")
        r = tk.Frame(b, bg=T["surface"])
        r.pack(anchor="w", padx=18)
        self.button(r, "Primário").pack(side="left", padx=(0, 8))
        self.button(r, "Secundário", kind="secondary").pack(side="left", padx=(0, 8))
        self.button(r, "Texto", kind="ghost").pack(side="left")
        title(b, "Campos")
        f = tk.Frame(b, bg=T["surface"])
        f.pack(fill="x", padx=18)
        self.field(f, "Campo de texto", lambda x: self.entry(x, tk.StringVar(value="Vela 40 mL – Baunilha")))
        self.field(f, "Lista", lambda x: ttk.Combobox(x, values=["un", "kg", "mL", "m"], state="readonly"))
        title(b, "Etiquetas e filtros")
        r = tk.Frame(b, bg=T["surface"])
        r.pack(anchor="w", padx=18, pady=(0, 6))
        for t, k in (("Entregue", "chip_ok"), ("Em produção", "chip_warn"), ("Atrasado", "chip_hot"), ("Cancelado", "chip_off")):
            self.chip(r, t, k).pack(side="left", padx=(0, 6))
        r = tk.Frame(b, bg=T["surface"])
        r.pack(anchor="w", padx=18, pady=(0, 10))
        self.filter_chip(r, "Selecionado", True, lambda: None).pack(side="left", padx=(0, 6))
        self.filter_chip(r, "Normal", False, lambda: None).pack(side="left")
        title(b, "Aviso")
        al = tk.Frame(b, bg=T["chip_warn"][0])
        al.pack(fill="x", padx=18, pady=(0, 16))
        tk.Label(al, text="▲  Receita pendente: informe os componentes para calcular o preço.", bg=T["chip_warn"][0],
                 fg=T["chip_warn"][1], font=self.sans(10, "bold"), wraplength=380, justify="left").pack(anchor="w", padx=12, pady=10)

    # ===== genérica (telas ainda sem protótipo)
    def page_vazia(self, p):
        desc = {"embalagens": "Saquinhos, caixas e adesivos vendidos junto com cada produto (aba Apresentações da planilha).",
                "clientes": "Cadastro de clientes: contato, endereço opcional e origem (aba Clientes).",
                "guia": "Passo a passo para cadastrar materiais, criar produtos e conferir preços."}
        self.header(p, "Em breve", TITULOS[self.page])
        c = self.card(p)
        c.pack(fill="both", expand=True)
        tk.Label(c, text="✿", bg=T["surface"], fg=T["gold"], font=(self.SYM, 40)).pack(pady=(70, 6))
        tk.Label(c, text="Esta tela ainda não tem protótipo", bg=T["surface"], fg=T["primary"], font=self.serif(24, "bold")).pack()
        tk.Label(c, text=desc.get(self.page, ""), bg=T["surface"], fg=T["muted"], font=self.sans(10), wraplength=480).pack(pady=(6, 16))
        self.button(c, "Voltar ao início", lambda: self.show("inicio"), "secondary").pack()


if __name__ == "__main__":
    App().mainloop()
