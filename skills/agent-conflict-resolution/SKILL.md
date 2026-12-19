---
name: agent-conflict-resolution
description: "Use for agent conflict resolution; produce a documented, verifiable result."
license: Apache-2.0
---

# Agent conflict resolution

Use when the task explicitly needs agent conflict resolution. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Compare overlapping patches against one base
2. Isolate conflicting hunks and preserve independent edits
3. Select a resolution with a targeted regression test.

## Deliverable

A reviewed merge and conflict decisions. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
