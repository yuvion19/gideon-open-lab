---
name: local-memory-schema
description: "Use for local memory schema; produce a documented, verifiable result."
license: Apache-2.0
---

# Local memory schema

Use when the task explicitly needs local memory schema. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Separate explicit facts, decisions and transient notes
2. Require project namespace, source and timestamps
3. Define export and delete paths plus stale-data handling.

## Deliverable

A documented schema with isolation and deletion tests. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
