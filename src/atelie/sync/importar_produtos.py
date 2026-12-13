"""Importação ÚNICA e somente-leitura dos produtos da planilha (.ods) para o banco.

Lê as abas `Produtos`, `CustosProdutos` (indiretos % e lucro %), `Composições` (receitas, inclusive a
montagem de kits) e `Apresentações` (embalagem). Regras:
- só CRIA produtos que ainda não existem (pelo nome, sem acento/maiúscula); nunca altera nem apaga um produto
  existente e nunca escreve na planilha; rodar duas vezes não muda nada na segunda;
- linhas repetidas do mesmo componente são somadas (a planilha aceita; o banco não repete) e isso é avisado;
- linha cuja matéria-prima/produto não existe, está inativa, ou com quantidade inválida é pulada e relatada;
- linha que fecharia um ciclo de kits é pulada e relatada (detectado antes de gravar).
O custo/preço NÃO é importado: o app recalcula (e o preço sugerido é conferido contra a planilha à parte).
"""
import re
from dataclasses import dataclass, field
from decimal import Decimal
from fractions import Fraction

from ..domain.materia_prima import chave_nome
from ..domain.money import fmt_percentual, fmt_qtd
from ..services.produto_service import Opcao
from . import ods

_ITEM = re.compile(r"^\s*(MP|Produto)\s*[•·]\s*(.+?)\s*$", re.I)
_TIPOS = {"produto-base": "base", "kit": "kit"}


@dataclass
class ProdutoPlanejado:
    nome: str
    tipo: str
    indiretos_bp: int
    lucro_bp: int
    componentes: dict = field(default_factory=dict)   # (tipo, chave) -> [nome, milésimos]
    embalagens: dict = field(default_factory=dict)    # (apresentacao, chave) -> [nome, milésimos]
    observacoes: dict = field(default_factory=dict)


@dataclass
class PlanoImportacao:
    criar: list[ProdutoPlanejado] = field(default_factory=list)
    existentes: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    problemas: list[str] = field(default_factory=list)

    @property
    def sem_mudancas(self) -> bool:
        return not self.criar


@dataclass
class ResultadoImportacao:
    criados: int = 0
    linhas: int = 0
    problemas: list[str] = field(default_factory=list)


def _texto(v) -> str:
    return "" if v is None else str(v).strip()


def _milesimos(v):
    """Quantidade da planilha -> milésimos exatos, ou None se inválida (≤ 0 ou mais de 4 casas)."""
    try:
        d = v if isinstance(v, Decimal) else Decimal(_texto(v).replace(".", "").replace(",", "."))
    except Exception:
        return None
    m = d * 1000
    return Fraction(m) if m * 10 == (m * 10).to_integral_value() and m > 0 else None


def _bp(v):
    """Percentual da planilha (0,2 = 20%) -> pontos-base, ou None."""
    try:
        d = v if isinstance(v, Decimal) else Decimal(_texto(v).replace("%", "").replace(",", ".")) / 100
    except Exception:
        return None
    return int((d * 10000).to_integral_value())


