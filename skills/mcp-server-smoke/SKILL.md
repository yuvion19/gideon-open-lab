---
name: mcp-server-smoke
description: "Use for mcp server smoke test; produce a documented, verifiable result."
license: Apache-2.0
---

# MCP server smoke test

Use when the task explicitly needs mcp server smoke test. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Start a disposable local transport
2. Check initialization, tool listing, valid and malformed calls
3. Stop the process and capture exit code without connecting production accounts.

## Deliverable

Protocol transcript and exit status. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
