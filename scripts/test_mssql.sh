#!/usr/bin/env bash
# Executa as migrations `mssql` num SQL Server em Docker e roda o smoke test (papéis, procedures, negações).
# Ao rodar este script, VOCÊ aceita a licença (EULA) da imagem mcr.microsoft.com/mssql/server.
# Baixa ~1,6 GB na primeira vez. Remove o contêiner ao final.
set -euo pipefail
cd "$(dirname "$0")/.."
NOME=atelie-mssql-test; SENHA='Atelie#Teste2026'; IMG=mcr.microsoft.com/mssql/server:2022-latest
docker rm -f $NOME >/dev/null 2>&1 || true
trap 'docker rm -f $NOME >/dev/null 2>&1 || true' EXIT
docker run -d --name $NOME -e ACCEPT_EULA=Y -e MSSQL_SA_PASSWORD="$SENHA" $IMG >/dev/null
SQLCMD=(docker exec -i $NOME /opt/mssql-tools18/bin/sqlcmd -C -S localhost -U sa -P "$SENHA" -b -I)
for i in $(seq 1 60); do "${SQLCMD[@]}" -Q "SELECT 1" >/dev/null 2>&1 && break; sleep 2; done
"${SQLCMD[@]}" -Q "CREATE DATABASE atelie_teste"
for f in src/atelie/data/migrations/mssql/*.sql; do echo "-> $f"; "${SQLCMD[@]}" -d atelie_teste < "$f"; done
"${SQLCMD[@]}" -d atelie_teste < scripts/mssql/roles.sql
"${SQLCMD[@]}" -d atelie_teste < scripts/mssql/smoke.sql
