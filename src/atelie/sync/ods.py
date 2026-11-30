"""Leitura e gravação da aba `MatériasPrimas` de uma planilha OpenDocument (.ods).

O .ods é o formato que o Google Sheets baixa ("Arquivo > Fazer download > OpenDocument").
A planilha do ateliê tem ~20 abas, fórmulas e formulário; por isso a gravação é *cirúrgica*:
só o texto das linhas pedidas da aba `MatériasPrimas` muda; todo o resto do arquivo é copiado
byte a byte. Nunca reordenamos nem apagamos linhas (as outras abas referenciam esta por
`VLOOKUP` e, em alguns pontos, por célula). A coluna E (preço por unidade) é fórmula e é mantida.

Layout: linha 2 = cabeçalho; dados a partir da linha 3; A material, B preço, C itens no pacote,
D unidade, E preço por unidade (fórmula), F link da compra.
"""
import os
import re
import tempfile
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from ..domain.errors import ErroDePlanilha

ABA = "MatériasPrimas"
PRIMEIRA_LINHA, ULTIMA_LINHA = 3, 986  # A3:A986 é o intervalo que as outras abas consultam

_NS = {"table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
       "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
       "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
       "xlink": "http://www.w3.org/1999/xlink"}
T, O, X = "{%s}" % _NS["table"], "{%s}" % _NS["office"], "{%s}" % _NS["text"]
XLINK = "{%s}" % _NS["xlink"]


@dataclass(frozen=True)
class LinhaPlanilha:
    """Valores brutos de uma linha (número => Decimal; texto => str; vazio => None)."""
    linha: int
    nome: object
    preco: object
    qtd: object
    unidade: object
    link: object

    @property
    def vazia(self) -> bool:
        return all(v in (None, "") for v in (self.nome, self.preco, self.qtd, self.unidade, self.link))


@dataclass(frozen=True)
class Gravacao:
    """O que escrever numa linha (já validado/normalizado)."""
    nome: str
    preco_centavos: int
    qtd_milesimos: int
    unidade: str
    link: str | None


@dataclass(frozen=True)
class Planilha:
    linhas: tuple[LinhaPlanilha, ...]  # só as linhas com algum conteúdo
    livres: tuple[int, ...]            # linhas vazias já preparadas (com a fórmula da coluna E)


# --------------------------------------------------------------------------- leitura
def _chave_aba(nome: str) -> str:
    base = unicodedata.normalize("NFKD", nome)
    return "".join(c for c in base if not unicodedata.combining(c)).casefold()


def _ler_conteudo(caminho: Path) -> str:
    try:
        with zipfile.ZipFile(caminho) as z:
            return z.read("content.xml").decode("utf-8")
    except (zipfile.BadZipFile, KeyError, OSError) as e:
        raise ErroDePlanilha(f"Não consegui abrir “{caminho}” como planilha .ods: {e}") from e


def _texto(el) -> str:
    """Texto visível de um parágrafo (`text:p`), tratando espaços/tabs/quebras do ODF."""
    partes = [el.text or ""]
    for f in el:
        tag = f.tag
        if tag == X + "s":
            partes.append(" " * int(f.get(X + "c", "1")))
        elif tag == X + "tab":
            partes.append("\t")
        elif tag == X + "line-break":
            partes.append("\n")
        else:
            partes.append(_texto(f))
        partes.append(f.tail or "")
    return "".join(partes)


def _valor_celula(cel):
    tipo = cel.get(O + "value-type")
    if tipo in ("float", "percentage", "currency"):
        return Decimal(cel.get(O + "value"))
    ps = [_texto(p) for p in cel.findall(X + "p")]
    texto = "\n".join(ps).strip()
    return texto or None


def _link_celula(cel):
    for a in cel.iter(X + "a"):
        href = a.get(XLINK + "href")
        if href:
            return href.strip()
    return _valor_celula(cel)


def _achar_aba(raiz):
    for t in raiz.iter(T + "table"):
        if _chave_aba(t.get(T + "name", "")) == _chave_aba(ABA):
            return t
    raise ErroDePlanilha(f"A planilha não tem a aba “{ABA}”. Confira se é a planilha de custos do ateliê.")


