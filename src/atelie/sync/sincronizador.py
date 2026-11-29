"""Sincroniza matérias-primas entre o banco local e a aba `MatériasPrimas` da planilha.

Chave de comparação: o nome sem acentos/maiúsculas/espaços repetidos (a mesma regra de
unicidade do app). Regras:
- só na planilha            -> cria no banco;
- só no banco (ativa)       -> acrescenta numa linha livre da planilha;
- nos dois, valores iguais  -> nada;
- nos dois, valores diferentes -> CONFLITO, resolvido automaticamente por uma preferência fixa
  (padrão: o banco vence; a planilha não guarda data de alteração por linha, então não dá para saber
  qual lado é o mais novo);
- na planilha e inativa no banco -> com preferência "banco" continua inativa; com "planilha" reativa;
- nada é apagado de nenhum lado (o app não tem exclusão; inativar fica no banco).

Toda escrita no banco passa pelo serviço do app (procedures, transação, histórico de preço).
A planilha só tem linhas atualizadas/acrescentadas, nunca removidas nem reordenadas.
"""
from dataclasses import dataclass, field
from decimal import Decimal

from ..domain.errors import ErroDeNegocio
from ..domain.materia_prima import DadosMateriaPrima, MateriaPrima, chave_nome, limpar_nome, validar
from ..domain.money import centavos_para_campo, fmt_qtd
from ..services.materia_prima_service import MateriaPrimaService
from . import ods

CAMPOS = ("nome", "preco_pacote_centavos", "qtd_pacote_milesimos", "unidade", "link_compra")
ROTULOS = {"nome": "Material", "preco_pacote_centavos": "Preço", "qtd_pacote_milesimos": "Itens no pacote",
           "unidade": "Unidade", "link_compra": "Link da compra"}


@dataclass(frozen=True)
class Problema:
    linha: int
    nome: str
    motivo: str


@dataclass(frozen=True)
class Conflito:
    linha: int
    planilha: DadosMateriaPrima
    banco: MateriaPrima
    campos: tuple[str, ...]  # campos que diferem (vazio = só está inativa no banco)

    @property
    def inativa(self) -> bool:
        return not self.banco.ativo


@dataclass
class Plano:
    criar_no_banco: list[tuple[int, DadosMateriaPrima]] = field(default_factory=list)
    adicionar_na_planilha: list[MateriaPrima] = field(default_factory=list)
    conflitos: list[Conflito] = field(default_factory=list)       # nos dois, ativa no banco
    reativacoes: list[Conflito] = field(default_factory=list)     # na planilha, inativa no banco
    iguais: int = 0
    problemas: list[Problema] = field(default_factory=list)
    inativas_fora_da_planilha: list[MateriaPrima] = field(default_factory=list)

    @property
    def decisoes_pendentes(self) -> list[Conflito]:
        return self.conflitos + self.reativacoes

    @property
    def sem_mudancas(self) -> bool:
        return not (self.criar_no_banco or self.adicionar_na_planilha or self.decisoes_pendentes)


@dataclass
class Resultado:
    criadas_no_banco: int = 0
    atualizadas_no_banco: int = 0
    reativadas_no_banco: int = 0
    atualizadas_na_planilha: int = 0
    acrescentadas_na_planilha: int = 0
    falhas: list[str] = field(default_factory=list)
    pendencias: Plano | None = None  # o que ainda difere depois de tudo


# --------------------------------------------------------------------------- conversões
def _numero_como_texto(v) -> str:
    if v is None:
        return ""
    if isinstance(v, Decimal):
        return format(v, "f").replace(".", ",")  # com vírgula, para "1.234" não virar milhar
    return str(v)


def _unidade(v, validas) -> str:
    texto = str(v or "").strip()
    por_caixa = {u.casefold(): u for u in validas}
    return por_caixa.get(texto.casefold(), texto)


def dados_da_linha(l: ods.LinhaPlanilha, unidades) -> DadosMateriaPrima:
    return validar(str(l.nome or ""), _numero_como_texto(l.preco), _numero_como_texto(l.qtd),
                   _unidade(l.unidade, unidades), str(l.link or ""), unidades)


def dados_do_banco(m: MateriaPrima) -> DadosMateriaPrima:
    return DadosMateriaPrima(m.nome, chave_nome(m.nome), m.preco_pacote_centavos, m.qtd_pacote_milesimos,
                             m.unidade, m.link_compra)


def _diferencas(a: DadosMateriaPrima, b: DadosMateriaPrima) -> tuple[str, ...]:
    return tuple(c for c in CAMPOS if getattr(a, c) != getattr(b, c))


def para_gravacao(d: DadosMateriaPrima) -> ods.Gravacao:
    return ods.Gravacao(d.nome, d.preco_pacote_centavos, d.qtd_pacote_milesimos, d.unidade, d.link_compra)


def _textos(d: DadosMateriaPrima):
    return d.nome, centavos_para_campo(d.preco_pacote_centavos), fmt_qtd(d.qtd_pacote_milesimos), d.unidade, d.link_compra or ""


