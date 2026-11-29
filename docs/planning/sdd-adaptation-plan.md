# SDD adaptation plan for Tem Mimo Aqui

Status: initial proposal, 2026-11-02. The owner's later G1 decision supersedes this document
where they differ, particularly on human-approved, one-phase-at-a-time gates. See the
[dossier](../../specs/000-sdd-foundation/framing.md) and its proposed G4 artifacts. The
commands, gates and skills below do not exist yet.

## Sources and boundaries

- Technical direction (owner decision, 2026-11-29): a local Tkinter desktop app with SQLite, see `specs/001-raw-materials-crud/adr-0002-tkinter-only.md`. The earlier PDF (React/FastAPI) was withdrawn and deleted.
- Local reference: `/mnt/AdditionalData/phd_repos/full_maitenance_copilot`, in particular
  `AGENTS.md`, `harness/how-it-works.md`, `harness/gates.md`, `harness/contracts.md`,
  `harness/templates/` and `.agents/skills/`.
- The PDF is a decision source, not a complete functional specification. Its example entities,
  TypeScript/Vite and single production image are suggestions; screens, fields, costing formulas
  and operating rules still need discovery. Its architecture and local-first sequence are
  established direction. Record deviations explicitly.
- This branch focuses on the SDD foundation. It does not build the management app or provision
  Azure. Production infrastructure and deployment require local acceptance and explicit
  authorization as stated in the brief.

## What to adapt from the reference

Keep the numbered dossier per change, actionable tasks, behavior-to-verification table,
traceable decisions, phase-specific guidance, status/context commands, verification evidence,
and content-bound approvals that become stale when material changes. Preserve audit history
when a decision is reopened. Apply gates in proportion to the change and clearly report what
was actually checked.

Replace the research catalogue and thesis-fit dialogue with business outcomes and user
workflows. Replace the experiment, literature and article kinds with product work. Remove
thesis, scholarly claims, adviser, GPU, publication and research-panel machinery. Do not copy
the research CLI or agent hooks wholesale: inspect reusable modules and their dependencies,
then port only behavior with tests and product-specific contracts. Avoid mandatory separate
agents, branch switching or interactive approvals for every minor change; respect the user's
instructions and tool environment. A human decision can be recorded from an explicit instruction
in the conversation; an agent must not invent one.

## Proposed lifecycle

| Stage | Output and exit condition | Decision authority |
|---|---|---|
| Intake | `dossier.yaml` and `framing.md`: problem, business outcome, kind, scope, source and unknowns. | Agent drafts; owner resolves material business choices. |
| Specify | `spec.md`, `plan.md`, `tasks.md`: workflows, acceptance criteria, behavior table, data and failure cases, verification, impact and dependencies. ADRs for consequential decisions. | Agent proceeds on reasonable assumptions; owner decides unresolved product choices. |
| Build and verify | Implementation, tests and documentation; record commands, outcomes and limitations against the current revision. | Automated checks provide evidence; agent fixes failures. |
| Review and integrate | Review acceptance criteria and risks, update docs and record outcomes or outstanding issues. | Owner accepts when their acceptance is required; otherwise report completion and evidence. |
| Local MVP acceptance | Reproducible local system and owner-reviewed evidence satisfy the PDF's functional, data persistence, concurrency, migration, error and restart criteria. | Owner explicitly accepts the local MVP. |
| Azure authorization | Separate release dossier with cost, identity, security, backup and deployment readiness. | Owner explicitly authorizes Azure provisioning and first deployment after local acceptance. |

Local acceptance and Azure authorization are distinct: completing a feature or passing CI does
not authorize `terraform apply`, resource creation or deployment. Drafting and validating
infrastructure locally is permitted by the brief. Do not present a plan as a deployed system.

## Dossier kinds and artifacts

Start with `feature` (business behavior), `foundation` (developer tooling, architecture or SDD),
and `release` (local acceptance or eventual Azure release). The same core lifecycle applies;
kind-specific checklists and checks add only relevant requirements. A small fix may use a concise
dossier with the same traceability, not a full ceremonial process. A release cannot bypass the
two explicit gates above.

```text
AGENTS.md                         entry point and local-first rules
harness/                          constitution, lifecycle, kinds, contracts and checklists
harness/templates/                framing, spec, plan, tasks, review and ADR templates
.agents/skills/                   product-focused agent workflows
specs/README.md                   index and current status
specs/NNN-slug/                   dossier.yaml, framing.md, spec.md, plan.md, tasks.md, review.md
docs/architecture/decisions/      decision records and index
docs/reference/                   source documents
tools/sdd/ and tests/             small CLI and its tests, if implemented
```

