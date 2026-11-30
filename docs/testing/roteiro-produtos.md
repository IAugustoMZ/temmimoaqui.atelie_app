# Roteiro de teste — Produtos e receitas (executáveis)

Os dados ficam em `~/.local/share/tem-mimo-aqui/atelie.db` (fora do repositório). Para um teste
descartável sem mexer no seu banco: `export ATELIE_DB_PATH=/tmp/teste.db` antes de rodar os comandos
(neste caso rode `./TemMimoAtelie-migrar` e cadastre algumas matérias-primas primeiro).

## Preparar (uma vez)
1. **Cópia de segurança do banco** (o migrador não faz): `cp ~/.local/share/tem-mimo-aqui/atelie.db ~/atelie-antes-produtos.db`
2. `./TemMimoAtelie-migrar` → deve dizer `Aplicadas: 0002_produto`. De novo: `nenhuma (já está atualizado)`.
   (Antes disso o app recusa abrir e pede o migrador — é o esperado.)
3. Baixe a planilha do Google Sheets em `.ods` (Arquivo > Fazer download > OpenDocument) e rode, para só ver o plano:
   `./TemMimoAtelie-sincronizar --importar-produtos --simular` (Enter = pasta Downloads).
   Confira a lista “+ produto: N itens na receita, M de embalagem”, os avisos `~` (linhas repetidas somadas) e os `!` (linhas puladas e o motivo).
4. Rode sem `--simular` para importar de verdade. Ele sincroniza as matérias-primas, faz cópia do banco e cria só os produtos que ainda não existem.
   Rodar de novo diz “Nenhum produto novo para importar.”

## Velocidade
4b. O app deve abrir em poucos segundos (a primeira tela aparece quase de imediato) e clicar em **Início**, **Matérias-primas**
    e **Produtos e receitas** deve ser instantâneo. Se ainda demorar, me diga quanto e em qual momento.
    O que causava a lentidão era o método de entrada do ibus (200 ms por botão/campo); dentro do app ele fica desligado e
    os acentos continuam funcionando pelo método embutido do X (teste `´ ~ ^ ç` e digite `Limão`, `Cacau`, `Ateliê`).
    Se você usa um teclado de entrada do ibus (chinês, japonês, emoji), rode com `ATELIE_USAR_IBUS=1 ./TemMimoAtelie`.

## Conferir os números (o teste mais importante)
5. `./TemMimoAtelie` → menu **Produtos e receitas**. Para cada produto, o **Preço** da lista deve ser
   igual ao **Preço sugerido** da aba `CustosProdutos` da sua planilha, e no detalhe **Materiais** e **Embalagem**
   iguais às colunas “Materiais totais” e “Apresentação” da mesma aba. Qualquer diferença: anote o produto e me avise.
6. Selecione um kit: a receita mostra os produtos como `Produto • nome` e o custo do produto dentro do kit é o
   **custo básico** dele (sem a embalagem individual).

## Criar e montar
7. **Novo produto** (Ctrl+N): nome `Teste Vela`, tipo Produto-base, indiretos `20`, lucro `20` → Salvar. Aparece “▲ pendente”.
8. Aba **Receita**: escolha uma matéria-prima (dá para digitar parte do nome para filtrar), quantidade `0,5` → **Adicionar**.
   O preço sugerido aparece na barra verde; lucro líquido e margem real são mostrados.
9. Aba **Embalagem**: adicione um material, quantidade `1`, apresentação Individual → o preço sobe.
10. Clique numa linha da tabela → o formulário vira “Atualizar / Remover”; mude a quantidade, **Atualizar**; depois **Remover**.
11. Tente adicionar de novo a mesma matéria-prima → recusa (use a linha que já existe).
12. Quantidade `0` ou `abc` → mensagem vermelha, nada muda. Indiretos `70` + lucro `40` → recusado (soma ≥ 100%).
13. Crie um **Kit** `Teste Kit`: na receita aparecem também os produtos (`Produto • …`). Adicione `Teste Vela` ×2.
    Um **Produto-base** nunca oferece produtos na lista.
14. Crie `Kit A` e `Kit B`; ponha o A dentro do B. Em A, B **não** aparece na lista (evitar ciclo).

## Preço, arredondamento e matérias-primas
15. Em **Matérias-primas** mude o preço da matéria-prima usada em `Teste Vela`; volte a Produtos → o preço sugerido mudou sozinho.
16. Rodapé da lista: arredondamento `1` → **Aplicar** → todos os preços passam a múltiplos de R$ 1,00. Volte para `0,50`. `0` é recusado.
17. Inative a matéria-prima de uma receita → ela continua custando (aparece “(inativa)”) mas não é oferecida em linhas novas.

## Inativar e filtros
18. Tente **Inativar** um produto usado num kit ativo → recusa dizendo em quais kits ele está.
19. **Inativar** um produto livre → some da lista; **Mostrar inativos** → aparece em cinza; **Reativar**.
20. **Buscar** (sem acento funciona), filtros Todos / Produto-base / Kit, Ctrl+F.
21. Mude o nome e clique em outro produto → pergunta se descarta. `Ctrl+T` alterna o tema sem perder o que digitou.
22. Reduza a janela ao tamanho mínimo: tudo continua visível; a tabela da receita fica baixa e rola.

## O que NÃO foi verificado
- Nada contra SQL Server/Azure SQL: o script `scripts/mssql/smoke.sql` foi estendido com os produtos, mas só roda com
  `scripts/test_mssql.sh` (você aceita o EULA da imagem Docker). As migrations `mssql` não foram executadas.
- A planilha **não** recebe de volta os produtos criados no app (a importação é só planilha → banco, uma vez).
- A velocidade foi medida só nesta máquina (Linux, sessão Wayland com Xwayland e ibus). A digitação de acentos foi testada por simulação das teclas do ABNT2, não digitada por uma pessoa.
- A janela foi conferida por medidas de layout e testes automáticos, não olhando a tela de outras resoluções.
- Execução em outra distribuição Linux, Windows ou macOS.
