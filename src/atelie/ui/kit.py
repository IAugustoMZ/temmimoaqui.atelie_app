"""Componentes visuais reutilizáveis (botões, chips, cartões, campos, tabelas)."""
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from .theme import T, mix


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
        self.create_text(w / 2, h / 2, text=text, fill=fg, font=font)
        if command:
            self.bind("<Button-1>", lambda e: command())
            self.bind("<Enter>", lambda e: self.itemconfigure(self._shape, fill=self._hover))
            self.bind("<Leave>", lambda e: self.itemconfigure(self._shape, fill=self._fill))


class Kit:
    def __init__(self, root: tk.Tk):
        fam = set(tkfont.families())
        pick = lambda opts: next((o for o in opts if o in fam), opts[-1])
        self.SERIF = pick(["Cormorant Garamond", "Georgia", "Noto Serif", "DejaVu Serif"])
        self.SANS = pick(["DM Sans", "Noto Sans", "Liberation Sans", "DejaVu Sans"])
        self.SYM = pick(["DejaVu Sans", self.SANS])
        self.style = ttk.Style(root)
        self.style.theme_use("clam")
        self.root = root

    def sans(self, size=10, weight="normal", slant="roman"):
        return (self.SANS, size, weight, slant) if slant != "roman" else (self.SANS, size, weight)

    def serif(self, size=14, weight="normal", slant="roman"):
        return (self.SERIF, size, weight, slant) if slant != "roman" else (self.SERIF, size, weight)

    def apply_ttk(self):
        s = self.style
        s.configure(".", background=T["bg"], foreground=T["ink"], font=self.sans(10))
        s.configure("Treeview", background=T["surface"], fieldbackground=T["surface"], foreground=T["ink"],
                    rowheight=32, borderwidth=0, font=self.sans(10))
        s.configure("Treeview.Heading", background=T["cream"], foreground=T["accent"], relief="flat",
                    font=self.sans(9, "bold"), padding=(8, 7), borderwidth=0)
        s.map("Treeview.Heading", background=[("active", T["champagne"])])
        s.map("Treeview", background=[("selected", T["select"])], foreground=[("selected", T["ink"])])
        s.configure("Vertical.TScrollbar", background=T["line"], troughcolor=T["surface"],
                    bordercolor=T["surface"], arrowcolor=T["muted"], lightcolor=T["line"],
                    darkcolor=T["line"], gripcount=0)
        s.configure("TCombobox", fieldbackground=T["surface"], background=T["cream"], foreground=T["ink"],
                    arrowcolor=T["accent"], bordercolor=T["line"], lightcolor=T["line"], darkcolor=T["line"],
                    padding=6, selectbackground=T["surface"], selectforeground=T["ink"])
        s.map("TCombobox", fieldbackground=[("readonly", T["surface"])], bordercolor=[("focus", T["accent"])])
        s.configure("Campo.TCombobox", padding=3)   # mesma altura dos campos de texto (k.entry, ipady=3)
        for k, v in (("background", T["surface"]), ("foreground", T["ink"]),
                     ("selectBackground", T["select"]), ("selectForeground", T["ink"])):
            self.root.option_add(f"*TCombobox*Listbox.{k}", v)
        self.root.option_add("*TCombobox*Listbox.font", self.sans(10))

    # ----- blocos
    def header(self, parent, eyebrow, title, subtitle="", action=None, on_action=None):
        top = tk.Frame(parent, bg=T["bg"])
        top.pack(fill="x", pady=(0, 16))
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
            self.button(top, action, on_action, "primary").pack(side="right", anchor="s", pady=4)

    def button(self, parent, text, command=None, kind="primary"):
        f = self.sans(10, "bold")
        cmd = command or (lambda: None)
        if kind == "primary":
            return Pill(parent, text, cmd, font=f, fill=T["primary"], fg=T["on_primary"],
                        hover=mix(T["primary"], T["ink"], 0.18), radius=6, padx=18, pady=9)
        if kind == "secondary":
            return Pill(parent, text, cmd, font=f, fill=T["surface"], fg=T["accent"],
                        outline=mix(T["accent"], T["surface"], 0.35), hover=T["cream"], radius=6, padx=14, pady=9)
        return Pill(parent, text, cmd, font=f, fill=parent.cget("bg"), fg=T["accent"],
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
                        readonlybackground=T["cream"], disabledforeground=T["muted"])

    def field(self, parent, label, factory):
        """Rótulo + campo + linha de erro. Devolve (campo, rótulo_de_erro)."""
        bg = parent.cget("bg")
        box = tk.Frame(parent, bg=bg)
        box.pack(fill="x", pady=(0, 4))
        tk.Label(box, text=label, bg=bg, fg=T["muted"], font=self.sans(9, "bold"), anchor="w").pack(fill="x", pady=(0, 2))
        w = factory(box)
        w.pack(fill="x", ipady=3)
        err = tk.Label(box, text="", bg=bg, fg=T["chip_hot"][1], font=self.sans(9), anchor="w",
                       justify="left", wraplength=300)  # só aparece (pack) quando há erro
        return w, err

    def table(self, parent, cols, widths, anchors=None):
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
        tv.tag_configure("inativa", foreground=T["muted"])
        return wrap, tv
