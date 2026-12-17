---
name: privacy-sanitize
description: "Prepare a public export by removing secrets, private data, restricted assets and local identifiers."
license: Apache-2.0
---

# Public export privacy review

1. Define the intended audience, destination and approved public scope. Create a fresh export from a small explicit allowlist; never publish an entire private repository or its history by default.
2. Inspect code, configs, fixtures, logs, screenshots, archives, metadata, generated output and documentation for credentials, personal identifiers, internal URLs and restricted third-party assets. Use synthetic fixtures.
3. Run a secret scanner on the export and any history that will be pushed. Treat matches as restricted; report only paths and remediation, not secret values. If an actual credential was exposed, revoke or rotate through the owner.
4. Check licenses and attribution for every redistributed asset, including images and model weights; remove or replace material without clear rights.
5. Review the final archive or exact commit, verify intended visibility, and obtain release approval where required. Keep private working copies untouched.
