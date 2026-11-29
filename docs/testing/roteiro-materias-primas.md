# Roteiro de teste — Matérias-primas (executável)

Os dados ficam em `~/.local/share/tem-mimo-aqui/atelie.db` (fora do repositório). Para um teste
descartável sem mexer no seu banco: `export ATELIE_DB_PATH=/tmp/teste.db` antes de rodar os dois comandos.

## Preparar (uma vez)
1. `./TemMimoAtelie-migrar` → deve dizer `Aplicadas: 0000_schema_migrations, 0001_materia_prima`.
   Rodando de novo: `Aplicadas: nenhuma (já está atualizado)`.
2. `./TemMimoAtelie` → abre na tela **Matérias-primas**, vazia, com a orientação para cadastrar a primeira.

## Cadastrar e ver
3. Clique em **Salvar** com o formulário vazio → mensagem em vermelho no campo Material.
4. Cadastre: `Cera de Coco Solven`, preço `47,90`, itens `1`, unidade `kg` → aparece na lista; o
   "Preço por unidade" mostra `R$ 47,9000`.
5. Cadastre `Vidro Aromatizador Cubo 100ml`, `78,99`, `10`, `un` → `R$ 7,8990`.
6. Cadastre `Fitilho`, `29,90`, `200`, `m` → `R$ 0,1495`.
7. Tente cadastrar `cera de coco solven` (minúsculas) → recusado: já existe.
8. Digite `1,234` no preço → recusado (máximo 2 casas). Digite `R$ 1.234,56` → aceito.

## Editar, histórico, inativar
9. Selecione a cera, mude o preço para `52`, **Salvar** → o histórico (embaixo do formulário) ganha uma linha.
10. Mude só o nome e salve → o histórico não ganha linha nova (preço não mudou).
11. Digite algo e clique em outra linha → pergunta se quer descartar.
12. **Inativar** a cera → some da lista; marque **Mostrar inativas** → aparece em cinza; **Reativar**.
13. Use **Buscar** (`alcool`/`cera`, sem acento funciona), os filtros de unidade e `Ctrl+N`, `Ctrl+S`, `Ctrl+F`.

## Aparência e persistência
14. `Ctrl+T` (ou botões Claro/Escuro no menu) alterna o tema; feche e abra: o tema é lembrado.
15. Feche e abra o app: os dados continuam lá.
16. Abra o app **antes** de rodar o migrador num banco novo → mensagem pedindo o migrador (o app não cria nem altera o banco).

## O que NÃO foi verificado
- Nada contra SQL Server/Azure SQL (scripts `mssql` escritos, ainda não executados num servidor).
- Execução em outras distribuições; o executável depende da glibc da máquina onde foi gerado.
