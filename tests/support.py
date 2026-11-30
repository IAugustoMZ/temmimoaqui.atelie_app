import tempfile
from pathlib import Path

from atelie.data.database import Banco
from atelie.data.materia_prima_repo import MateriaPrimaRepo
from atelie.data.migrator import migrar
from atelie.data.produto_repo import ProdutoRepo
from atelie.services.materia_prima_service import MateriaPrimaService
from atelie.services.produto_service import ProdutoService


def banco_temporario():
    caminho = Path(tempfile.mkdtemp()) / "teste.db"
    migrar(caminho)
    banco = Banco(caminho)
    return caminho, banco, MateriaPrimaService(MateriaPrimaRepo(banco))


def banco_com_produtos():
    """Banco temporário vazio + serviços de matéria-prima e de produto."""
    caminho, banco, mp = banco_temporario()
    return caminho, banco, mp, ProdutoService(ProdutoRepo(banco))


# ---------------------------------------------------------------- planilha .ods fictícia
_RAIZ = ('<?xml version="1.0" encoding="UTF-8"?>'
         '<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
         'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
         'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
         'xmlns:xlink="http://www.w3.org/1999/xlink" '
         'xmlns:calcext="urn:org:documentfoundation:names:experimental:calc:xmlns:calcext:1.0" '
         'office:version="1.3"><office:body><office:spreadsheet>')
_FIM = "</office:spreadsheet></office:body></office:document-content>"


def _esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _celula_texto(estilo, t):
    if t in (None, ""):
        return f'<table:table-cell table:style-name="{estilo}"/>'
    return (f'<table:table-cell table:style-name="{estilo}" office:value-type="string" '
            f'calcext:value-type="string"><text:p>{_esc(str(t))}</text:p></table:table-cell>')


def _celula_valor(estilo, v):
    if v is None:
        return f'<table:table-cell table:style-name="{estilo}"/>'
    if isinstance(v, str):
        return _celula_texto(estilo, v)
    return (f'<table:table-cell table:style-name="{estilo}" office:value-type="float" office:value="{v}" '
            f'calcext:value-type="float"><text:p>{v}</text:p></table:table-cell>')


def _formula(n):
    return (f'of:=IF(OR([.A{n}]=&quot;&quot;;[.B{n}]=&quot;&quot;;[.C{n}]=&quot;&quot;;[.C{n}]=0);'
            f'&quot;&quot;;[.B{n}]/[.C{n}])')


def _linha(n, nome=None, preco=None, qtd=None, unidade=None, link=None):
    if link:
        f = ('<table:table-cell table:style-name="ce45" office:value-type="string" calcext:value-type="string">'
             f'<text:p><text:a xlink:href="{_esc(link)}" xlink:type="simple">{_esc(link)}</text:a></text:p>'
             '</table:table-cell>')
    else:
        f = '<table:table-cell table:style-name="ce44"/>'
    return ('<table:table-row table:style-name="ro19">' + _celula_texto("ce39", nome) + _celula_valor("ce40", preco)
            + _celula_valor("ce39", qtd) + _celula_texto("ce39", unidade)
            + f'<table:table-cell table:style-name="ce42" table:formula="{_formula(n)}"><text:p/></table:table-cell>'
            + f + '<table:table-cell table:number-columns-repeated="1018"/></table:table-row>')


def planilha_ficticia(itens, livres=6, repetidas=0, pasta=None) -> Path:
    """Cria um .ods mínimo (dados FICTÍCIOS) com a aba MatériasPrimas e uma aba que a consulta.

    `itens`: tuplas (nome, preco, qtd, unidade, link); preço/qtd podem ser número ou texto.
    `repetidas`: linhas vazias comprimidas num único `number-rows-repeated` (como o LibreOffice faz).
    """
    import zipfile
    cab = ('<table:table-row table:style-name="ro18"><table:table-cell office:value-type="string"><text:p>Início'
           '</text:p></table:table-cell></table:table-row><table:table-row table:style-name="ro13">'
           + "".join(_celula_texto("ce30", t) for t in
                     ("Material", "Preço", "Items no pacote", "Unidade", "Preço por unidade", "LINK DA COMPRA")) + "</table:table-row>")
    n = 2
    corpo = ""
    for it in itens:
        n += 1
        corpo += _linha(n, *it)
    for _ in range(livres):
        n += 1
        corpo += _linha(n)
    if repetidas:
        corpo += (f'<table:table-row table:style-name="ro20" table:number-rows-repeated="{repetidas}">'
                  '<table:table-cell table:number-columns-repeated="1024"/></table:table-row>')
    aba = (f'<table:table table:name="MatériasPrimas" table:style-name="ta3">{cab}{corpo}</table:table>')
    outra = ('<table:table table:name="Composições"><table:table-row><table:table-cell table:formula="of:=VLOOKUP('
             '&quot;x&quot;;[$MatériasPrimas.$A$3:.$E$986];5;0)" office:value-type="float" office:value="1">'
             '<text:p>1</text:p></table:table-cell></table:table-row></table:table>')
    xml = _RAIZ + aba + outra + _FIM
    destino = Path(pasta or tempfile.mkdtemp()) / "planilha.ods"
    with zipfile.ZipFile(destino, "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.spreadsheet", compress_type=zipfile.ZIP_STORED)
        z.writestr("content.xml", xml, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("meta.xml", "<meta/>", compress_type=zipfile.ZIP_DEFLATED)
    return destino


def ods_com_abas(abas: dict, pasta=None, nome="planilha.ods") -> Path:
    """Cria um .ods mínimo (dados FICTÍCIOS) com as abas dadas: {nome_da_aba: [linhas]}.

    Cada célula: None (vazia), str, número, ou ("pct", 0.2) para percentual (20%).
    """
    import zipfile
    corpo = ""
    for aba, linhas in abas.items():
        rows = ""
        for linha in linhas:
            cels = ""
            for v in linha:
                if v is None:
                    cels += "<table:table-cell/>"
                elif isinstance(v, tuple) and v[0] == "pct":
                    cels += (f'<table:table-cell office:value-type="percentage" office:value="{v[1]}" '
                             f'calcext:value-type="percentage"><text:p>{v[1]}</text:p></table:table-cell>')
                elif isinstance(v, (int, float)):
                    cels += (f'<table:table-cell office:value-type="float" office:value="{v}" '
                             f'calcext:value-type="float"><text:p>{v}</text:p></table:table-cell>')
                else:
                    cels += (f'<table:table-cell office:value-type="string" calcext:value-type="string">'
                             f'<text:p>{_esc(str(v))}</text:p></table:table-cell>')
            rows += f"<table:table-row>{cels}</table:table-row>"
        corpo += f'<table:table table:name="{_esc(aba)}">{rows}</table:table>'
    destino = Path(pasta or tempfile.mkdtemp()) / nome
    with zipfile.ZipFile(destino, "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.spreadsheet", compress_type=zipfile.ZIP_STORED)
        z.writestr("content.xml", _RAIZ + corpo + _FIM, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("meta.xml", "<meta/>", compress_type=zipfile.ZIP_DEFLATED)
    return destino
