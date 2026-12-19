---
name: gltf-accessor-audit
description: "Use for gltf accessor audit; produce a documented, verifiable result."
license: Apache-2.0
---

# glTF accessor audit

Use when the task explicitly needs gltf accessor audit. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Parse json and inspect referenced accessor, bufferview and buffer indices
2. Check offsets and component types against declared bounds
3. Separate structural checks from actual rendering validation.

## Deliverable

A structural issue list and renderer test plan. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
