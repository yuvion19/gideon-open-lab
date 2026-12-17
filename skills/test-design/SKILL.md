---
name: test-design
description: "Design tests for a bug fix, feature or refactor, including failure paths and deterministic fixtures."
license: Apache-2.0
---

# Regression test design

1. Specify the observable contract, accepted inputs, expected output and failure behavior. Identify affected consumers and invariants.
2. Write a minimal regression test that fails for the known defect before changing implementation, where feasible. Include a normal case, boundary case and invalid input case. Use deterministic data; inject time or randomness.
3. Prefer unit tests for pure logic and integration tests for real boundaries. Mock only where needed; do not mock away the behavior under test.
4. Run targeted tests, then the documented regression suite. Record command, environment, counts and failures. If the baseline already fails, distinguish pre-existing failures from new ones.
5. Deliver tests with the fix, note coverage gaps and avoid claiming total correctness from passing tests.
