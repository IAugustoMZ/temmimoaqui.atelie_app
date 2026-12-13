# Roteiro de teste — Sincronizar matérias-primas com a planilha

O que faz: deixa o banco local e a aba **MatériasPrimas** da planilha com as mesmas informações.
Nada é apagado de nenhum lado. Quando o mesmo material tem valores diferentes, vale o banco (ou a planilha, com `--prefere planilha`).

## Antes de começar
1. No Google Sheets: **Arquivo > Fazer download > OpenDocument (.ods)**. Guarde o arquivo (ex.: Downloads).
2. Para um teste sem risco, trabalhe numa **cópia** do .ods e use um banco descartável:
   `export ATELIE_DB_PATH=/tmp/teste.db` e rode `./TemMimoAtelie-migrar` uma vez.
3. Feche a planilha se ela estiver aberta no LibreOffice.

## Passo a passo
4. `./TemMimoAtelie-sincronizar` → pergunta em que pasta está a planilha. Cole a **pasta** (ex.: `~/Downloads`)
   ou só aperte **Enter** para usar `~/Downloads`. Ele procura o arquivo `Tem Mimo Aqui · Custos (Google Sheets).ods`
   (se houver várias cópias, como `... (1).ods`, usa a mais recente). Também aceita o caminho do próprio arquivo.
   Não há confirmação: ele compara e sincroniza, e mostra o que fez.
5. Para só ver o que mudaria, sem alterar nada: `./TemMimoAtelie-sincronizar ~/Downloads --simular`.
6. Quando o mesmo material tem valores diferentes, **vale o banco** (padrão). Para valer a planilha:
   `./TemMimoAtelie-sincronizar ~/Downloads --prefere planilha`. As diferenças aparecem na tela.
   Material inativo no app continua inativo (com `--prefere planilha` ele é reativado).
7. Antes de gravar ele cria cópias de segurança (`...backup-AAAAMMDD-HHMMSS`) ao lado da planilha e do banco.
8. Deve terminar com **"Conferi os dois lados depois de gravar: estão IGUAIS."**
9. Rode de novo: deve dizer "Nada a sincronizar: já estão iguais." e o arquivo da planilha não muda.

Para conferir embalagens em produtos existentes, rode
`./TemMimoAtelie-sincronizar ~/Downloads --prefere planilha --importar-produtos --sincronizar-embalagens --simular`.
Confira os avisos e repita sem `--simular` para aplicar. A sincronização acrescenta linhas ou atualiza
quantidades e observações; embalagens que só existem no banco são relatadas e preservadas. Linhas inválidas são
relatadas e impedem alterações nas embalagens do produto afetado. Observações de linhas repetidas são reunidas.
Confira os custos e observações na aba **Embalagem** de Produtos e receitas.

## O que conferir
10. Abra o .ods: itens que só existiam no banco aparecem nas primeiras linhas livres da aba, com a coluna
    "Preço por unidade" calculada; as outras abas (Composições, Produtos...) continuam funcionando.
11. Abra o app (`./TemMimoAtelie`): itens que só existiam na planilha aparecem na lista; o histórico de preços
    do item que você mudou ganhou uma linha.
12. Casos para provocar: preço com 3 casas na planilha (`9,999`) → a linha é listada como problema e não é
    importada; mesmo material escrito duas vezes → a segunda linha é listada; material inativo no app que está
    na planilha → continua inativo.
13. Depois, no Google Sheets: **Arquivo > Importar > Upload > Substituir planilha** com o .ods sincronizado.
    Confira fórmulas, formatação e o formulário de cadastro.

## O que NÃO foi verificado
- O envio de volta ao Google Sheets (passo 13): só testei abrindo o resultado no LibreOffice.
- Aceita somente `.ods` (não `.xlsx`).
- Não há exclusão: apagar uma linha da planilha não apaga do banco (e o item volta na próxima sincronização);
  para tirar um item de uso, inative-o no app.
