---
name: local-model-resource-budget
description: "Use for local model resource budget; produce a documented, verifiable result."
license: Apache-2.0
---

# Local model resource budget

Use when the task explicitly needs local model resource budget. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Account for weights, kv cache, runtime buffers and other processes
2. Measure peak RAM/VRAM on the intended context
3. Reduce context or quantization only with quality checks.

## Deliverable

Measured resource budget and viable fallback. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
