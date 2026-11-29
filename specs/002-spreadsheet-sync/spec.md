# 002 · Raw materials ↔ spreadsheet sync — spec

Request (owner): a script that asks where the Google spreadsheet is on disk and synchronizes the
raw-materials data between the local database and the spreadsheet, so both end with the same
information. Source: the `.ods` that Google Sheets downloads (File > Download > OpenDocument).

Sheet tab `MatériasPrimas`: row 2 header; data from row 3; A material, B price, C items in pack,
D unit, E unit price (**formula, never overwritten**), F purchase link. Other tabs look this tab
up by name (`VLOOKUP`, range `A3:E986`) and a few by cell, so rows are never moved or removed.

## Behaviors
| ID | When | Then |
|----|------|------|
| S1 | Run without arguments | Asks for a folder or file; accepts quotes/`~`; Enter = `~/Downloads`; wrong path asks again. A folder is searched for the file named like the Google download (`Tem Mimo Aqui · Custos (Google Sheets).ods`, newest wins, own `.backup-` copies ignored). |
| S2 | File is not `.ods`, lacks the tab, is corrupt, or is open in LibreOffice (lock file) | Clear message in Portuguese, nothing changed. |
| S3 | Material only in the sheet | Created in the database through the app service (procedure, transaction, price history). |
| S4 | Active material only in the database | Appended to the first free prepared row of the sheet (column E formula kept). |
| S5 | Same material (name key: no accents/case/extra spaces) with different values | No questions asked: the side given by `--prefere` wins (default: database, the app being the source of truth with price history). The differences and the winner are printed. |
| S6 | Sheet row matches an **inactive** database item | Default (`--prefere banco`): stays inactive, row left as is, not counted as a difference. With `--prefere planilha`: reactivated with the sheet's values. |
| S7 | Invalid sheet row (bad price/qty/unit/link, no name, duplicate name) | Reported with the row number; left untouched; not duplicated into the sheet. |
| S8 | Database item is inactive and absent from the sheet | Not exported (the sheet has no "inactive" notion); reported. |
| S9 | Running | No confirmation prompt (only the path question when not given as an argument): it compares and syncs, printing what it did. `--simular` only shows the plan. |
| S10 | Applying | Backups of the sheet and the database (only the sides that change); database first, then the sheet. |
| S11 | Writing the sheet | Only text of the targeted rows in the `MatériasPrimas` tab changes; the rest of the file is byte-identical; written to a temp file, re-read and checked, then atomically swapped in. |
| S12 | After applying | Both sides are re-read and compared; says "IGUAIS" or lists what still differs (exit code 3). |
| S13 | Run again right after | Nothing to do; sheet bytes unchanged. |

## Out of scope
Deleting from either side (the app only inactivates), `.xlsx` input, other tabs (products,
compositions, orders), and syncing with Google Sheets online (the file is exchanged by download/import).
