---
name: security-release
description: Prepare a sanitized public release and identify credential, privacy and supply-chain risks.
license: Apache-2.0
---

# Security Release

1. Export only approved files into a fresh staging directory; never expose an existing private repo or its history.
2. Inspect paths, embedded metadata, fixtures, logs and configuration. Use a secret scanner on files and Git history; manually review false positives.
3. Verify redistribution rights and notices. Pin or review dependencies and use least-privilege CI permissions.
4. Test with synthetic data. Review the full staged diff and ensure no sensitive metadata or credentials remain.
5. Publish only with authorization; verify remote commit and visibility afterward. If secrets are found, stop, remove them and rotate exposed credentials through their owners.
