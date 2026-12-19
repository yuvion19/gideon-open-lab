---
name: agent-result-contract
description: "Use for agent result contract; produce a documented, verifiable result."
license: Apache-2.0
---

# Agent result contract

Use when the task explicitly needs agent result contract. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Specify input snapshot and output schema
2. Require evidence and changed paths
3. Reject unexpected writes and results without verification.

## Deliverable

A validated handoff record and rejected-output log. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
