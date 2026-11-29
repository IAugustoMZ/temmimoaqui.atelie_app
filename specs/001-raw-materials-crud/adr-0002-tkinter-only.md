# Decision: Everything runs from Tkinter (supersedes the web/API direction)

- **Status:** Accepted by the owner, 2026-11-29
- **Dossier:** `specs/001-raw-materials-crud/`

## Context
The earlier technical direction (React, FastAPI, SQLAlchemy/Alembic, SQL Server, Azure Container
Apps) was a different idea. The owner withdrew it and asked for a local Tkinter app that replaces
the cost spreadsheet. The PDF carrying that direction was deleted.

## Decision
Python + Tkinter desktop app with a local SQLite database stored outside the repository.
No web frontend and no API. Layers: `ui` → `services` → `data` → database.
Data access stays portable to Azure SQL (SQL Server): reads only through views, writes only
through procedures, every write is a transaction, and migrations run only through a separate
migrator used by one authorized user. Each migration exists in `sqlite` and `mssql` dialects.

## Consequences
- SQLite has no roles or stored procedures: locally the rules are enforced by an authorizer and
  emulated procedure files; this is a guardrail, not access control. Real enforcement is the
  Azure SQL role setup (`db_app`: SELECT on views, EXECUTE on procedures; DENY on tables/DDL).
- The `mssql` scripts are only trusted after being run against a real SQL Server.
- Each feature ends with a generated executable for the owner to test (see `CLAUDE.md`).
- `specs/000-sdd-foundation/framing.md` still links the deleted PDF; it is left unchanged
  because its G1 approval is bound to a recorded hash.
