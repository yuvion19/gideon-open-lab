---
name: agent-job-lease
description: "Use for agent job lease; produce a documented, verifiable result."
license: Apache-2.0
---

# Agent job lease

Use when the task explicitly needs agent job lease. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Give each claim a bounded lease and unique owner
2. Use atomic compare-and-set to renew or complete it
3. Quarantine ambiguous side effects after expiry.

## Deliverable

Lease state transitions and race tests. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
