---
name: configuration-drift
description: "Use for configuration drift; produce a documented, verifiable result."
license: Apache-2.0
---

# Configuration drift

Use when the task explicitly needs configuration drift. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Compare effective settings against a versioned baseline
2. Redact secrets and distinguish expected environment overrides
3. Propose only reviewed changes with a rollback.

## Deliverable

A redacted drift report and approved plan. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
