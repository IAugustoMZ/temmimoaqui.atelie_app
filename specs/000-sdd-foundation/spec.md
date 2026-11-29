# 000 · Product SDD foundation — G4 specification

**Status: proposed; G4 is not approved.** G1 is recorded in `dossier.json` as a manual
bootstrap exception. No proposed code, agent instructions or automation exists yet.

## Scope

Build a product-oriented SDD harness, its local CLI, shared skills and cross-agent adapters.
Adapt reusable reference code, tests, templates and documentation where they fit; remove
research-specific dependencies. The only governed application is the SDD itself. Product
implementation, infrastructure, deployments and business-domain features are outside this
dossier. Preserve the business brief's local-acceptance and Azure-authorization boundary in
the SDD's guidance for future work.

## Behaviours

| Id | When | The system shall | Verified by |
|---|---|---|---|
| B1 | A user starts an SDD change | Create a unique numbered dossier with metadata and framing only, and identify its kind and next gate. | New-dossier integration test |
| B2 | An earlier applicable gate is pending, failed or stale | Refuse to open a later phase or approve a later gate, explaining the blocker. | Gate-order and stale-predecessor tests |
| B3 | An agent requests the next phase | Create only the applicable next phase's templates after its predecessors pass, without overwriting existing files. | Phase-opening integration tests |
| B4 | The owner approves or rejects a human gate | Record the owner, time, gate, decision and content digest with an audit history; agent instructions prohibit the agent from making that decision. | Approval, rejection and history tests; instruction review |
| B5 | Approved phase content changes materially | Mark its approval and dependent gates stale until the owner reapproves, preserving history. | Digest and downstream invalidation tests |
| B6 | A specification is reviewed | Require actionable outstanding tasks and a behavior table mapping triggers and outcomes to verification before approval. | Template and malformed-spec tests |
| B7 | The build is verified | Run the applicable local checks and report failures and evidence bound to the verified inputs. | Passing/failing verification and stale-evidence tests |
| B8 | A dossier is inspected | Show its kind, gate states, next action and outstanding owner and agent tasks. | Status, context and todo tests |
| B9 | A reviewer changes approved work or reopens a gate | Record the reopening and invalidate the affected gate and later evidence without deleting history. | Reopening and audit tests |
| B10 | An agent loads repository guidance | Provide shared rules and phase skills through supported vendor entry points without divergent policy copies. | Adapter consistency tests and file review |
| B11 | The SDD describes local acceptance or Azure release | Require explicit local MVP acceptance and separate owner authorization before first provisioning or deployment, as in the brief. | Gate and release-guidance tests |
| B12 | The bootstrap dossier is imported | Preserve the actual chat-based G1 record and digest and do not invent earlier CLI commands, approvals or verification. | Bootstrap migration test |

## Interfaces and data contracts

The proposed CLI is `python -m sdd` (packaged as `sdd` when installed), with `new`, `status`,
`context`, `open`, `todo`, `check`, `verify`, `approve`, `reject`, `reopen` and `sync`.
Exact arguments, exit codes, artifacts hashed and check selection will be specified in
`harness/contracts.md` during the build and tested as public interfaces. `new` creates only
`dossier.yaml` and `framing.md`; `open` opens one phase. Gate status is computed from recorded
evidence and current content; status must never infer approval merely from a file's existence.

Proposed kinds: `feature`, `foundation` and `release`; all use G0 context, G1 framing,
G4 specification, G5 build verification and G9 integration. G0 is automatic; G1, G4 and G9
are owner decisions, and G5 is machine verification. `release` adds separate local acceptance
and Azure authorization decisions where applicable; neither a G5 pass nor a G9 approval alone
grants Azure authority. Each kind's profile defines artifacts, checks and applicable gates.

Metadata is versioned YAML containing identity, kind, created date and append-only decision,
verification and reopening records. Approval digests cover the normalized bytes of the gate's
named artifacts; define this set, normalization and any checkbox exceptions explicitly before
implementation. Approved-content changes and failed prerequisites invalidate downstream status.
Terminal-only owner decision commands should require interactive confirmation as in the
reference. This is an error-prevention measure, not proof of identity: prompts and instructions
cannot prevent a determined actor or an uncooperative agent from bypassing them.

## Design

Use the reference's existing SDD domain, use cases, CLI and tests as the starting point, after
mapping dependencies and removing research-specific modules and concepts. Organize adapted code
under `tools/sdd/` and tests under `tests/sdd/`; keep gate calculation independent of CLI and
filesystem. Store workflows, gate profiles, checks and templates in `harness/`. Keep canonical
agent instructions in `AGENTS.md` and canonical skills in `.agents/skills/`; generate or check
the Claude-compatible mirror rather than maintaining separate policies. `CLAUDE.md` and
`GEMINI.md` load shared instructions; Copilot CLI and OpenCode use their documented supported
shared entry points. Check the current official vendor docs at implementation time and record
versions and discovery limitations. A fallback directs any unsupported agent to read the shared
instructions and skill files directly.

Proposed skills cover starting, framing, specification, build, gate review and integration,
plus ADRs and documentation upkeep; release-specific guidance may be a skill if it is needed to
enforce the owner's decisions. Use reference skill content where applicable, rewritten for product
work. No vendor-specific skill may weaken a canonical gate. Do not rely on any one vendor's
hooks as the sole protection for shared workflow rules.

## Guardrails and existing dossiers

Only the owner approves, rejects or reopens human gates; agents prepare and present the evidence.
Applicable earlier phases must pass before later artifacts are opened. No governed build files
change before G4. Proposed pre-commit and CI checks report missing phases, malformed artifacts
and stale evidence; any optional agent-specific guard is supplementary. User instructions and
platform permissions still apply. Human judgment, actual authorization and security cannot be
proved by these checks. Avoid destructive migrations and never silently overwrite user files.

This repository has only bootstrap dossier 000. Its JSON and chat approval require an explicit,
tested migration to the new metadata format, preserving both framing digests and the original
chat decision. No automated G1 approval may be manufactured. No Indusyn dependency exists.

## Validation plan

Map B1–B12 to tests above. Use temporary repositories for lifecycle, digest, CLI and adapter
tests, including malformed data, collisions, stale approvals, omitted evidence, and refusal
paths. Test the local suite without live cloud resources. Validate skills and adapter parity;
check installed CLI discovery when available and report missing tools and untested live behavior.
`sdd verify 000` should pass the applicable local suite only on the actual implementation and
its current inputs; its result must not be fabricated during bootstrap. Review links and the
README, and demonstrate phase-order enforcement with a disposable sample dossier.

## Decisions (ADRs)

The [proposed decision record](adr-0001-product-harness.md) describes reuse, shared instructions,
the one-phase gate model and the bootstrap exception. It is proposed, not accepted. G4 review
must decide whether these guardrails and the release decision model are acceptable before build.