def _interpretar(xml: str) -> Planilha:
    try:
        raiz = ET.fromstring(xml)
    except ET.ParseError as e:
        raise ErroDePlanilha(f"O conteúdo da planilha está corrompido: {e}") from e
    aba = _achar_aba(raiz)
    linhas, livres, n = [], [], 0
    for row in aba.iter(T + "table-row"):
        rep = int(row.get(T + "number-rows-repeated", "1"))
        primeira, n = n + 1, n + rep
        if n < PRIMEIRA_LINHA:
            continue
        if primeira > ULTIMA_LINHA:
            break
        cols, col = {}, 0
        for cel in row:
            if cel.tag not in (T + "table-cell", T + "covered-table-cell"):
                continue
            r = int(cel.get(T + "number-columns-repeated", "1"))
            for c in range(col + 1, min(col + r, 6) + 1):
                cols[c] = cel
            col += r
            if col >= 6:
                break
        for ln in range(max(primeira, PRIMEIRA_LINHA), min(n, ULTIMA_LINHA) + 1):
            def v(c, f=_valor_celula):
                return f(cols[c]) if c in cols else None
            linha = LinhaPlanilha(ln, v(1), v(2), v(3), v(4), v(6, _link_celula))
            if not linha.vazia:
                linhas.append(linha)
            elif 5 in cols and cols[5].get(T + "formula"):
                livres.append(ln)
    return Planilha(tuple(linhas), tuple(livres))


def ler(caminho) -> Planilha:
    return _interpretar(_ler_conteudo(Path(caminho)))


def ler_aba(caminho, nome_aba: str, ate_linha: int = 400, ate_col: int = 10) -> list[list[object]]:
    """Valores de uma aba qualquer, SOMENTE leitura: lista de linhas (a linha 1 é o índice 0).

    Célula numérica/percentual/moeda => Decimal; texto => str; vazia => None. Fórmulas valem pelo
    resultado guardado no arquivo. As repetições do ODS (`number-*-repeated`) são expandidas até os limites.
    """
    try:
        raiz = ET.fromstring(_ler_conteudo(Path(caminho)))
    except ET.ParseError as e:
        raise ErroDePlanilha(f"O conteúdo da planilha está corrompido: {e}") from e
    aba = next((t for t in raiz.iter(T + "table") if _chave_aba(t.get(T + "name", "")) == _chave_aba(nome_aba)), None)
    if aba is None:
        raise ErroDePlanilha(f"A planilha não tem a aba “{nome_aba}”. Confira se é a planilha de custos do ateliê.")
    linhas: list[list[object]] = []
    for row in aba.iter(T + "table-row"):
        rep = int(row.get(T + "number-rows-repeated", "1"))
        valores: list[object] = []
        for cel in row:
            if cel.tag not in (T + "table-cell", T + "covered-table-cell"):
                continue
            r = int(cel.get(T + "number-columns-repeated", "1"))
            v = _valor_celula(cel)
            valores.extend([v] * min(r, ate_col - len(valores)))
            if len(valores) >= ate_col:
                break
        valores += [None] * (ate_col - len(valores))
        for _ in range(min(rep, ate_linha - len(linhas))):
            linhas.append(list(valores))
        if len(linhas) >= ate_linha:
            break
    return linhas


# --------------------------------------------------------------------------- gravação
_ABRE_LINHA = r"<table:table-row(?=[\s>/])"
_RE_LINHA = re.compile(_ABRE_LINHA + r"[^>]*?(?:/>|>.*?</table:table-row>)", re.S)
_RE_CELULA = re.compile(r"<table:(?:covered-)?table-cell(?=[\s>/])[^>]*?(?:/>|>.*?</table:(?:covered-)?table-cell>)", re.S)
_RE_ESTILO = re.compile(r'table:style-name="([^"]*)"')
_RE_FORMULA = re.compile(r'table:formula="([^"]*)"')
_RE_REPETE_COL = re.compile(r'\s+table:number-columns-repeated="(\d+)"')
_RE_REPETE_LIN = re.compile(r'\s+table:number-rows-repeated="(\d+)"')


@dataclass(frozen=True)
class _Ctx:
    """Estilos aprendidos da própria aba e namespaces que o arquivo declara."""
    est_vazio: str
    est_link: str
    xlink: bool
    calcext: bool

    def tipo(self, t: str) -> str:
        return f' office:value-type="{t}"' + (f' calcext:value-type="{t}"' if self.calcext else "")


def _dec(d: Decimal) -> str:
    return format(d.normalize(), "f")


def _estilo(token: str) -> str:
    m = _RE_ESTILO.search(token)
    return f' table:style-name="{m.group(1)}"' if m else ""


def _cel_texto(token: str, texto: str | None, ctx: _Ctx) -> str:
    if not texto:
        return f"<table:table-cell{_estilo(token)}/>"
    return f"<table:table-cell{_estilo(token)}{ctx.tipo('string')}><text:p>{escape(texto)}</text:p></table:table-cell>"