# --------------------------------------------------------------------------- plano
def montar_plano(planilha: ods.Planilha, banco: list[MateriaPrima], unidades) -> Plano:
    plano = Plano()
    por_chave = {chave_nome(m.nome): m for m in banco}
    vistas: dict[str, int] = {}  # chave -> 1ª linha da planilha que a usa
    for l in planilha.linhas:
        nome_txt = str(l.nome or "")
        chave = chave_nome(nome_txt)
        try:
            d = dados_da_linha(l, unidades)
        except ErroDeNegocio as e:
            plano.problemas.append(Problema(l.linha, limpar_nome(nome_txt), e.mensagem))
            if chave:
                vistas.setdefault(chave, l.linha)  # não duplicar na planilha o que já tem linha (mesmo inválida)
            continue
        if chave in vistas:
            plano.problemas.append(Problema(l.linha, d.nome, f"Repete o material da linha {vistas[chave]}; "
                                                              "deixe só uma das duas."))
            continue
        vistas[chave] = l.linha
        m = por_chave.get(d.nome_chave)
        if m is None:
            plano.criar_no_banco.append((l.linha, d))
            continue
        dif = _diferencas(d, dados_do_banco(m))
        if not m.ativo:
            plano.reativacoes.append(Conflito(l.linha, d, m, dif))
        elif dif:
            plano.conflitos.append(Conflito(l.linha, d, m, dif))
        else:
            plano.iguais += 1
    ausentes = sorted((m for k, m in por_chave.items() if k not in vistas), key=lambda m: chave_nome(m.nome))
    plano.adicionar_na_planilha = [m for m in ausentes if m.ativo]
    plano.inativas_fora_da_planilha = [m for m in ausentes if not m.ativo]
    if len(plano.adicionar_na_planilha) > len(planilha.livres):
        sobra = plano.adicionar_na_planilha[len(planilha.livres):]
        plano.adicionar_na_planilha = plano.adicionar_na_planilha[:len(planilha.livres)]
        plano.problemas += [Problema(0, m.nome, "Não há linha livre na planilha para acrescentar este material.")
                            for m in sobra]
    return plano


def decidir(plano: Plano, preferencia: str) -> dict[int, str]:
    """Resolve conflitos e reativações pela preferência ('banco' ou 'planilha')."""
    d = {c.linha: preferencia for c in plano.conflitos}
    d.update({c.linha: "planilha" if preferencia == "planilha" else "ignorar" for c in plano.reativacoes})
    return d


def pendencias(plano: Plano, preferencia: str) -> bool:
    """Há algo a fazer (ou ainda divergindo)? Inativos mantidos inativos não contam."""
    return bool(plano.criar_no_banco or plano.adicionar_na_planilha or plano.conflitos
                or (plano.reativacoes and preferencia == "planilha"))


# --------------------------------------------------------------------------- aplicar
def aplicar(plano: Plano, decisoes: dict[int, str], svc: MateriaPrimaService, caminho_planilha) -> Resultado:
    """`decisoes[linha]`: 'planilha' | 'banco' (conflitos) e 'planilha' | 'ignorar' (reativações).

    Primeiro o banco (cada operação é uma transação do app); depois a planilha de uma vez, de forma
    atômica. Se algo falhar no banco, a planilha só recebe o que não depende da falha, e rodar de novo
    continua de onde parou (a operação é idempotente).
    """
    res = Resultado()
    para_planilha: dict[int, ods.Gravacao] = {}

    def tentar(descricao, fn):
        try:
            return fn()
        except ErroDeNegocio as e:
            res.falhas.append(f"{descricao}: {e.mensagem}")

    for linha, d in plano.criar_no_banco:
        if tentar(f"Criar “{d.nome}” no banco", lambda d=d: svc.criar(*_textos(d))):
            res.criadas_no_banco += 1

    for c in plano.conflitos:
        escolha = decisoes.get(c.linha)
        if escolha == "planilha":
            if tentar(f"Atualizar “{c.banco.nome}” no banco", lambda c=c: svc.atualizar(c.banco.id, c.banco.versao, *_textos(c.planilha))):
                res.atualizadas_no_banco += 1
        elif escolha == "banco":
            para_planilha[c.linha] = para_gravacao(dados_do_banco(c.banco))
            res.atualizadas_na_planilha += 1

    for c in plano.reativacoes:
        if decisoes.get(c.linha) != "planilha":
            continue

        def reativar(c=c):
            atual = svc.reativar(c.banco.id, c.banco.versao)
            if c.campos:
                svc.atualizar(atual.id, atual.versao, *_textos(c.planilha))
            return True
        if tentar(f"Reativar “{c.banco.nome}” no banco", reativar):
            res.reativadas_no_banco += 1

    livres = iter(ods.ler(caminho_planilha).livres)
    for m in plano.adicionar_na_planilha:
        para_planilha[next(livres)] = para_gravacao(dados_do_banco(m))
        res.acrescentadas_na_planilha += 1

    ods.escrever(caminho_planilha, para_planilha)
    return res


def conferir(caminho_planilha, svc: MateriaPrimaService) -> Plano:
    """Relê os dois lados e devolve o que ainda difere (plano vazio = sincronizados)."""
    return montar_plano(ods.ler(caminho_planilha), svc.listar(incluir_inativos=True), svc.unidades())
