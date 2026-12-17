---
name: backup-restore
description: "Plan and verify non-destructive backups, restores and rollback procedures."
license: Apache-2.0
---

# Backup and restore

1. Identify assets, retention needs, storage location, data sensitivity and recovery objectives. Do not overwrite or delete the only known working copy.
2. Choose an explicit file/data allowlist and capture version plus checksums; use consistent database snapshots when needed. Protect backup access.
3. Verify integrity after copying. Treat encryption keys and credentials as separate protected material, never embed them in public backups.
4. Restore into a separate test directory or disposable database. Compare expected counts, checksums and application smoke tests; avoid production replacement.
5. Record recovery steps, measured restore time, limitations and approval required before a real rollback.
