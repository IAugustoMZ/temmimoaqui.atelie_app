"""Reconcile spreadsheet packaging for existing products without changing recipes."""
from collections import defaultdict
from dataclasses import dataclass, field

from ..domain.materia_prima import chave_nome
from ..domain.money import fmt_qtd
from ..services.produto_service import Opcao
from . import ods
from .importar_produtos import _ITEM, _milesimos, _texto


@dataclass
class Plano:
    alteracoes: list = field(default_factory=list)
    problemas: list = field(default_factory=list)
    avisos: list = field(default_factory=list)


def conferir(caminho, materias, produtos):
    plano = Plano()
    mps = {chave_nome(m.nome): m for m in materias.listar(incluir_inativos=True)}
    prs = {chave_nome(i.produto.nome): i.produto for i in produtos.listar(incluir_inativos=True)}
    desejadas = defaultdict(dict)
    invalidos = set()
    for i, l in enumerate(ods.ler_aba(caminho, "Apresentações"), 1):
        if i < 5 or not _texto(l[0]):
            continue
        dono = chave_nome(_texto(l[0]))
        item = _ITEM.match(_texto(l[2]))
        apres = _texto(l[1]).casefold()
        qtd = _milesimos(l[3])
        mp = mps.get(chave_nome(item[2])) if item and item[1].casefold() == "mp" else None
        p = prs.get(dono)
        observacao = _texto(l[6]) if len(l) > 6 else ""
        if not p or not p.ativo or not mp or not mp.ativo or apres not in ("individual", "kit") or qtd is None:
            plano.problemas.append(f"Apresentações linha {i}: produto, material, apresentação ou quantidade inválido/inexistente.")
            invalidos.add(dono)
            continue
        chave = (apres, chave_nome(mp.nome))
        anterior, notas = desejadas[dono].get(chave, (mp, 0, []))[1:]
        if observacao and observacao not in notas:
            notas.append(observacao)
        desejadas[dono][chave] = (mp, anterior + qtd, notas)
    for dono, linhas in desejadas.items():
        if dono in invalidos:
            continue  # uma linha inválida pode ser parte de uma soma de linhas repetidas
        p = prs[dono]
        atuais = {(l.apresentacao, chave_nome(l.nome)): l for l in produtos.detalhe(p.id).embalagem}
        for chave, (mp, qtd, notas) in linhas.items():
            atual = atuais.get(chave)
            observacao = "\n".join(notas)
            if atual is None or atual.qtd_milesimos != qtd or atual.observacao != observacao:
                plano.alteracoes.append((p.id, p.nome, chave[0], mp, qtd, atual.id if atual else None, observacao))
    for dono, p in prs.items():
        for linha in produtos.detalhe(p.id).embalagem:
            chave = (linha.apresentacao, chave_nome(linha.nome))
            if chave not in desejadas.get(dono, {}):
                plano.avisos.append(f"{p.nome}: embalagem {linha.nome} ({linha.apresentacao}) existe só no banco; mantida.")
    return plano


def aplicar(plano, produtos):
    for pid, nome, apres, mp, qtd, linha_id, observacao in plano.alteracoes:
        versao = produtos.detalhe(pid).produto.versao
        if linha_id:
            detalhe = produtos.alterar_embalagem(linha_id, pid, versao, fmt_qtd(qtd))
        else:
            detalhe = produtos.adicionar_embalagem(pid, versao, Opcao("mp", mp.id, mp.nome, mp.unidade), fmt_qtd(qtd), apres)
            linha_id = next(l.id for l in detalhe.embalagem if l.nome == mp.nome and l.apresentacao == apres)
        linha = next(l for l in detalhe.embalagem if l.id == linha_id)
        if linha.observacao != observacao:
            produtos.observar_embalagem(linha_id, pid, detalhe.produto.versao, observacao)