def _cel_numero(token: str, valor: Decimal, exibido: str, ctx: _Ctx) -> str:
    cx = ' calcext:value-type="float"' if ctx.calcext else ""
    return (f'<table:table-cell{_estilo(token)} office:value-type="float" office:value="{_dec(valor)}"{cx}>'
            f"<text:p>{escape(exibido)}</text:p></table:table-cell>")


def _cel_link(token: str, url: str | None, ctx: _Ctx) -> str:
    if not url:
        return f'<table:table-cell table:style-name="{ctx.est_vazio}"/>' if ctx.est_vazio else "<table:table-cell/>"
    est = f' table:style-name="{ctx.est_link}"' if ctx.est_link else _estilo(token)
    if not ctx.xlink:
        return f"<table:table-cell{est}{ctx.tipo('string')}><text:p>{escape(url)}</text:p></table:table-cell>"
    return (f"<table:table-cell{est}{ctx.tipo('string')}><text:p>"
            f'<text:a xlink:href={quoteattr(url)} xlink:type="simple">{escape(url)}</text:a></text:p></table:table-cell>')


def _cel_preco_unitario(token: str, linha: int, g: Gravacao, ctx: _Ctx) -> str:
    m = _RE_FORMULA.search(token)
    formula = m.group(1) if m else (
        f"of:=IF(OR([.A{linha}]=&quot;&quot;;[.B{linha}]=&quot;&quot;;[.C{linha}]=&quot;&quot;;[.C{linha}]=0);"
        f"&quot;&quot;;[.B{linha}]/[.C{linha}])")
    valor = (Decimal(g.preco_centavos) / 100) / (Decimal(g.qtd_milesimos) / 1000)
    exibido = f"R$ {valor.quantize(Decimal('0.0001'))}"
    cx = ' calcext:value-type="float"' if ctx.calcext else ""
    return (f'<table:table-cell{_estilo(token)} table:formula="{formula}" office:value-type="float" '
            f'office:value="{_dec(valor)}"{cx}><text:p>{exibido}</text:p></table:table-cell>')


def _expandir(cel_tokens: list[str], ate: int):
    """Separa as `ate` primeiras colunas (uma célula por coluna) do restante da linha."""
    unicas, resto, col = [], [], 0
    for tok in cel_tokens:
        m = _RE_REPETE_COL.search(tok.split(">", 1)[0])
        rep = int(m.group(1)) if m else 1
        base = _RE_REPETE_COL.sub("", tok, count=1) if m else tok
        falta = ate - col
        if falta <= 0:
            resto.append(tok)
        elif rep <= falta:
            unicas.extend([base] * rep)
        else:
            unicas.extend([base] * falta)
            sobra = rep - falta
            resto.append(re.sub(r"<table:((?:covered-)?table-cell)", rf'<table:\1 table:number-columns-repeated="{sobra}"',
                                base, count=1) if sobra > 1 else base)
        col += rep
    return unicas, resto


def _editar_linha(xml_linha: str, numero: int, g: Gravacao, ctx: _Ctx) -> str:
    abre, _, corpo = xml_linha.partition(">")
    if abre.endswith("/"):
        raise ErroDePlanilha(f"Linha {numero} da planilha tem formato inesperado; nada foi alterado.")
    abre = _RE_REPETE_LIN.sub("", abre)
    corpo = corpo[: corpo.rindex("</table:table-row>")]
    tokens = _RE_CELULA.findall(corpo)
    if "".join(tokens) != corpo:
        raise ErroDePlanilha(f"Linha {numero} da planilha tem formato inesperado; nada foi alterado.")
    cels, resto = _expandir(tokens, 6)
    if len(cels) < 6 or any(c.startswith("<table:covered") for c in cels):
        raise ErroDePlanilha(f"Linha {numero} da planilha tem células mescladas; nada foi alterado.")
    r = Decimal(g.preco_centavos) / 100
    q = Decimal(g.qtd_milesimos) / 1000
    novas = [
        _cel_texto(cels[0], g.nome, ctx),
        _cel_numero(cels[1], r, f"R$ {r:.2f}", ctx),
        _cel_numero(cels[2], q, _dec(q), ctx),
        _cel_texto(cels[3], g.unidade, ctx),
        _cel_preco_unitario(cels[4], numero, g, ctx),
        _cel_link(cels[5], g.link, ctx),
    ]
    return abre + ">" + "".join(novas) + "".join(resto) + "</table:table-row>"


def _estilos_link(xml_aba: str) -> tuple[str, str]:
    """Estilo (da coluna F) de célula sem link e com link, aprendidos das linhas existentes."""
    vazio = link = ""
    for m in _RE_LINHA.finditer(xml_aba):
        toks = _RE_CELULA.findall(m.group(0))
        cels, _ = _expandir(toks, 6)
        if len(cels) < 6:
            continue
        est = _RE_ESTILO.search(cels[5])
        est = est.group(1) if est else ""
        if "<text:a " in cels[5]:
            link = link or est
        elif cels[5].endswith("/>") and not vazio:
            vazio = est
        if vazio and link:
            break
    return vazio, link


