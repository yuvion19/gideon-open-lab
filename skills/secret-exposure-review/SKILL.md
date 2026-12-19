---
name: secret-exposure-review
description: "Use for secret exposure review; produce a documented, verifiable result."
license: Apache-2.0
---

# Secret exposure review

Use when the task explicitly needs secret exposure review. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Inspect authorized tracked files and history using redacted findings
2. Never print detected values
3. If exposure is confirmed, recommend rotation and reviewed remediation rather than assuming deletion is enough.

## Deliverable

Redacted locations, severity and remediation plan. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
