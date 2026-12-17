---
name: game-loop
description: "Design deterministic or bounded game updates, input, physics and frame-independent animation."
license: Apache-2.0
---

# Game loop and simulation

1. Define the simulation rate, input sampling, rendering update and supported frame rate. Identify what must be deterministic and what can be visual interpolation.
2. Keep simulation state separate from drawing. For fixed-step physics, accumulate elapsed time and cap catch-up steps to avoid runaway work after stalls; document how time is dropped or clamped.
3. Use explicit state transitions for pause, focus loss and restart. Normalize movement input where appropriate and test collision boundaries.
4. Replay a known input sequence at multiple render rates. Test long frames, pause/resume, low frame rate and resource cleanup. Use engine-provided simulation facilities when available.
5. Report target and measured frame times, behavior differences and remaining device-specific tests.
