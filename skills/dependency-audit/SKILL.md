---
name: dependency-audit
description: "Review dependency additions and upgrades for compatibility, provenance, licenses and supply-chain risk."
license: Apache-2.0
---

# Dependency audit

1. Read manifests and lockfiles; distinguish direct, transitive, development and runtime dependencies. Identify the exact artifact and version.
2. Verify upstream ownership and official installation instructions. Inspect install/build scripts before execution; prefer pinned and minimal dependencies.
3. Review license terms for the actual version, including weights, assets or optional codecs separately. Record unresolved conditions; do not relicense third-party work.
4. Use a current vulnerability database or scanner if available. Record its version, date, scope and false-positive rationale; no findings does not prove safety.
5. Test upgrades in an isolated branch or environment with a rollback path. Report proposed changes, migration needs and regression results.
