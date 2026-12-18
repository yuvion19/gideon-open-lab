---
name: 3d-scene-validation
description: "Validate exported 3D scenes against an explicit asset contract and their actual target runtime."
license: Apache-2.0
---

# 3D scene validation

Use before handing an exported scene to a viewer or engine. Inputs: editable source, export settings, target runtime/version and required features. Preserve the source and inspect an isolated export copy.

1. Record source/export hashes, exporter version and expected objects, units, coordinate convention, bounds, materials and animation clips. List required extensions, resource limits and features the destination must support.
2. Run an available format validator with its version and settings recorded; retain the complete issue report. For glTF/GLB, check schema, internal references, buffers and resources. Classify unsupported validation coverage explicitly. Format validity alone does not establish visual correctness.
3. Inspect scene hierarchy, active scene, parent transforms, instancing, visibility and scale. Compare world-space bounds against the contract. Check negative scale and winding effects; avoid applying transforms blindly to rigs or instances.
4. Check missing resources, normals, tangents, UV sets, material assignments, alpha modes and texture color-space expectations. Inspect representative surfaces under repeatable lighting. Confirm required compression and material extensions in the target runtime.
5. Load the exact exported bytes in the intended viewer or engine. Exercise cameras, clipping, skinning, morph targets and each animation's start, middle, end and loop. Test collisions or interactions where required by the application; do not assume the file format supplies them.
6. Compare saved reference views with fixed cameras and settings. Record observed defects separately from inferred causes. Capture relevant loading errors and measure resource use on stated hardware when available.

Deliver a pass/fail/unverified matrix, reproducible views, issue report and export identity. If the runtime is unavailable, mark runtime checks unverified. A valid scene is not evidence of real-world architectural accuracy or universal device support.
