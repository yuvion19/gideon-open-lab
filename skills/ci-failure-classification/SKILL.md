---
name: ci-failure-classification
description: "Use for ci failure classification; produce a documented, verifiable result."
license: Apache-2.0
---

# CI failure classification

Use when the task explicitly needs ci failure classification. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Inspect the exact failed job and logs
2. Distinguish assertion failures, infrastructure errors and cancellation
3. Rerun only justified jobs and record the original failure.

## Deliverable

A job-level diagnosis and retest result. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
