---
name: minimal-repair-patch
description: "Use for minimal repair patch; produce a documented, verifiable result."
license: Apache-2.0
---

# Minimal repair patch

Use when the task explicitly needs minimal repair patch. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Reproduce failure and inspect the failing boundary
2. Change the smallest coherent unit rather than silencing tests
3. Rerun the failing and adjacent checks and review the diff.

## Deliverable

A reviewable patch with before/after evidence. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
