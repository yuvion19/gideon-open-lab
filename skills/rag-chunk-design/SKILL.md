---
name: rag-chunk-design
description: "Use for rag chunk design; produce a documented, verifiable result."
license: Apache-2.0
---

# RAG chunk design

Use when the task explicitly needs rag chunk design. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Split on semantic boundaries with bounded overlap
2. Keep document IDs, section offsets and versions
3. Evaluate retrieval against questions that require boundary context.

## Deliverable

Chunk manifest and labeled retrieval fixtures. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
