---
name: regression-bisection
description: "Use for regression bisection; produce a documented, verifiable result."
license: Apache-2.0
---

# Regression bisection

Use when the task explicitly needs regression bisection. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Find reproducible good and bad revisions
2. Run the smallest deterministic failing check on intermediate commits
3. Confirm the first bad revision with its parent.

## Deliverable

First bad commit and reproduction command. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
