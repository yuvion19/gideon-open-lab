---
name: 3d-performance
description: "Profile and optimize 3D scenes for browser or game runtimes while preserving reference fidelity."
license: Apache-2.0
---

# 3D scene performance

1. Record target device, renderer, baseline FPS or frame times, memory, draw calls, triangle count, texture sizes and loading time where available. Use a repeatable camera path and lighting.
2. Identify the actual bottleneck before editing. Reduce redundant geometry, use instancing or batching for repeated objects, choose LODs and culling appropriate to viewing distance.
3. Optimize textures and compression only where the runtime supports them. Preserve UVs, normals, materials and silhouettes; retain source assets and attribution.
4. Validate exported scene hierarchy, scale, transforms, bounds, materials and animation. Compare baseline and optimized views at near/far distances and on target devices.
5. Report measured performance and visual regressions separately. Do not claim real-world accuracy without source references.
