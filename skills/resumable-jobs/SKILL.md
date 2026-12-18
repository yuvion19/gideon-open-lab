---
name: resumable-jobs
description: "Design and test restartable jobs with durable checkpoints, bounded retries and reconciliation of uncertain effects."
license: Apache-2.0
---

# Resumable jobs

Use for interrupted imports, conversions or batch workflows. Inputs: existing job code, input identity, output contract, permitted effects and resource limits. Reuse the project's queue or storage before introducing infrastructure.

1. Define stable job and item identifiers. Record input hashes, configuration and code/schema versions. A changed input must not silently reuse a completed checkpoint.
2. Model pending, running, completed, failed and cancelled states. Define allowed transitions and one owner per item; use transactions, locks or leases appropriate to the existing store. Prevent a stale worker from committing after ownership changes.
3. Persist checkpoints durably, recording confirmed outputs and remote operation identifiers without secrets. For local output, validate a staged file before committing it. Verify the storage system's actual atomicity and durability guarantees.
4. Give retryable effects a stable idempotency key enforced by the destination, or an equivalent deduplication contract. If a timeout leaves the outcome unknown, query status and reconcile before repeating. A local completion flag alone cannot prevent duplicate external effects. Stop for unresolved uncertainty.
5. Retry only classified transient failures. Bound attempts and elapsed time, apply backoff, respect rate limits and keep cancellation observable. Cancellation stops new work and preserves confirmed progress; rollback or compensation requires its own authorized contract.
6. In an isolated fixture, interrupt before and after checkpoint writes and effect acknowledgements. Resume from a fresh process; test duplicate delivery, stale checkpoints, partial output and cancellation. Compare final records and side-effect counts with an uninterrupted run.

Deliver the state contract, recovery instructions, sanitized logs and actual restart-test results. Report unsupported failure cases; do not promise exactly-once execution from retries alone.
