# Tem Mimo Aqui Ateliê — regras do agente

Regras permanentes do dono do projeto. Complementam o harness SDD em `specs/` e `docs/planning/`.

## Entrega de cada funcionalidade do app desktop (Tkinter)

- **Toda funcionalidade do app desktop termina com um executável Tkinter gerado para o dono testar.**
  Uma tarefa só está "pronta" quando `scripts/build_exe.sh` produz o executável em `dist/` e ele abre com o banco local.
- Ao entregar, informar: caminho do executável, versão/commit, como abrir, o que testar e o que NÃO foi verificado.
- O plano e as tarefas (`tasks.md`) de cada feature incluem a tarefa "gerar executável + roteiro de teste manual".

## Banco de dados local

- O banco SQLite local **nunca é versionado**. Fica fora do repositório (`$XDG_DATA_HOME/tem-mimo-aqui/`,
  sobrescrevível por `ATELIE_DB_PATH`) e `.gitignore` bloqueia `*.db`, `*.sqlite*`, `dist/` e `build/`.
- Todo acesso a dados deve ser portável para Azure SQL (SQL Server):
  - migrations rodam **somente** pelo migrador, executado por um único usuário autorizado; o app nunca altera o schema;
  - o app lê **somente por views** e escreve **somente por procedures** (nunca direto nas tabelas);
  - toda operação de escrita é uma transação (tudo ou nada);
  - cada migration existe nos dois dialetos (`sqlite` e `mssql`) com o mesmo contrato.
- Dados reais (planilha, clientes, preços) não entram no repositório; fixtures de teste são fictícias.
