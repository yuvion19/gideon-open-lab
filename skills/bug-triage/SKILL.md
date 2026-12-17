---
name: bug-triage
description: Find and repair root causes of reproducible software failures.
license: Apache-2.0
---

# Bug Triage

1. Record the observed failure, expected behavior, exact command and environment; protect sensitive logs.
2. Reduce to the smallest failing test or example. Compare working and failing versions where possible.
3. Form hypotheses and test one variable at a time. Inspect dependencies, inputs and error boundaries before changing code.
4. Fix the earliest causal defect; avoid suppressing exceptions or deleting tests to hide failures.
5. Confirm the original reproduction now passes and check adjacent cases. State when reproduction is unavailable and avoid claiming resolution.
