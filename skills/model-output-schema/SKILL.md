---
name: model-output-schema
description: "Use for model output schema; produce a documented, verifiable result."
license: Apache-2.0
---

# Model output schema

Use when the task explicitly needs model output schema. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Define strict fields and bounded values
2. Parse without executing generated text
3. Report invalid outputs and retry only within a fixed budget.

## Deliverable

Validated structured results and rejection fixtures. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
