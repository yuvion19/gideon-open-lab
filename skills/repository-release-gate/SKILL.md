---
name: repository-release-gate
description: "Use for repository release gate; produce a documented, verifiable result."
license: Apache-2.0
---

# Repository release gate

Use when the task explicitly needs repository release gate. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Pin the candidate commit and tree
2. Require explicit successful CI for the exact snapshot and manifest verification
3. Publish immutable artifacts with rollback references.

## Deliverable

Release evidence, version and rollback target. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
