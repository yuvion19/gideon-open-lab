---
name: context-pack
description: "Prepare minimal task-specific context with a reproducible manifest and explicit exclusions."
license: Apache-2.0
---

# Context pack

1. Identify the task, acceptance criteria and permitted source tree. Read project instructions first; keep unrelated projects out.
2. Select only relevant files and bounded excerpts. List omitted dependencies and do not include credentials, personal data or unrestricted logs.
3. Record paths, revisions, checksums and why each item is needed. Distinguish excerpts from complete files.
4. Measure bytes and characters; call them tokens only when measured with the target tokenizer. Keep enough context to preserve required checks.
5. Regenerate when inputs change. Review the exact package before sharing; never push private context to a public destination.
