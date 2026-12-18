---
name: web-service-worker-update
description: "Use for service worker update; produce a documented, verifiable result."
license: Apache-2.0
---

# Service worker update

Use when the task explicitly needs service worker update. Establish the target, authorized scope, input version and expected result before starting.

## Procedure

1. Inventory scope and cache names
2. Separate versioned assets from network-sensitive data
3. Test install, activation, offline fallback and recovery from stale workers.

## Deliverable

Update test matrix and cleanup policy. Record exact checks, assumptions and unresolved blockers. Do not execute unrelated commands, publish or incur costs without authorization. Mark unperformed checks as not run.
