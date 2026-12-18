---
name: web-deployment-smoke
description: "Use for web deployment smoke test; produce a documented, verifiable result."
license: Apache-2.0
---

# Web deployment smoke test

Use when the task explicitly needs web deployment smoke test. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Check exact release version, http status and critical routes over https
2. Compare authored files and explain hosting modifications
3. Verify one real user interaction and keep a rollback reference.

## Deliverable

Live smoke evidence and known deviations. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
