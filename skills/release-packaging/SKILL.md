---
name: release-packaging
description: "Create reproducible versioned archives with explicit manifests, checksums and safe verification."
license: Apache-2.0
---

# Reproducible packaging

1. Freeze the version and source revision; identify distributable files with an allowlist. Exclude credentials, private fixtures, caches, temporary files and unreviewed binaries.
2. Build in a clean staging directory, pin inputs and normalize timestamps/order when reproducibility is required. Do not overwrite an existing release artifact silently.
3. Generate a manifest of relative paths and hashes. Verify the archive without blindly extracting paths; reject absolute paths, traversal, duplicates and unexpected entries.
4. Run clean-package smoke tests and document platform coverage. Report checksum, exact commands and limitations; a checksum checks integrity, not authorship or safety.
5. Obtain approval for public release where required. Verify the remote version and downloaded artifact separately; keep old versions and rollback instructions.