def montar_plano(caminho, materias, produtos) -> PlanoImportacao:
    """`materias`: MateriaPrimaService; `produtos`: ProdutoService. Não grava nada."""
    plano = PlanoImportacao()
    mps = {chave_nome(m.nome): m for m in materias.listar(incluir_inativos=True)}
    no_banco = {chave_nome(i.produto.nome): i.produto for i in produtos.listar(incluir_inativos=True)}

    percentuais = {}
    for i, l in enumerate(ods.ler_aba(caminho, "CustosProdutos"), 1):
        if i >= 3 and _texto(l[0]):
            percentuais[chave_nome(_texto(l[0]))] = (_bp(l[5]), _bp(l[6]))

    novos: dict[str, ProdutoPlanejado] = {}
    for i, l in enumerate(ods.ler_aba(caminho, "Produtos"), 1):
        nome, tipo = _texto(l[0]), _TIPOS.get(_texto(l[1]).casefold())
        if i < 4 or not nome or not _texto(l[1]):
            continue
        chave = chave_nome(nome)
        if chave in no_banco:
            plano.existentes.append(nome)
        elif tipo is None:
            plano.problemas.append(f"Produtos, linha {i}: “{nome}” tem tipo “{_texto(l[1])}” (esperado Produto-base ou Kit); pulado.")
        elif chave in novos:
            plano.problemas.append(f"Produtos, linha {i}: “{nome}” aparece repetido; usei a primeira.")
        else:
            ind, luc = percentuais.get(chave, (None, None))
            if ind is None or luc is None or ind < 0 or luc < 0 or ind + luc >= 10000:
                plano.problemas.append(f"Produto “{nome}” sem indiretos/lucro válidos em CustosProdutos; pulado.")
                continue
            novos[chave] = ProdutoPlanejado(nome, tipo, ind, luc)

    def somar(alvo: dict, chave_item, nome_item, qtd, onde):
        if chave_item in alvo:
            alvo[chave_item][1] += qtd
            plano.avisos.append(f"{onde}: linha repetida de “{nome_item}” somada.")
        else:
            alvo[chave_item] = [nome_item, qtd]

    for i, l in enumerate(ods.ler_aba(caminho, "Composições"), 1):
        dono, item = chave_nome(_texto(l[0])), _ITEM.match(_texto(l[1]))
        if i < 5 or not item or not _texto(l[0]):
            continue
        if dono not in novos:
            continue  # produto que já existe (ou foi pulado): nunca mexemos
        p, onde = novos[dono], f"Composições linha {i} ({novos[dono].nome})"
        qtd = _milesimos(l[2])
        if qtd is None:
            plano.problemas.append(f"{onde}: quantidade “{_texto(l[2])}” inválida; linha pulada.")
            continue
        tipo_item, nome_item = ("mp" if item[1].casefold() == "mp" else "produto"), item[2]
        chave_item = chave_nome(nome_item)
        if tipo_item == "mp":
            m = mps.get(chave_item)
            if m is None or not m.ativo:
                plano.problemas.append(f"{onde}: matéria-prima “{nome_item}” {'está inativa' if m else 'não existe no banco'}; linha pulada.")
                continue
        else:
            if p.tipo == "base":
                plano.problemas.append(f"{onde}: produto-base não aceita produto (“{nome_item}”); linha pulada.")
                continue
            if chave_item not in novos and chave_item not in no_banco:
                plano.problemas.append(f"{onde}: produto “{nome_item}” não existe; linha pulada.")
                continue
            if chave_item in no_banco and not no_banco[chave_item].ativo:
                plano.problemas.append(f"{onde}: produto “{nome_item}” está inativo; linha pulada.")
                continue
        somar(p.componentes, (tipo_item, chave_item), nome_item, qtd, onde)

    _cortar_ciclos(plano, novos)

    for i, l in enumerate(ods.ler_aba(caminho, "Apresentações"), 1):
        dono, item = chave_nome(_texto(l[0])), _ITEM.match(_texto(l[2]))
        if i < 5 or not _texto(l[0]) or dono not in novos:
            continue
        p, onde = novos[dono], f"Apresentações linha {i} ({novos[dono].nome})"
        apres = {"individual": "individual", "kit": "kit"}.get(_texto(l[1]).casefold())
        qtd = _milesimos(l[3])
        if not item or item[1].casefold() != "mp":
            if item or _texto(l[2]):
                plano.problemas.append(f"{onde}: material “{_texto(l[2])}” não reconhecido; linha pulada.")
            continue
        m = mps.get(chave_nome(item[2]))
        if apres is None or qtd is None or m is None or not m.ativo:
            motivo = ("apresentação inválida" if apres is None else "quantidade inválida" if qtd is None else
                      f"matéria-prima “{item[2]}” {'inativa' if m else 'inexistente'}")
            plano.problemas.append(f"{onde}: {motivo}; linha pulada.")
            continue
        somar(p.embalagens, (apres, chave_nome(item[2])), item[2], qtd, onde)
        observacao = _texto(l[6]) if len(l) > 6 else ""
        if observacao:
            notas = p.observacoes.setdefault((apres, chave_nome(item[2])), [])
            if observacao not in notas:
                notas.append(observacao)

    plano.criar = list(novos.values())
    return plano


