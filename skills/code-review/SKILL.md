---
name: code-review
description: Review a code diff for correctness, regressions, maintainability and security.
license: Apache-2.0
---

# Code Review

1. Read the intended behavior, diff, affected callers and tests. Inspect uncommitted changes without overwriting them.
2. Trace inputs, state transitions, error paths, resource cleanup and authorization checks. Check backwards compatibility and concurrency if applicable.
3. Prioritize concrete defects with file/line, trigger, impact and minimal fix. Separate style suggestions from defects.
4. Reproduce failures using a focused test if execution is authorized; add a regression test. Run the existing suite after repairs.
5. Report verified findings and unverified risks separately. Never mark a review clean solely because lint passed.
