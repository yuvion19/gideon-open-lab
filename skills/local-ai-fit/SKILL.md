---
name: local-ai-fit
description: Select local AI tooling based on real hardware, model licenses and memory constraints.
license: Apache-2.0
---

# Local Ai Fit

1. Inventory OS, CPU, GPU, VRAM, RAM and available disk with authorized tools; note driver/runtime versions.
2. Compare candidate runtimes and model licenses, including weights, quantization, context length and expected memory overhead.
3. Start with a small supported model; use synthetic or public test inputs. Avoid paid APIs or large downloads without approval.
4. Measure peak memory, latency, throughput and output quality against a small fixed task set. Record exact model revision and settings.
5. Reject configurations that exceed resource limits or degrade quality unacceptably. Label untested hardware compatibility as uncertain.
