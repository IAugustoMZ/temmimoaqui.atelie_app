# temmimoaqui.atelie_app
This is the repository of the management app of the "Tem Mimo Aqui" app

The product is a **local desktop app (Python + Tkinter + SQLite)** that replaces the cost spreadsheet.
Everything runs from Tkinter; there is no web frontend or API. The local database is never committed
and all data access is designed to stay portable to Azure SQL. See [CLAUDE.md](CLAUDE.md) for the
standing rules and [specs/001-raw-materials-crud](specs/001-raw-materials-crud/) for the first feature.
The [SDD adaptation plan](docs/planning/sdd-adaptation-plan.md) is an initial proposal; the
[foundation framing](specs/000-sdd-foundation/framing.md) passed G1.

The owner can keep the database and the Google spreadsheet in sync with `TemMimoAtelie-sincronizar`
(see [specs/002-spreadsheet-sync](specs/002-spreadsheet-sync/) and
[the test script](docs/testing/roteiro-sincronizacao.md)).

The **Produtos e receitas** page (recipes, packaging, kits and the suggested price) is described in
[specs/003-products-recipes](specs/003-products-recipes/); its manual test script is
[docs/testing/roteiro-produtos.md](docs/testing/roteiro-produtos.md). The 13 products already in the
spreadsheet are imported once with `TemMimoAtelie-sincronizar --importar-produtos`. This feature adds
migration `0002`, so run `TemMimoAtelie-migrar` before opening the app.
