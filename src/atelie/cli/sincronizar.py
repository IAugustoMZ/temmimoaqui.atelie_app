"""Sincroniza as matérias-primas entre o banco local e a planilha (.ods baixada do Google Sheets).

Uso: python -m atelie.cli.sincronizar [PASTA_OU_ARQUIVO] [--prefere banco|planilha] [--importar-produtos]
                                       [--simular] [--db CAMINHO]
Aceita o arquivo .ods ou a pasta onde ele está (ex.: Downloads): na pasta, procura o arquivo pelo nome
que o Google Sheets gera ("Tem Mimo Aqui · Custos (Google Sheets).ods") e usa o mais recente.
Sem argumento, pergunta (Enter = pasta Downloads). Não pede confirmação: compara e sincroniza.
Quando o mesmo material tem valores diferentes, vale o lado indicado em --prefere (padrão: banco).
Com --importar-produtos, depois disso cria no banco os produtos da planilha que ainda não existem
(receitas e embalagens inclusive); nunca altera produto existente nem escreve na planilha.
"""
import argparse
import shutil
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

from ..data.database import Banco
from ..data.materia_prima_repo import MateriaPrimaRepo
from ..domain.errors import ErroDeBanco, ErroDePlanilha
from ..domain.money import fmt_brl, fmt_qtd
from ..paths import db_path
from ..data.produto_repo import ProdutoRepo
from ..services.materia_prima_service import MateriaPrimaService
from ..services.produto_service import ProdutoService
from ..sync import importar_produtos as importacao
from ..sync import embalagens
from ..sync import sincronizador as sync

COMO_BAIXAR = ("No Google Sheets: Arquivo > Fazer download > OpenDocument (.ods). "
               "Depois de sincronizar, importe o arquivo de volta (Arquivo > Importar > Substituir planilha).")


def _limpar_caminho(texto: str) -> Path:
    t = texto.strip()
    if len(t) >= 2 and t[0] == t[-1] and t[0] in "'\"":
        t = t[1:-1]
    return Path(t.replace("\\ ", " ")).expanduser()


def _valor(campo: str, v) -> str:
    if v in (None, ""):
        return "(vazio)"
    if campo == "preco_pacote_centavos":
        return fmt_brl(v)
    if campo == "qtd_pacote_milesimos":
        return fmt_qtd(v)
    return str(v)


def _simples(texto: str) -> str:
    base = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in base if not unicodedata.combining(c)).casefold()


def _pasta_padrao() -> Path | None:
    for nome in ("Downloads", "Transferências", "Descargas"):
        p = Path.home() / nome
        if p.is_dir():
            return p
    return None


def localizar_planilha(destino: Path) -> tuple[Path | None, str]:
    """Aceita arquivo .ods ou pasta. Devolve (arquivo, mensagem); arquivo None = não achou (mensagem diz por quê).

    Na pasta, usa como referência o nome baixado do Google Sheets: começa com "Tem Mimo Aqui" e tem
    "Custos". Entre vários candidatos (ex.: "... (1).ods"), vale o mais recente. Ignora as cópias de
    segurança que este próprio programa cria.
    """
    if destino.is_file():
        if destino.suffix.lower() != ".ods":
            return None, f"“{destino.name}” não é .ods. {COMO_BAIXAR}"
        return destino, ""
    if not destino.is_dir():
        return None, f"Não encontrei “{destino}”."
    todos = [f for f in destino.iterdir()
             if f.is_file() and f.suffix.lower() == ".ods" and ".backup-" not in f.name]
    exatos = [f for f in todos if _simples(f.name).startswith("tem mimo aqui") and "custos" in _simples(f.name)]
    candidatos = exatos or [f for f in todos if "custos" in _simples(f.name)]
    if not candidatos:
        achados = ", ".join(f"“{f.name}”" for f in sorted(todos)[:5])
        return None, (f"Não achei na pasta “{destino}” nenhum arquivo parecido com "
                      "“Tem Mimo Aqui · Custos (Google Sheets).ods”."
                      + (f" Arquivos .ods que existem lá: {achados}." if achados else " Não há nenhum .ods lá.")
                      + f" {COMO_BAIXAR}")
    candidatos.sort(key=lambda f: f.stat().st_mtime, reverse=True)
    msg = ""
    if len(candidatos) > 1:
        msg = f"(havia {len(candidatos)} arquivos parecidos; usei o mais recente)"
    return candidatos[0], msg


def _pedir_caminho(entrada, saida) -> Path | None:
    padrao = _pasta_padrao()
    dica = f"Enter = {padrao}" if padrao else "Enter = sair"
    while True:
        try:
            texto = entrada("Em que pasta (ou arquivo) está a planilha baixada do Google Sheets?\n"
                            f"Cole o caminho [{dica}]: ")
        except EOFError:
            return None
        if not texto.strip():
            if padrao is None:
                return None
            destino = padrao
        else:
            destino = _limpar_caminho(texto)
        arquivo, msg = localizar_planilha(destino)
        if arquivo is not None:
            if msg:
                saida(f"  {msg}")
            return arquivo
        saida(f"  {msg}\n")


