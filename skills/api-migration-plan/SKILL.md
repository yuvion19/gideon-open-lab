---
name: api-migration-plan
description: "Use for api migration plan; produce a documented, verifiable result."
license: Apache-2.0
---

# API migration plan

Use when the task explicitly needs api migration plan. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Map consumers to old and new contracts
2. Design compatibility or versioned migration and validate malformed inputs
3. Require rollback and deprecation criteria.

## Deliverable

Migration map, contract tests and rollback. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
