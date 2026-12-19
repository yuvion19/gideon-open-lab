---
name: agent-approval-gate
description: "Use for agent approval gate; produce a documented, verifiable result."
license: Apache-2.0
---

# Agent approval gate

Use when the task explicitly needs agent approval gate. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Separate reversible local work from spending, publishing and destructive actions
2. Bind approval to exact target and operation
3. Invalidate approval when scope changes.

## Deliverable

An approval record and denied-action cases. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
