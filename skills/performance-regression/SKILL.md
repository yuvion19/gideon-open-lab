---
name: performance-regression
description: "Check whether a candidate regresses a fixed performance baseline using repeatable workloads, declared budgets and retained measurements."
license: Apache-2.0
---

# Performance regression

Use when an existing application, scene or pipeline needs a repeatable performance gate. Start with a known baseline, candidate revision, representative workload and a decision that measurements can support.

1. Define metrics, units, sample count, warmup policy and acceptable absolute or relative changes before inspecting candidate results. Choose budgets appropriate to the workload. Keep correctness and visual-quality checks as separate required gates.
2. Freeze inputs, tool versions, hardware, runtime settings and concurrency. Record network conditions and cache state; measure cold and warm runs separately. Note background load, thermal or shared-runner limitations that cannot be controlled.
3. Run baseline and candidate repeatedly under comparable conditions, alternating their order where practical to reduce drift. Retain every observation, errors and excluded-run reasons. Do not select only the fastest run or silently remove failures.
4. Compare sample counts, median and spread against the declared budget. Show absolute changes and percentages only when the baseline permits a meaningful ratio. Investigate noisy or conflicting results; label them inconclusive instead of treating insufficient evidence as a pass.
5. Trace reproducible regressions to changes, apply a targeted fix and repeat affected measurements. Preserve original runs. A measurement failure must remain visible in automation rather than disabling the gate or replacing it with a fabricated value.

Deliver commands, revisions, environment details, raw samples, summary statistics and a pass/fail/inconclusive decision for each metric. State which workload was measured. Lab results do not establish real-user performance, general hardware speedups or AI output quality.