def _mostrar_plano(plano: sync.Plano, prefere: str, saida) -> None:
    saida("")
    saida("Comparação:")
    saida(f"  • {plano.iguais} materiais já iguais nos dois lados")
    saida(f"  • {len(plano.criar_no_banco)} só na planilha  -> cadastrar no banco")
    saida(f"  • {len(plano.adicionar_na_planilha)} só no banco  -> acrescentar à planilha")
    saida(f"  • {len(plano.conflitos)} com valores diferentes  -> vale o(a) {prefere}")
    if plano.reativacoes:
        acao = "reativar no banco" if prefere == "planilha" else "continuam inativos no banco (a linha da planilha fica como está)"
        saida(f"  • {len(plano.reativacoes)} na planilha mas inativos no banco  -> {acao}")
    for titulo, itens in (("Cadastrar no banco", [d.nome for _, d in plano.criar_no_banco]),
                          ("Acrescentar à planilha", [m.nome for m in plano.adicionar_na_planilha])):
        if itens:
            saida(f"\n{titulo}:")
            for n in itens:
                saida(f"    + {n}")
    if plano.conflitos:
        saida("\nValores diferentes:")
        for c in plano.conflitos:
            saida(f"    ~ {c.banco.nome}  (linha {c.linha})")
            for campo in c.campos:
                saida(f"        {sync.ROTULOS[campo]:<16} planilha: {_valor(campo, getattr(c.planilha, campo))}"
                      f"   |   banco: {_valor(campo, getattr(sync.dados_do_banco(c.banco), campo))}")
    if plano.problemas:
        saida("\nNão consegui usar estas linhas (corrija e rode de novo; ficam como estão):")
        for p in plano.problemas:
            onde = f"linha {p.linha}" if p.linha else "banco"
            saida(f"    ! {onde} · {p.nome or '(sem nome)'}: {p.motivo}")
    if plano.inativas_fora_da_planilha:
        saida(f"\n{len(plano.inativas_fora_da_planilha)} material(is) inativo(s) no banco não vão para a planilha.")


def _backup(origem: Path) -> Path:
    destino = origem.with_name(f"{origem.stem}.backup-{datetime.now():%Y%m%d-%H%M%S}{origem.suffix}")
    shutil.copy2(origem, destino)
    return destino


def _resumo_final(res: sync.Resultado, restante: sync.Plano, prefere: str, saida) -> int:
    saida("\nFeito:")
    saida(f"  banco:     {res.criadas_no_banco} cadastrados, {res.atualizadas_no_banco} atualizados, "
          f"{res.reativadas_no_banco} reativados")
    saida(f"  planilha:  {res.acrescentadas_na_planilha} acrescentados, {res.atualizadas_na_planilha} atualizados")
    for f in res.falhas:
        saida(f"  ! {f}")
    if not sync.pendencias(restante, prefere) and not restante.problemas and not res.falhas:
        saida("\nConferi os dois lados depois de gravar: estão IGUAIS.")
        return 0
    saida("\nAtenção: os dois lados ainda NÃO estão iguais:")
    saida(f"  {len(restante.criar_no_banco)} só na planilha, {len(restante.adicionar_na_planilha)} só no banco, "
          f"{len(restante.conflitos)} com valores diferentes, {len(restante.problemas)} linhas com problema.")
    saida("  Resolva o que foi listado acima e rode de novo.")
    return 3


def _sincronizar_materias(caminho: Path, banco_arq: Path, svc: MateriaPrimaService, args, saida) -> int:
    try:
        plano = sync.conferir(caminho, svc)
    except ErroDePlanilha as e:
        saida(f"ERRO: {e}")
        return 1
    saida(f"Planilha: {caminho}\nBanco:    {banco_arq}")
    _mostrar_plano(plano, args.prefere, saida)
    if not sync.pendencias(plano, args.prefere):
        saida("\nNada a sincronizar: " + ("já estão iguais." if not plano.problemas
                                          else "os itens utilizáveis já estão iguais."))
        return 3 if plano.problemas else 0
    if args.simular:
        saida("\n(--simular) Nada foi alterado.")
        return 0

    decisoes = sync.decidir(plano, args.prefere)
    escreve_planilha = bool(plano.adicionar_na_planilha) or "banco" in decisoes.values()
    escreve_banco = bool(plano.criar_no_banco) or "planilha" in decisoes.values()
    if escreve_planilha:
        saida(f"\nCópia de segurança da planilha: {_backup(caminho)}")
    if escreve_banco:
        saida(f"Cópia de segurança do banco:    {_backup(banco_arq)}")
    try:
        res = sync.aplicar(plano, decisoes, svc, caminho)
    except ErroDePlanilha as e:
        saida(f"ERRO ao gravar a planilha (ela não foi alterada): {e}\n"
              "Mudanças no banco, se houve, já foram gravadas; rode de novo para continuar.")
        return 1
    return _resumo_final(res, sync.conferir(caminho, svc), args.prefere, saida)