def _editar_conteudo(xml: str, gravacoes: dict[int, Gravacao]) -> str:
    ini = fim = None
    for m in re.finditer(r'<table:table\s[^>]*table:name="([^"]*)"[^>]*>', xml):
        if _chave_aba(m.group(1)) == _chave_aba(ABA):
            ini = m.end()
            fim = xml.index("</table:table>", ini)
            break
    if ini is None:
        raise ErroDePlanilha(f"A planilha não tem a aba “{ABA}”.")
    aba = xml[ini:fim]
    raiz = re.search(r"<office:document-content[^>]*>", xml)
    decl = raiz.group(0) if raiz else ""
    ctx = _Ctx(*_estilos_link(aba), xlink="xmlns:xlink=" in decl, calcext="xmlns:calcext=" in decl)

    saida, pos, n, pendentes = [], 0, 0, dict(gravacoes)
    for lm in _RE_LINHA.finditer(aba):
        xml_linha = lm.group(0)
        mrep = _RE_REPETE_LIN.search(xml_linha.split(">", 1)[0])
        rep = int(mrep.group(1)) if mrep else 1
        primeira, n = n + 1, n + rep
        alvos = sorted(k for k in pendentes if primeira <= k <= n)
        if not alvos:
            continue
        saida.append(aba[pos:lm.start()])
        pos = lm.end()
        cursor = primeira
        for k in alvos:
            if k > cursor:  # trecho repetido antes do alvo
                saida.append(_com_repeticao(xml_linha, k - cursor))
            saida.append(_editar_linha(xml_linha, k, pendentes.pop(k), ctx))
            cursor = k + 1
        if cursor <= n:
            saida.append(_com_repeticao(xml_linha, n - cursor + 1))
    if pendentes:
        raise ErroDePlanilha(f"Linhas fora da área preparada da planilha: {sorted(pendentes)}; nada foi alterado.")
    saida.append(aba[pos:])
    return xml[:ini] + "".join(saida) + xml[fim:]


def _com_repeticao(xml_linha: str, vezes: int) -> str:
    abre, sep, resto = xml_linha.partition(">")
    abre = _RE_REPETE_LIN.sub("", abre)
    if vezes > 1:
        abre = abre.replace("<table:table-row", f'<table:table-row table:number-rows-repeated="{vezes}"', 1)
    return abre + sep + resto


def escrever(caminho, gravacoes: dict[int, Gravacao]) -> None:
    """Grava as linhas pedidas e substitui o arquivo de forma atômica.

    O novo arquivo é escrito ao lado, relido e conferido; só então troca o original.
    Qualquer divergência aborta sem tocar no arquivo.
    """
    caminho = Path(caminho)
    if not gravacoes:
        return
    try:
        with zipfile.ZipFile(caminho) as z:
            infos = z.infolist()
            dados = {i.filename: z.read(i.filename) for i in infos}
    except (zipfile.BadZipFile, OSError) as e:
        raise ErroDePlanilha(f"Não consegui abrir “{caminho}”: {e}") from e
    if "content.xml" not in dados:
        raise ErroDePlanilha("Arquivo sem content.xml: não parece uma planilha .ods.")
    novo_xml = _editar_conteudo(dados["content.xml"].decode("utf-8"), gravacoes)
    dados["content.xml"] = novo_xml.encode("utf-8")

    fd, tmp = tempfile.mkstemp(prefix=caminho.name + ".", suffix=".tmp", dir=caminho.parent)
    os.close(fd)
    tmp = Path(tmp)
    try:
        with zipfile.ZipFile(tmp, "w") as z:
            for i in infos:  # mantém ordem e compressão ('mimetype' precisa ser o 1º e sem compressão)
                z.writestr(i, dados[i.filename])
        _conferir(tmp, gravacoes)
        os.replace(tmp, caminho)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def _conferir(caminho: Path, gravacoes: dict[int, Gravacao]) -> None:
    lidas = {l.linha: l for l in ler(caminho).linhas}
    for n, g in gravacoes.items():
        l = lidas.get(n)
        ok = (l is not None and l.nome == g.nome and l.unidade == g.unidade and l.link == g.link
              and l.preco == Decimal(g.preco_centavos) / 100 and l.qtd == Decimal(g.qtd_milesimos) / 1000)
        if not ok:
            raise ErroDePlanilha(f"A conferência da linha {n} falhou depois de gravar; o arquivo original foi mantido.")