def _cortar_ciclos(plano: PlanoImportacao, novos: dict[str, ProdutoPlanejado]) -> None:
    """Remove (e relata) as linhas de kit que fechariam um ciclo entre os produtos novos."""
    filhos = {k: set() for k in novos}

    def alcanca(origem, alvo):
        visto, pilha = set(), [origem]
        while pilha:
            a = pilha.pop()
            if a == alvo:
                return True
            if a not in visto:
                visto.add(a)
                pilha.extend(filhos.get(a, ()))
        return False

    for chave, p in novos.items():
        for (tipo, chave_item), (nome_item, _) in list(p.componentes.items()):
            if tipo != "produto" or chave_item not in novos:
                continue
            if chave_item == chave or alcanca(chave_item, chave):
                plano.problemas.append(f"Kit “{p.nome}”: incluir “{nome_item}” criaria um ciclo; linha pulada.")
                del p.componentes[(tipo, chave_item)]
            else:
                filhos[chave].add(chave_item)


def aplicar(plano: PlanoImportacao, materias, produtos) -> ResultadoImportacao:
    """Cria os produtos do plano. Cada operação é uma transação; o plano já foi validado."""
    res = ResultadoImportacao()
    mps = {chave_nome(m.nome): m for m in materias.listar(incluir_inativos=True)}
    criados = {}
    for p in plano.criar:  # 1ª fase: todos os produtos (kits podem referenciar produtos criados depois)
        d = produtos.criar(p.nome, p.tipo, fmt_percentual(p.indiretos_bp), fmt_percentual(p.lucro_bp))
        criados[chave_nome(p.nome)] = d.produto.id
        res.criados += 1
    existentes = {chave_nome(i.produto.nome): i.produto.id for i in produtos.listar(incluir_inativos=True)}
    for p in plano.criar:  # 2ª fase: receitas e embalagens
        pid = criados[chave_nome(p.nome)]
        versao = produtos.detalhe(pid).produto.versao
        for (tipo, chave_item), (nome_item, qtd) in p.componentes.items():
            if tipo == "mp":
                m = mps[chave_item]
                opcao = Opcao("mp", m.id, m.nome, m.unidade)
            else:
                opcao = Opcao("produto", existentes[chave_item], nome_item, "un")
            versao = _adicionar(res, lambda: produtos.adicionar_componente(pid, versao, opcao, fmt_qtd(qtd)), versao,
                                f"{p.nome}: {nome_item}")
        for (apres, chave_item), (nome_item, qtd) in p.embalagens.items():
            m = mps[chave_item]
            opcao = Opcao("mp", m.id, m.nome, m.unidade)
            versao = _adicionar(res, lambda: produtos.adicionar_embalagem(pid, versao, opcao, fmt_qtd(qtd), apres),
                                versao, f"{p.nome}: embalagem {nome_item}")
            notas = p.observacoes.get((apres, chave_item), [])
            if notas:
                detalhe = produtos.detalhe(pid)
                linha = next((l for l in detalhe.embalagem if chave_nome(l.nome) == chave_item and l.apresentacao == apres), None)
                if linha:
                    versao = produtos.observar_embalagem(linha.id, pid, versao, "\n".join(notas)).produto.versao
    return res


def _adicionar(res: ResultadoImportacao, operacao, versao, rotulo) -> int:
    from ..domain.errors import ErroDeNegocio
    try:
        d = operacao()
    except ErroDeNegocio as e:
        res.problemas.append(f"{rotulo}: {e.mensagem}")
        return versao
    res.linhas += 1
    return d.produto.versao
