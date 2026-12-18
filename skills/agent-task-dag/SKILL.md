---
name: agent-task-dag
description: "Use for agent task dag; produce a documented, verifiable result."
license: Apache-2.0
---

# Agent task DAG

Use when the task explicitly needs agent task dag. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Assign stable task ids and explicit dependencies
2. Reject cycles and unknown IDs
3. Release only tasks whose prerequisites are verified complete.

## Deliverable

A dependency graph, ready batches and blocked tasks. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
