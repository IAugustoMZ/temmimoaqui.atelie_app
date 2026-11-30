# 003 · Products and recipes (produtos e receitas) — spec

Status: **approved by the owner (G4) on 2026-11-29** — see `dossier.json`.

Source: spreadsheet tabs `Produtos` (name, type), `Composições` (recipe lines; kits have their own
block), `Apresentações` (packaging), `CustosProdutos` (cost, indirect %, profit %, suggested price)
and `Configurações` (rounding step, R$ 0,50). The owner builds and edits products in the app;
the spreadsheet is read once to import the current 13 products (P15).

## Rules taken from the spreadsheet (the app must reproduce them)
- **Recipe line cost** = quantity × unit price of the raw material (pack price ÷ items in pack).
- **Base cost** (`custo básico`): base product = sum of its raw-material lines; kit = sum of its lines,
  where a line is a raw material **or another product**. A product used inside a kit counts by its
  **base cost** (no packaging, no margin).
- **Packaging cost** = sum of its packaging lines (raw material × quantity). Packaging of a product is
  never part of the cost of a kit that contains it.
- **Total materials** = base cost + packaging cost.
- **Suggested price** = total materials ÷ (1 − indirect% − profit%), rounded **up** to a multiple of the
  rounding step. Indirect % and profit % belong to each product (no global value).
- **No price** ("receita pendente") when total materials ≤ 0 (empty recipe).
- **Net profit** = price − total materials − price × indirect%. **Real margin** = net profit ÷ price.

## Behaviors
| ID | When | Then |
|----|------|------|
| P1 | Open "Produtos e receitas" | Left: list (name, type, status chip) with text search, type filter (Todos / Produto-base / Kit) and "show inactive". Right: detail of the selected product. Empty state invites creating the first product. |
| P2 | Select a product | Detail shows tabs **Receita** and **Embalagem**, and an always-visible summary: base cost, packaging, total materials, indirect %, profit %, net profit, real margin and the **suggested price** highlighted. Pending recipe shows "▲ Receita pendente" and no price. |
| P3 | Create product (name, type, indirect %, profit %) | Saved in one transaction, appears in the list, recipe empty (pending). |
| P4 | Name empty/short; type unknown; indirect or profit < 0 or not a number; indirect + profit ≥ 100% | Not saved; message in Portuguese next to the field. Percentages accept `20`, `20,5`, `20%`; up to 2 decimals (stored as basis points). |
| P5 | Name equal to another product (ignoring case/accents/spaces), even inactive | Not saved; says it exists (and whether inactive, offering to reactivate). |
| P6 | Edit product and save | Version checked (optimistic concurrency); stale version rejected with message to reload; nothing changes. Changing type from kit to base is refused while it has product lines. |
| P7 | Add recipe line (component + quantity) | Component picker lists active raw materials (name and unit) and, for kits only, active products; searchable. Quantity > 0, up to 3 decimals (`0,033`). Cost and totals update at once. |
| P8 | Add a component already in the recipe | Not duplicated: asks to edit the quantity of the existing line instead. |
| P9 | A base product receives a product as component, or a kit would contain itself directly or through other kits | Refused with a clear message (no cycles). |
| P10 | Edit quantity / remove a recipe line | Saved atomically, version bumped, summary recalculated. |
| P11 | Add / edit / remove packaging line (raw material, quantity, label "Individual" or "Kit") | Same rules as P7–P10 (no products as packaging); packaging cost updates the summary. |
| P12 | A raw material used in a recipe changes price/items/unit (feature 001) | Next time the product is opened or the list refreshed, cost and price reflect it. Nothing is stored: cost and price are always computed. |
| P13 | Inactive raw material already in a recipe | Still counts in the cost (as in the spreadsheet), shown with "inativa" tag; cannot be added to new lines. |
| P14 | Inactivate a product used by an active kit | Refused, listing the kits. Otherwise inactivated (hidden unless the toggle is on); reactivation allowed. No hard delete. |
| P15 | Import from the spreadsheet (`TemMimoAtelie-sincronizar --importar-produtos`, after the raw-material sync) | Creates products that do not exist by name key (type, indirect %, profit %, recipe, packaging). **Never** updates or deletes an existing product and never writes the spreadsheet. Lines whose raw material or product cannot be found are skipped and reported; repeated identical lines are summed and reported. Running it twice changes nothing the second time. |
| P16 | Rounding step | Footer of the product list: "Arredondar preços para cima, em múltiplos de R$ [0,50] [Aplicar]" (there is no Configurações page yet). Default R$ 0,50, validated > 0; applying it recalculates every price. |
| P17 | Golden test | The 13 current products' suggested prices computed by the app equal the spreadsheet's (R$ 15,00, 42,00, 32,00, 46,50, 70,00, 27,50, 34,50, 82,00, 85,00…). Any difference blocks the delivery and is reported. |
| P18 | A write fails midway | Nothing persisted (same transaction guarantees as 001). |
| P19 | Menu | "Embalagens" disappears from the side menu (packaging lives in the product page). "Preços e lucro", pedidos, clientes stay "em breve". |

## Out of scope
Two-way sync of products with the spreadsheet; the "Preços e lucro" comparison page; price history per
product; orders, clients, catalogue/website; labour tracking beyond the indirect % per product.
