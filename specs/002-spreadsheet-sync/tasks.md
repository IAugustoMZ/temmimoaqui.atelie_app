# 002 · Tasks
- [x] `.ods` reader/writer for the `MatériasPrimas` tab (surgical edit, verify, atomic swap) + tests
- [x] Planner / apply / verify (conflicts, inactive, invalid rows, capacity) + tests
- [x] Interactive CLI (`atelie.cli.sincronizar`) with backups, `--simular`, lock-file check + tests
- [x] Smoke test on copies of the owner's real spreadsheet and database (originals untouched)
- [x] Build executable (`scripts/build_exe.sh` → `dist/TemMimoAtelie-sincronizar`) and manual test script (`docs/testing/roteiro-sincronizacao.md`)
- [ ] Owner manual test with the real spreadsheet, including re-importing the result into Google Sheets
- [ ] Open question: does Google Sheets keep formats/formulas when the `.ods` is imported back (Replace spreadsheet)? NOT verified
