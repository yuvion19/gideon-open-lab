---
name: repository-onboarding
description: "Map an unfamiliar repository before modifying it; use for inherited projects and first contributions."
license: Apache-2.0
---

# Repository onboarding

1. Identify repository root, current branch and uncommitted changes. Do not reset or discard work. Read the README, project instructions, manifests, entry points and test configuration before choosing commands.
2. Trace one representative request or execution path through inputs, state, outputs and failure handling. Record supported environments and dependency boundaries with file references.
3. Run documented non-destructive baseline checks only when authorized; capture failures before editing. Inspect build scripts before executing them. Keep secrets and local configuration out of the report.
4. Identify the smallest change that fits existing architecture; distinguish verified behavior from assumptions. Ask only for a missing requirement that blocks safe work.
5. Return a short project map, baseline evidence, affected files, risk and an implementation/test plan.
