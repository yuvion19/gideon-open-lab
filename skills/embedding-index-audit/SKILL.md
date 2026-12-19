---
name: embedding-index-audit
description: "Use for embedding index audit; produce a documented, verifiable result."
license: Apache-2.0
---

# Embedding index audit

Use when the task explicitly needs embedding index audit. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Record embedding model, dimensions and normalization
2. Reject mixed incompatible vectors
3. Measure retrieval on a labeled set and plan a reversible index rebuild.

## Deliverable

Index metadata and retrieval measurements. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
