---
name: web-content-security-policy
description: "Use for content security policy review; produce a documented, verifiable result."
license: Apache-2.0
---

# Content security policy review

Use when the task explicitly needs content security policy review. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Inventory scripts, styles, connections and frames
2. Propose restrictive policy in a test environment and inspect violations
3. Avoid claiming full XSS protection from headers alone.

## Deliverable

A policy proposal and tested violation cases. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