Each behavior row should name an ID, trigger, expected behavior and verification. Tasks should
name an owner, exact affected paths or deliverable, and an observable done condition. Record
assumptions separately from decisions, including their source. Track changes to a previously
accepted specification and invalidate affected approval or verification evidence; do not delete
history. Define precisely which files are hashed and how evidence is recorded before claiming
machine enforcement. Record business decisions in plain language; use Portuguese for user-facing
business terminology and agree on the language of technical documents during bootstrap.

## Skills to create

| Skill | Trigger | Expected result |
|---|---|---|
| `product-start` | New work or resume request | Map to a business outcome, identify kind, existing dossier, scope and open questions. |
| `product-specify` | Define a feature or foundation change | User flows, examples, behavior/test table, edge cases, tasks and decision drafts. |
| `product-build` | Implement a sufficiently specified change | Incremental implementation, targeted tests and documentation, with recorded evidence. |
| `product-review` | Review a dossier or change | Check behavior, usability, security, data integrity and evidence; report findings and unresolved decisions. |
| `local-acceptance` | Prepare the complete local MVP for owner acceptance | Reproducible Compose, functional and restart checks, migration evidence and clear acceptance report. |
| `azure-release` | Prepare a future Azure release | Enforce both authorizations; validate identity, costs, networking, migration and recovery plans before any actual action. |
| `write-adr` | Consequential or reversed decision | Record context, decision, alternatives, consequences and links; distinguish proposed from accepted. |
| `docs-upkeep` | Change affects user or developer guidance | Update affected docs and link decisions, specifications and operations. |

Add specialized costing or inventory skills only after real workflows show repeated need. Skills
must reference actual files and commands and be validated in the target environment; do not
claim a skill or hook is installed until it exists and works. `.claude/` adapters are optional
and should be generated only if that environment is used.

## Checks and domain constraints

- SDD checks: unique IDs, valid dossier metadata and kind, required sections, behavior table,
  actionable tasks, valid links, correct gate ordering and stale evidence. Test failure cases,
  including modified specs, missing evidence and blocked releases. Checks must distinguish
  warnings from blocking failures and give actionable messages.
- Application checks once implemented: frontend lint/typecheck/build; backend lint/typecheck and
  tests; API and UI flows; Decimal/SQL numeric cost calculations; validation and failure handling;
  concurrent edits; SQL Server migrations on empty and populated databases; restart and volume
  persistence. Select the relevant checks for each change and record actual results.
- Architecture (2026-11-29): Tkinter desktop app, local SQLite, no web/API layer. Database access
  stays portable to Azure SQL: reads through views, writes through procedures, transactions, and
  migrations run only by one authorized user (never at application startup).
- CI should validate without cloud publication on pull requests; future release workflows use
  OIDC and separate migration permissions. Explicitly prevent untrusted pull requests from
  obtaining deployment credentials.

## Implementation sequence

1. Bootstrap the human-readable process: `AGENTS.md`, constitution, lifecycle, kinds, templates,
   spec index, ADR index and a short usage guide. Create a `foundation` dossier for the SDD itself,
   using the new templates; document bootstrap assumptions and the exception that the harness is
   being created by the work it governs.
2. Create and validate the core skills (`product-start`, `product-specify`, `product-build`,
   `product-review`, `write-adr`, `docs-upkeep`), followed by the local acceptance and Azure
   release skills. Walk a sample dossier through the workflow and remove broken references.
3. Define a minimal CLI contract and implement only useful features: `new`, `status`, `context`,
   `check`, `verify` and `todo`; add evidence/approval recording and reopening only with clear
   authority rules and tests. Reuse reference code selectively after dependency and license review.
   Initially, documented manual operation is acceptable; do not claim checks exist prematurely.
4. Add automated checks to CI, then pilot with a local-development foundation dossier and a
   small end-to-end product feature. Verify that ordinary fixes remain practical and that changed
   evidence is detected. Update the workflow based on the pilot.
5. Through subsequent dossiers, discover the domain and implement the local MVP, then perform
   local acceptance. Prepare Azure work only in a separate, explicitly authorized release phase.

## Decisions and open questions for product discovery

Before specifying the first business feature, determine which workflows and screens matter first;
which materials, units, suppliers, purchases and products are tracked; recipe quantities and
yield; cost calculation and rounding rules; how purchase price changes affect historical costs;
deletion and concurrent-edit behavior; and whether pricing, inventory balances or photos are
in the MVP. These are not defined by the PDF and must not be silently invented. Confirm the
owner's preferred technical-document language and whether the initial CLI should be ported or
built minimally after the manual workflow is piloted. Before Azure, also decide SQL quota
exhaustion behavior, recovery objectives and budget, and validate the shared-account setup.
