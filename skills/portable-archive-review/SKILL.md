---
name: portable-archive-review
description: "Inspect ZIP archive path safety, portability and integrity before distribution."
license: Apache-2.0
---

# Portable archive review

1. Inspect the archive directory without extracting. Bound member count, individual size and total expanded size.
2. Reject absolute paths, traversal, reserved device names, symlinks, case-insensitive collisions and file/directory conflicts. Enforce an explicit portable naming policy.
3. Compare an independently obtained trusted checksum or signature. An embedded manifest alone is not proof of authenticity.
4. Extract only an approved archive into a fresh isolated directory with a safe extractor. Validate actual files and report unresolved platform-specific risks.
