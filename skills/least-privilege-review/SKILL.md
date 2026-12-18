---
name: least-privilege-review
description: "Use for least privilege review; produce a documented, verifiable result."
license: Apache-2.0
---

# Least privilege review

Use when the task explicitly needs least privilege review. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Map operations to the narrowest necessary capability
2. Separate read-only diagnostics from writes
3. Test denial with a disposable identity and document residual permissions.

## Deliverable

A capability matrix and negative checks. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
