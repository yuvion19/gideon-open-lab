---
name: prompt-evaluation
description: "Evaluate prompts and skill instructions with repeatable tasks, scoring rubrics and failure cases."
license: Apache-2.0
---

# Prompt evaluation

1. Freeze a representative task set, expected behaviors, disallowed behaviors and pass/fail criteria before comparing prompts. Include ambiguous inputs, missing tools and adversarial content as data.
2. Separate prompt revisions from model and tool changes. Use the same model/version/settings and repeat runs if nondeterministic. Keep confidential input out of public fixtures.
3. Score task completion, factual accuracy, required tests, tool authorization and unsupported claims. Use human review for nuanced criteria; document disagreement.
4. Report failures and sample size as well as improvements. Measure latency and billed tokens only if trustworthy instrumentation exists.
5. Retain the previous prompt and choose the candidate only if it meets the quality threshold. Avoid overfitting to a tiny fixture set.
