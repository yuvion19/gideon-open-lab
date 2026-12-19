---
name: dependency-lock-review
description: "Use for dependency lock review; produce a documented, verifiable result."
license: Apache-2.0
---

# Dependency lock review

Use when the task explicitly needs dependency lock review. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Compare declared dependencies to resolved versions
2. Identify unexpected transitive changes and missing hashes
3. Reproduce installation from a clean environment without altering the lockfile.

## Deliverable

A dependency diff and reproducibility record. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
