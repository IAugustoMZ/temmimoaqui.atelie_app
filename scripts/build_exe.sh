#!/usr/bin/env bash
# Gera os executáveis Linux em dist/: TemMimoAtelie (app), TemMimoAtelie-migrar (migrador)
# e TemMimoAtelie-sincronizar (sincroniza matérias-primas com a planilha .ods e importa os produtos dela).
# Regra do projeto: toda funcionalidade do app termina com este build para o dono testar.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "==> Testes"
PYTHONPATH=src python3 -m unittest discover -s tests -t . 2>&1 | tail -4

echo "==> PyInstaller (em .build-deps, sem tocar no sistema)"
python3 -m pip install --quiet --upgrade --target .build-deps pyinstaller
PYI=(env PYTHONPATH=.build-deps python3 -m PyInstaller)

DADOS=(
  --add-data "src/atelie/data/migrations:atelie/data/migrations"
  --add-data "src/atelie/data/sqlite_procs:atelie/data/sqlite_procs"
  --add-data "src/atelie/ui/assets:atelie/ui/assets"
)
rm -rf build dist *.spec
echo "==> App"
"${PYI[@]}" --noconfirm --onefile --name TemMimoAtelie --paths src "${DADOS[@]}" scripts/entry_app.py >/dev/null
echo "==> Migrador"
"${PYI[@]}" --noconfirm --onefile --name TemMimoAtelie-migrar --paths src "${DADOS[@]}" scripts/entry_migrar.py >/dev/null
echo "==> Sincronizador"
"${PYI[@]}" --noconfirm --onefile --name TemMimoAtelie-sincronizar --paths src "${DADOS[@]}" scripts/entry_sincronizar.py >/dev/null

{ echo "commit: $(git rev-parse --short HEAD 2>/dev/null || echo n/a)$(git diff --quiet 2>/dev/null || echo ' (+alterações locais)')"
  echo "gerado em: $(date '+%Y-%m-%d %H:%M')"; } > dist/VERSAO.txt
cp docs/testing/roteiro-materias-primas.md dist/ROTEIRO-DE-TESTE.md
cp docs/testing/roteiro-sincronizacao.md dist/ROTEIRO-SINCRONIZACAO.md
cp docs/testing/roteiro-produtos.md dist/ROTEIRO-PRODUTOS.md
ls -la dist
