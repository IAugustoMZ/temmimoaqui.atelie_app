# 001 · Raw materials (matérias-primas) — spec

Source: spreadsheet tab `MatériasPrimas` (columns: material, pack price, items in pack, unit,
price per unit = price ÷ items, purchase link). The owner creates the items in the app; nothing
is imported from the spreadsheet in this feature.

## Behaviors
| ID | When | Then |
|----|------|------|
| B1 | Open "Matérias-primas" | List shows name, pack price, items, unit, unit price (4 decimals), status; search, unit filter, "show inactive". Empty state invites creating the first item. |
| B2 | Create with valid data | Saved in one transaction, appears in the list, price history gets its first row. |
| B3 | Name empty/short, price < 0 or invalid, items ≤ 0, unit unknown, link not http(s) | Not saved; message in Portuguese next to the field. |
| B4 | Name equal to another (ignoring case/accents/spaces), even inactive | Not saved; says it exists (and whether inactive, offering to reactivate). |
| B5 | Edit and save | Version checked (optimistic concurrency); price/items/unit change adds a history row, atomically. |
| B6 | Saving a stale version | Rejected with a message to reload; nothing changes. |
| B7 | Inactivate / reactivate | Row stays (recipes will depend on it); inactive hidden unless the toggle is on. No hard delete. |
| B8 | Price typed as `78,99`, `78.99`, `R$ 1.234,56` | Parsed exactly (integer centavos); more than 2 decimals rejected. |
| B9 | App connection tries a direct table access, DDL or ATTACH | Denied. |
| B10 | A write fails midway | Nothing is persisted. |
| B11 | Schema older/newer than the app expects | App refuses to open and says to run the migrator; the app never migrates. |
| B12 | Toggle theme (Ctrl+T) | Light/dark switch is remembered between runs. |

## Out of scope
Spreadsheet import, recipes, products, packaging, orders, clients, login.
