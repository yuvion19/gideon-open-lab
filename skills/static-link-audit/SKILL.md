---
name: static-link-audit
description: "Find broken local HTML links and anchors before deploying a static site."
license: Apache-2.0
---

# Static site link audit

1. Identify the exact deployment root and base URL; do not assume project root equals hosted root.
2. Run tools/link_audit.py or an equivalent read-only checker on the deployment folder. Resolve local URL paths, index files, encoded paths and fragment IDs.
3. Review duplicate IDs, missing assets and paths leaving the root. Do not fetch external links without separate authorization and scope.
4. Fix the source, regenerate output and re-run checks. Verify deployed subpath and dynamic navigation separately in a browser.
