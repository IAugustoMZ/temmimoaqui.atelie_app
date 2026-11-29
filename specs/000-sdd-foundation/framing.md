# 000 · Product SDD foundation — G1 framing

**Status:** G1 approved by the owner in chat on 2026-11-02. This document frames the work;
it does not specify or authorize an implementation.

## The need

The owner wants to adapt the SDD in `full_maitenance_copilot` to the Tem Mimo Aqui management
application, guided by the [technical direction](../../docs/reference/Direcionamento_Tecnico_Tem_Mimo_Aqui.pdf).
The SDD should work with Claude Code, Codex and other major AI CLI agents. The owner asked to
reuse reference work where possible and to follow the workflow, including human gate approval.

## What this work should enable

Future work should be framed, specified, implemented and verified through a shared process,
with explicit owner decisions and traceable artifacts. Different agents should be able to pick
up the same work without changing its meaning. The application's technical direction requires
local Docker development and acceptance before Azure provisioning and deployment.

## Proposed boundary

This dossier concerns the SDD process, its instructions, skills and tooling, including
cross-agent compatibility. The management application and cloud deployment belong to later work.
The reference is research-specific, so proposed adaptations should retain useful workflow and
gate mechanics while replacing thesis-specific concepts with product and business concepts.

## Alternatives to examine during specification

- Adapt selected parts of the existing research harness and its tooling.
- Build a smaller product harness inspired by its workflow.
- Use the workflow manually first and add automation later.

The choice, implementation details and supported agent adapters are not decided at G1.

## Proposed definition of success

- A shared product workflow makes phase, artifacts, owner decisions and verification clear.
- The same work can be continued with Claude Code and Codex, with a documented approach for
  other major CLI agents.
- The workflow preserves the technical direction's local-first and Azure authorization boundary.
- Future phases open only after their applicable preceding gates have passed, and the owner can
  review the evidence before making decisions.

## Owner review

On 2026-11-02 the owner confirmed: (1) scope is only SDD-related work, including cross-agent
support; (2) use the reference's human-approved, one-phase-at-a-time gates as the starting
point; and (3) the framing is acceptable and work may proceed. The next human decision is G4,
after the specification, plan and tasks are ready. No build is authorized by this G1 decision.