def _importar_produtos(caminho: Path, banco_arq: Path, materias, produtos, simular: bool, saida) -> int:
    saida("\n── Produtos da planilha ──")
    try:
        plano = importacao.montar_plano(caminho, materias, produtos)
    except ErroDePlanilha as e:
        saida(f"ERRO: {e}")
        return 1
    if plano.existentes:
        saida(f"{len(plano.existentes)} produto(s) já existem no banco e não serão tocados.")
    for p in plano.criar:
        saida(f"  + {p.nome} ({'kit' if p.tipo == 'kit' else 'produto-base'}): {len(p.componentes)} itens na receita, "
              f"{len(p.embalagens)} de embalagem")
    for a in plano.avisos:
        saida(f"  ~ {a}")
    for pb in plano.problemas:
        saida(f"  ! {pb}")
    if plano.sem_mudancas:
        saida("Nenhum produto novo para importar.")
        return 3 if plano.problemas else 0
    if simular:
        saida("\n(--simular) Nada foi alterado.")
        return 0
    saida(f"\nCópia de segurança do banco:    {_backup(banco_arq)}")
    res = importacao.aplicar(plano, materias, produtos)
    saida(f"\nFeito: {res.criados} produto(s) criado(s), {res.linhas} linhas de receita/embalagem.")
    for pb in res.problemas:
        saida(f"  ! {pb}")
    saida("Confira os preços na tela Produtos e receitas (o app recalcula tudo a partir das matérias-primas).")
    return 3 if (plano.problemas or res.problemas) else 0


def main(argv=None, entrada=input, saida=print) -> int:
    ap = argparse.ArgumentParser(description="Sincroniza matérias-primas entre o banco local e a planilha (.ods).")
    ap.add_argument("planilha", nargs="?", help="arquivo .ods ou pasta onde ele está (se omitido, o programa pergunta)")
    ap.add_argument("--prefere", choices=("banco", "planilha"), default="banco",
                    help="qual lado vale quando o mesmo material tem valores diferentes (padrão: banco)")
    ap.add_argument("--db", help="caminho do banco (padrão: pasta de dados do usuário)")
    ap.add_argument("--importar-produtos", action="store_true",
                    help="depois de sincronizar, cria no banco os produtos da planilha que ainda não existem")
    ap.add_argument("--sincronizar-embalagens", action="store_true",
                    help="acrescenta ou atualiza embalagens da planilha em produtos existentes")
    ap.add_argument("--simular", action="store_true", help="só mostra o que mudaria; não altera nada")
    args = ap.parse_args(argv)

    if args.planilha:
        caminho, msg = localizar_planilha(_limpar_caminho(args.planilha))
        if caminho is None:
            saida(f"ERRO: {msg}")
            return 1
        if msg:
            saida(msg)
    else:
        caminho = _pedir_caminho(entrada, saida)
        if caminho is None:
            return 0
    if caminho.with_name(f".~lock.{caminho.name}#").exists():
        saida("ERRO: a planilha está aberta no LibreOffice. Feche-a e rode de novo.")
        return 1

    banco_arq = Path(args.db) if args.db else db_path()
    try:
        banco = Banco(banco_arq)
    except ErroDeBanco as e:
        saida(f"ERRO: {e}")
        return 1
    try:
        svc = MateriaPrimaService(MateriaPrimaRepo(banco))
        codigo = _sincronizar_materias(caminho, banco_arq, svc, args, saida)
        if args.importar_produtos and codigo != 1:
            codigo = max(codigo, _importar_produtos(caminho, banco_arq, svc, ProdutoService(ProdutoRepo(banco)),
                                                    args.simular, saida))
        if args.sincronizar_embalagens and codigo != 1:
            produtos = ProdutoService(ProdutoRepo(banco))
            plano = embalagens.conferir(caminho, svc, produtos)
            for pid, nome, apres, mp, qtd, linha_id, observacao in plano.alteracoes:
                saida(f"  {'~' if linha_id else '+'} {nome}: {mp.nome} ({apres}), quantidade {fmt_qtd(qtd)}")
            for problema in plano.problemas:
                saida(f"  ! {problema}")
            for aviso in plano.avisos:
                saida(f"  ~ {aviso}")
            saida(f"Embalagens: {len(plano.alteracoes)} alteração(ões), {len(plano.problemas)} problema(s).")
            if plano.alteracoes and not args.simular:
                saida(f"Cópia de segurança do banco: {_backup(banco_arq)}")
                embalagens.aplicar(plano, produtos)
            if plano.problemas:
                codigo = max(codigo, 3)
        return codigo
    finally:
        banco.fechar()


if __name__ == "__main__":
    sys.exit(main())
