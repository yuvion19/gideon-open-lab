---
name: mcp-tool-contract
description: "Use for mcp tool contract; produce a documented, verifiable result."
license: Apache-2.0
---

# MCP tool contract

Use when the task explicitly needs mcp tool contract. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Define input schema, output shape and side effects
2. Use explicit bounded arguments instead of arbitrary shell or paths
3. Test invalid calls and authorization boundaries locally.

## Deliverable

A reviewed tool descriptor and protocol fixtures. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
