---
name: context-deduplication
description: "Use for context deduplication; produce a documented, verifiable result."
license: Apache-2.0
---

# Context deduplication

Use when the task explicitly needs context deduplication. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Hash normalized text while retaining original sources
2. Group exact duplicates but preserve distinct versions and contradictory statements
3. Select one canonical excerpt with provenance.

## Deliverable

A deduplicated context and omitted-item ledger. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
