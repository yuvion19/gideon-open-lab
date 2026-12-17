---
name: benchmark-design
description: "Measure latency, memory, throughput or context costs against a controlled baseline; use for optimization claims."
license: Apache-2.0
---

# Reproducible benchmarks

1. Define the decision, metric and representative workload. Freeze input, tool versions, model configuration and hardware where possible. Record cache state and concurrency.
2. Choose a baseline and candidate; perform warmup when relevant and repeat both under comparable conditions. Avoid other heavy workloads during measurement.
3. Report sample count, median and range (and tail percentile only with adequate samples), errors and measurement boundaries. Include raw observations and a reproducible command.
4. Check quality separately using the same acceptance rubric; faster output is not necessarily equivalent output. Report actual model tokens only when the provider supplies them.
5. Mark simulated or missing measurements explicitly. Recommend a change only when the observed benefit and quality trade-off justify it.
