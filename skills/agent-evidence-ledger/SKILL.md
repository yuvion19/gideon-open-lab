---
name: agent-evidence-ledger
description: "Use for agent evidence ledger; produce a documented, verifiable result."
license: Apache-2.0
---

# Agent evidence ledger

Use when the task explicitly needs agent evidence ledger. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Attach a timestamp, input hash and verifier to each claimed result
2. Mark unavailable evidence as unknown
3. Reconcile contradictory records before reporting completion.

## Deliverable

An append-only evidence ledger with scoped status. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
