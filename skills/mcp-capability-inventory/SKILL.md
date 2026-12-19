---
name: mcp-capability-inventory
description: "Use for mcp capability inventory; produce a documented, verifiable result."
license: Apache-2.0
---

# MCP capability inventory

Use when the task explicitly needs mcp capability inventory. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. List observed tool names and schemas from the authorized connection
2. Distinguish read-only and mutating calls
3. Record unavailable capabilities and avoid assuming generic fetch can write.

## Deliverable

A dated capability map with access limitations. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
