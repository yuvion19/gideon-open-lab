---
name: log-structured-events
description: "Use for structured event logging; produce a documented, verifiable result."
license: Apache-2.0
---

# Structured event logging

Use when the task explicitly needs structured event logging. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Define stable event ids, severity, timestamps and correlation ids
2. Omit secrets and cap payloads
3. Test parsing, redaction and missing-field behavior.

## Deliverable

A schema and synthetic event examples. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
