"""Janela principal: menu lateral, barra de status, tema claro/escuro (Ctrl+T)."""
import time
import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont

from . import entrada, theme
from .kit import Kit, Pill
from .pagina_materia_prima import PaginaMateriaPrima
from .pagina_produto import PaginaProduto
from .theme import T, THEMES

ASSETS = Path(__file__).parent / "assets"

NAV = [  # (grupo, [(chave, ícone, rótulo)])  — glifos de texto: emoji colorido pode derrubar o Tk 8.6
    (None, [("inicio", "✿", "Início")]),
    ("Custos", [("mp", "❀", "Matérias-primas"), ("produtos", "♡", "Produtos e receitas"),
                ("precos", "✦", "Preços e lucro")]),
    ("Vendas", [("pedidos", "❒", "Pedidos"), ("clientes", "☺", "Clientes")]),
]
DISPONIVEIS = {"inicio", "mp", "produtos"}
TITULOS = {k: r for _, items in NAV for k, _, r in items}
LARGURA_MENU = 272


class App(tk.Tk):
    def __init__(self, materias, produtos=None, aquecer=False):
        """`aquecer=True` cria as outras telas logo depois de abrir (ver `_aquecer`); o app real liga isso."""
        entrada.ajustar()   # antes da 1ª janela: sem isso cada widget custa ~200 ms com o ibus (ver ui/entrada.py)
        super().__init__()
        self.materias = materias
        self.produtos = produtos
        self._aquecer_telas = aquecer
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
    # Cada widget do Tk é uma janela do servidor gráfico e custa dezenas de milissegundos para ser
    # criada/mapeada (em alguns servidores, ~60 ms). Por isso: a casca (menu + barra de status) é criada
    # UMA vez por tema, e cada tela é criada na primeira visita e depois só escondida/mostrada.
    def rebuild(self):
        """Constrói tudo do zero (início e troca de tema). Telas em cache são descartadas."""
        if self.shell is not None:
            self.shell.destroy()
        self.paginas = {}        # chave -> (frame, objeto da tela | None, fica_em_cache)
        self.frame_atual = None
        self._itens = {}
        self.configure(bg=T["bg"])
        self.kit.apply_ttk()
        k = self.kit
        self.shell = tk.Frame(self, bg=T["bg"])
        self.shell.pack(fill="both", expand=True)
        self.side = tk.Frame(self.shell, bg=T["sidebar_bg"], width=LARGURA_MENU)
        self.side.pack(side="left", fill="y")
        self.side.pack_propagate(False)
        tk.Frame(self.shell, bg=T["line"], width=1).pack(side="left", fill="y")
        self.main = tk.Frame(self.shell, bg=T["bg"])
        self.main.pack(side="left", fill="both", expand=True)
        self._sidebar()
        status = tk.Frame(self.main, bg=T["cream"], height=28)
        status.pack(side="bottom", fill="x")
        self.lbl_msg = tk.Label(status, text="  " + self._msg, bg=T["cream"], fg=T["muted"], font=k.sans(9))
        self.lbl_msg.pack(side="left", pady=4)
        tk.Label(status, text=f"Tema: {T['nome']} (Ctrl+T)  ·  Ctrl+N novo · Ctrl+S salvar · Ctrl+F buscar  ",
                 bg=T["cream"], fg=T["muted"], font=k.sans(9)).pack(side="right", pady=4)
        self.body = tk.Frame(self.main, bg=T["bg"])
        self.body.pack(fill="both", expand=True, padx=30, pady=(24, 14))
        self.show(self.pagina)
        if self._aquecer_telas:
            self._agendar_aquecimento()

    def _agendar_aquecimento(self):
        """Só prepara as outras telas depois que a primeira terminou de ser desenhada.

        Se começasse antes, o trabalho extra entraria na frente do desenho da primeira tela e a
        atrasaria. Detectamos "terminou de desenhar" por um período sem eventos de exposição.
        """
        self._ultimo_desenho = time.monotonic()
        inicio = self._ultimo_desenho

        def desenhou(_e):
            self._ultimo_desenho = time.monotonic()
        id_ = self.bind("<Expose>", desenhou, add="+")

        def verificar():
            parado = time.monotonic() - self._ultimo_desenho
            if parado >= 0.8 or time.monotonic() - inicio > 30:
                try:
                    self.unbind("<Expose>", id_)
                except tk.TclError:
                    return
                self._aquecer()
            else:
                self.after(300, verificar)
        self.after(500, verificar)

    def _aquecer(self):
        """Prepara UMA tela que ainda não foi visitada, fora da área visível, e agenda a próxima.

        Criar widgets é barato; o caro é mapear cada um na primeira exibição (~50 ms por widget em
        alguns servidores gráficos). Pagamos isso aqui, enquanto o usuário ainda olha a primeira tela:
        o primeiro clique em cada item do menu fica instantâneo, como os seguintes. Uma tela por vez,
        com pausa entre elas, para a janela continuar respondendo.
        """
        try:
            falta = [c for c in ("produtos", "inicio")
                     if c not in self.paginas and not (c == "produtos" and self.produtos is None)]
            if not falta:
                return
            chave = falta[0]
            largura, altura = max(self.body.winfo_width(), 400), max(self.body.winfo_height(), 300)
            frame = tk.Frame(self.body, bg=T["bg"])
            objeto, cache = self._criar_pagina(chave, frame)
            self.paginas[chave] = (frame, objeto, cache)
            frame.place(x=-largura - 100, y=0, width=largura, height=altura)   # fora da vista
            self.update_idletasks()
            frame.place_forget()
            if self.atual is not None and hasattr(self.atual, "registrar_atalhos"):
                self.atual.registrar_atalhos()   # criar a outra tela sobrescreveu os atalhos
            if len(falta) > 1:
                self.after(400, self._aquecer)
        except tk.TclError:
            pass  # a janela foi fechada durante a preparação

    def _criar_pagina(self, chave, frame):
        """Devolve (objeto_da_tela | None, fica_em_cache)."""
        if chave == "mp":
            return PaginaMateriaPrima(self, frame), True
        if chave == "produtos" and self.produtos is not None:
            return PaginaProduto(self, frame), True
        if chave == "inicio":
            return _Inicio(self, frame), True
        self._em_breve(frame, chave)
        return None, False        # "em breve": sem dados, recriada a cada visita (poucos widgets)

    def show(self, chave):
        if self.frame_atual is not None:
            self.frame_atual.pack_forget()
            anterior = self.paginas.get(self.pagina)
            if anterior is not None and not anterior[2]:
                anterior[0].destroy()
                del self.paginas[self.pagina]
        self.pagina = chave
        self.atalhos.clear()
        self.lbl_msg.configure(text="  " + self._msg, fg=T["muted"])
        self._marcar_menu()
        pagina = self.paginas.get(chave)
        nova = pagina is None
        if nova:
            frame = tk.Frame(self.body, bg=T["bg"])
            objeto, cache = self._criar_pagina(chave, frame)
            pagina = self.paginas[chave] = (frame, objeto, cache)
        frame, objeto, _ = pagina
        frame.pack(fill="both", expand=True)
        self.frame_atual, self.atual = frame, objeto
        if not nova and objeto is not None:
            objeto.ativar()

    def aviso(self, texto, tipo="ok"):
        self._msg = texto
        if self.lbl_msg.winfo_exists():
            self.lbl_msg.configure(text="  " + texto, fg=T["chip_ok"][1] if tipo == "ok" else T["chip_hot"][1])

    def ir(self, chave):
        if chave == self.pagina and self.frame_atual is not None:
            return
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
        partes = (("Tem ", T["primary"], "roman"), ("Mimo", T["accent"], "italic"), (" Aqui", T["primary"], "roman"))
        # o nome inteiro tem que caber ao lado do logo, com qualquer fonte: reduz o tamanho até caber
        disponivel = LARGURA_MENU - 2 * 18 - (self.logo.width() + 10 if self.logo else 0) - 14
        tamanho = 19
        while tamanho > 11 and sum(tkfont.Font(font=k.serif(tamanho, "bold", sl)).measure(t) for t, _, sl in partes) > disponivel:
            tamanho -= 1
        for txt, cor, slant in partes:
            tk.Label(line, text=txt, bg=T["sidebar_bg"], fg=cor, font=k.serif(tamanho, "bold", slant), pady=0).pack(side="left")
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
        row = tk.Frame(parent, cursor="hand2")
        row.pack(fill="x", pady=1)
        barra = tk.Frame(row, width=3)
        barra.pack(side="left", fill="y")
        ic = tk.Label(row, text=icone, font=(k.SYM, 12), width=2)
        ic.pack(side="left", padx=(15, 4), pady=7)
        lb = tk.Label(row, text=rotulo, anchor="w")
        lb.pack(side="left", fill="x", expand=True)
        breve = None
        if chave not in DISPONIVEIS:
            breve = tk.Label(row, text="em breve", font=k.sans(8))
            breve.pack(side="right", padx=10)
        partes = [w for w in (row, barra, ic, lb, breve) if w is not None]
        self._itens[chave] = dict(barra=barra, ic=ic, lb=lb, breve=breve, partes=partes, pronto=chave in DISPONIVEIS)
        for w in partes:
            w.bind("<Button-1>", lambda e, c=chave: self.ir(c))
            w.bind("<Enter>", lambda e, c=chave: self._pintar(c, True))
            w.bind("<Leave>", lambda e, c=chave: self._pintar(c))
        self._pintar(chave)

    def _pintar(self, chave, hover=False):
        """Aplica as cores do item (ativo / hover / normal) sem criar widgets."""
        k, it = self.kit, self._itens[chave]
        ativo = chave == self.pagina
        bg = T["nav_active"] if ativo else (T["cream"] if hover else T["sidebar_bg"])
        for w in it["partes"]:
            w.configure(bg=bg)
        it["barra"].configure(bg=T["gold"] if ativo else bg)
        it["ic"].configure(fg=T["accent"] if it["pronto"] else T["muted"])
        it["lb"].configure(fg=T["accent"] if ativo else (T["ink"] if it["pronto"] else T["muted"]),
                           font=k.sans(10, "bold" if ativo else "normal"))
        if it["breve"] is not None:
            it["breve"].configure(fg=T["muted"])

    def _marcar_menu(self):
        for chave in self._itens:
            self._pintar(chave)

    # ----- telas simples
    def _em_breve(self, p, chave):
        k = self.kit
        k.header(p, "Em breve", TITULOS[chave])
        c = k.card(p)
        c.pack(fill="both", expand=True)
        tk.Label(c, text="✿", bg=T["surface"], fg=T["gold"], font=(k.SYM, 40)).pack(pady=(70, 6))
        tk.Label(c, text="Esta tela ainda será construída", bg=T["surface"], fg=T["primary"], font=k.serif(24, "bold")).pack()
        k.button(c, "Ir para matérias-primas", lambda: self.ir("mp"), "secondary").pack(pady=16)


class _Inicio:
    """Tela inicial: um resumo simples. Fica em cache; `ativar` atualiza o número."""

    def __init__(self, app, p):
        self.app = app
        k = app.kit
        k.header(p, "Resumo do ateliê", "Tem Mimo Aqui Ateliê", "Pequenos detalhes, grandes afetos.")
        c = k.card(p)
        c.pack(fill="x")
        tk.Label(c, text="❀", bg=T["surface"], fg=T["gold"], font=(k.SYM, 14)).pack(anchor="w", padx=16, pady=(12, 0))
        self.numero = tk.Label(c, text="", bg=T["surface"], fg=T["primary"], font=k.serif(28, "bold"))
        self.numero.pack(anchor="w", padx=16)
        tk.Label(c, text="matérias-primas ativas", bg=T["surface"], fg=T["muted"], font=k.sans(9)).pack(anchor="w", padx=16)
        k.button(c, "Ver matérias-primas", lambda: app.ir("mp"), "primary").pack(anchor="w", padx=16, pady=14)
        self.ativar()

    def registrar_atalhos(self):
        pass

    def ativar(self):
        self.numero.configure(text=str(len(self.app.materias.listar())))
