---
name: agent-permission-matrix
description: "Use for agent permission matrix; produce a documented, verifiable result."
license: Apache-2.0
---

# Agent permission matrix

Use when the task explicitly needs agent permission matrix. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. List required read/write/network capabilities for each role
2. Deny unneeded operations and identify approval gates
3. Test allowed and rejected cases without real credentials.

## Deliverable

Role-capability matrix with negative tests. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
