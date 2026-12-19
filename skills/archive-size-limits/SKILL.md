---
name: archive-size-limits
description: "Use for archive size limits; produce a documented, verifiable result."
license: Apache-2.0
---

# Archive size limits

Use when the task explicitly needs archive size limits. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Inspect entry counts, compressed and expanded sizes without extraction
2. Reject traversal, symlinks and collisions
3. Stop when any configured resource budget is exceeded.

## Deliverable

An archive validation report and rejection fixtures. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
