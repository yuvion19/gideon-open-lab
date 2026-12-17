---
name: hyperflow
description: Reduce repeated AI work using scoped context, reusable evidence and deterministic checks without lowering quality.
license: Apache-2.0
---

# Hyperflow

1. Define the deliverable and acceptance criteria in one sentence each. Inventory existing changes before planning.
2. Read a file tree or manifest, then relevant files and failure logs only. Record each fact once; keep a compact decision log with source paths.
3. Separate independent tasks from tasks sharing files or dependencies. Parallelize only disjoint work; merge through one coordinator.
4. Prefer deterministic tools for formatting, tests, search and calculations. Reuse artifacts only when input hashes or revisions still match.
5. Run targeted tests, then regression checks. Report exact commands, outcomes, and remaining gaps. Never trade required validation for smaller context.

Stop if permission, dependencies or baseline are missing; produce a bounded next step. Do not claim token savings without measurements.
