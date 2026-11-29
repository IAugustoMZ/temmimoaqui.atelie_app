# Proposed decision: Adapt the reference into a shared product SDD

- **Status:** Proposed, pending G4.
- **Date:** 2026-11-02
- **Dossier:** `specs/000-sdd-foundation/`

## Context

The owner wants the reference's human-approved, one-phase workflow for a management product,
usable across CLI agents. The existing harness is coupled to research concepts. The bootstrap
G1 was approved in chat before a local SDD CLI existed.

## Decision

Propose selective reuse of the reference's gate and CLI mechanisms, with product-specific kinds
and one canonical instruction and skill source. Record the bootstrap approval as the historical
chat decision and use owner-controlled commands for later human gates.

## Alternatives considered

- Copy the entire research harness: maximizes reuse but imports thesis-specific gates and tools.
- Rebuild a smaller system: reduces inherited coupling but risks losing tested gate behavior.
- Manual workflow only: starts quickly but cannot automatically detect stale approvals.

## Consequences

Selective adaptation retains tested mechanics but requires dependency analysis and careful
migration. Shared instructions reduce divergence but adapters and vendor discovery need ongoing
checks. Human gates add review time. Terminal confirmation discourages mistakes but is not an
identity or security boundary. The bootstrap decision remains explicitly distinguishable from
later command-recorded approvals.
