# 002 · Plan

- `src/atelie/sync/ods.py` — reads/writes the tab. Reading uses `xml.etree` on `content.xml`
  (handles `number-rows-repeated`/`columns-repeated`). Writing is a string-level edit of just the
  target `<table:table-row>`s (ElementTree would rewrite namespace prefixes of the whole file), then
  a re-read check before the atomic swap. Styles for link/blank cells are learned from the tab itself.
- `src/atelie/sync/sincronizador.py` — pure planning (`montar_plano`), `aplicar`, `conferir`.
  Reuses `domain.validar` (same rules as the app) and writes to the database **only** through
  `MateriaPrimaService` (procedures, transactions, history, optimistic version).
- `src/atelie/cli/sincronizar.py` — interactive terminal flow; `input`/`print` injectable for tests.
- Why no sync state/base snapshot: the sheet has no "last modified" per row, so conflicts are
  resolved by a fixed preference (`--prefere`, default database); backups of both sides are taken first.
  Revisit (e.g. a base snapshot for three-way merge) if the wrong side wins too often.
- Why `.ods` only: the owner's Google export; editing `.xlsx` through a library would rewrite the whole
  ~20-tab workbook (formulas, forms, formats). Surgical XML edit keeps everything else intact.
- Executable: `scripts/build_exe.sh` also builds `dist/TemMimoAtelie-sincronizar` (terminal program, like the migrator).
- No schema change; nothing to port to SQL Server (no new SQL).
