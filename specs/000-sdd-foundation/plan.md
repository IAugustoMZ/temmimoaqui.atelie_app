# 000 · Product SDD foundation — G4 plan

**Status: proposed; implementation awaits G4 approval.**

## Files to create or change

- `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.agents/skills/`, `.claude/skills/`: shared rules,
  phase skills and generated/discoverable adapters.
- `harness/constitution.md`, `lifecycle.md`, `gates.md`, `contracts.md`, `kinds.yaml`,
  `checks.yaml`, `templates/` and usage/security guidance: product process and contracts.
- `tools/sdd/`, `pyproject.toml`, dependency lock file: selectively adapted CLI and domain.
- `tests/sdd/`: lifecycle, approval, digest, bootstrap, CLI and adapter tests.
- `specs/000-sdd-foundation/dossier.yaml`, `specs/README.md`: migrate bootstrap record and
  create the status index without losing the original JSON record or approval history.
- `.pre-commit-config.yaml`, `.github/workflows/`: local and CI checks for SDD consistency;
  CI does not deploy or provision cloud infrastructure.
- `docs/architecture/decisions/`, `README.md`: accepted decision record and operating guide.

## Steps

1. Inventory reference SDD dependencies, reusable files and tests; document the boundary and
   licensing/provenance. Validate that no research-only imports remain in the selected surface.
2. Define product lifecycle, kind profiles, contracts, templates and bootstrap migration; test
   G1 evidence preservation and phase ordering.
3. Adapt gate state, digests, decisions and phase-opening code; test approval, staleness,
   reopening, collisions and failure cases.
4. Adapt verification and status/context/todo/check/sync, with isolated integration tests.
5. Create canonical skills and vendor adapters; test parity, validate skills and check discovery
   in installed CLIs where feasible.
6. Add local/CI checks and documentation. Exercise a disposable dossier from intake through
   G5, then review evidence and prepare G9. Do not create real product work in this dossier.

## Budget

Agent effort: implementation and review of the adapted SDD. Compute: local tests only; no paid
compute planned. Paid API and cloud resources: none planned.

## Risks

- Reference code is research-coupled: map dependencies before copying and replace unsuitable
  components; preserve the behavioral contracts if selective reuse is infeasible.
- Incorrect gate hashing can invalidate legitimate approval or miss changes: document exact inputs
  and test mutations, reopening and stale dependencies.
- Vendors differ in skill discovery and sandbox permissions: use canonical files, adapters and
  a documented direct-read fallback; report actual tested versions.
- Bootstrap predates the CLI: preserve source evidence and test its migration; do not claim an
  interactive approval occurred.
- Human gates can slow small work: use concise artifacts while retaining approved gate ordering.
