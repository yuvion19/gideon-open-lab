---
name: agent-retry-policy
description: "Use for agent retry policy; produce a documented, verifiable result."
license: Apache-2.0
---

# Agent retry policy

Use when the task explicitly needs agent retry policy. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Classify transient and permanent failures
2. Bound retries with delay and a deadline
3. Require idempotency before repeating side-effecting calls.

## Deliverable

Retry matrix, attempt log and stop reason. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
