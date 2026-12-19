---
name: texture-memory-budget
description: "Use for texture memory budget; produce a documented, verifiable result."
license: Apache-2.0
---

# Texture memory budget

Use when the task explicitly needs texture memory budget. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Estimate gpu memory from format, resolution, mipmaps and layers
2. Identify unused or redundant maps
3. Measure target-engine memory and compare visual quality after compression.

## Deliverable

Texture budget and measured quality tradeoffs. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
