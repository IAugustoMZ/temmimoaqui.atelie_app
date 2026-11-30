# 003 · Plan

Same layers and rules as 001: `domain` → `services` → `data` (views for reads, procedures for writes) →
SQLite; `ui` talks only to services; migrations only by the migrator; every write is one transaction;
every object exists in both dialects (`sqlite`, `mssql`) with the same contract.

## Data (migration `0002_produto`, both dialects)
- Tables
  - `t_produto`: id (uuid text), nome, nome_chave (unique), tipo (`base`|`kit`), indiretos_bp,
    lucro_bp (basis points, `CHECK` 0..9999 and sum < 10000), ativo, versao, criado_em, atualizado_em.
  - `t_produto_componente`: id, produto_id, materia_prima_id **or** produto_componente_id (`CHECK`
    exactly one), qtd_milesimos > 0, unique (produto_id, materia_prima_id) and (produto_id, produto_componente_id).
  - `t_produto_embalagem`: id, produto_id, apresentacao (`individual`|`kit`), materia_prima_id, qtd_milesimos > 0,
    unique (produto_id, materia_prima_id, apresentacao).
  - `t_configuracao`: chave, valor_inteiro (rounding step in centavos, key `arredondamento_centavos`, default 50).
- Views: `v_produto`, `v_produto_componente` (joined with name/unit/unit price of the component, active
  flag), `v_produto_embalagem`, `v_configuracao`.
- Procedures: `usp_produto_criar/_atualizar/_inativar/_reativar`, `usp_produto_componente_adicionar` /
  `_alterar` (quantity) / `_remover`, `usp_produto_embalagem_adicionar` / `_alterar` / `_remover`,
  `usp_configuracao_definir`. (Split into add/change so that "already in the list" is an explicit error, P8.) Child procedures take `produto_id` + `versao_esperada` and bump the product
  version. Cycle check (P9) and "used by an active kit" (P14) are conditions inside the procedure;
  the SQLite procedure runner got a new directive `--@ proibe CODE` (the statement must return no row);
  the mssql counterpart is an `IF EXISTS ... THROW`. Error codes use the `PR_` prefix; the schema version expected by the app is now 2.
- Why not cost views in SQL: costs need recursion over kits and exact rational arithmetic; they stay in
  `domain/custos.py` (pure, tested), fed by the views. Nothing computed is stored.

## Domain
- `domain/produto.py`: validation (name, type, basis points parsing/formatting, sum < 100%), `chave_nome`
  reused from raw materials.
- `domain/custos.py`: `Fraction`-based exact arithmetic (no float): line cost, base cost with kit recursion
  (cycle-safe, memoised), packaging, total, price `ceil(total ÷ (1 − (i+l)/10000) ÷ step) × step`,
  net profit, margin. Returns centavos (int) plus the status.

## Service and UI
- `services/produto_service.py`: list, `detalhe(id)` (loads components, packaging and raw-material prices once,
  calls `custos`), CRUD, setting. Error codes → Portuguese messages like 001.
- `ui/pagina_produto.py`: master-detail from the prototype `page_produtos`; tabs Receita / Embalagem; the rounding step lives in the list footer;
  component picker = searchable `ttk.Combobox`; quantity entry with the 001 quantity parser; shortcuts
  Ctrl+N, Ctrl+S, Ctrl+F; works in light and dark theme. `app.py`: `DISPONIVEIS += produtos`; remove
  "Embalagens" from `NAV`.
- Packaging in the product page (not a separate page): the owner thinks "product → recipe → packaging → price"
  in one place; a separate page would force reselecting the product and hide the price effect.

## Import (P15)
- `sync/ods.py`: add a read-only `ler_aba(caminho, aba)` returning rows of text/numeric values (formula results).
- `sync/importar_produtos.py`: reads `Produtos`, `Composições` (both blocks), `Apresentações`,
  `CustosProdutos` (cols F, G → basis points, rounded from the stored fraction), resolves `MP • name` and
  `Produto • name` by name key, builds a plan, applies through `ProdutoService`.
- `cli/sincronizar.py`: flag `--importar-produtos` (runs after the raw-material sync, same folder search,
  `--simular` supported). A DB backup is made before writing, like the sync.

## Tests
- Domain: unit tests with fictitious numbers + property-style checks (price ≥ cost, multiple of step).
- Golden (P17): fictitious recipe reproducing the spreadsheet's arithmetic **and** a local-only check script
  that reads the owner's real `.ods` from `~/Downloads` (skipped when absent; the real data never enters the repo).
- Data/contract: procedure rollbacks, version conflict, cycles, in-use inactivation, dialect parity test
  extended to the new objects; `scripts/test_mssql.sh` extended (owner runs it).
- UI smoke: open page, create product, add/remove lines, totals shown; no `ui → data` import.

## Delivery
`scripts/build_exe.sh` → `dist/TemMimoAtelie` (page available) and `dist/TemMimoAtelie-sincronizar` (import flag);
manual test script `docs/testing/roteiro-produtos.md` (also copied to `dist/`).
