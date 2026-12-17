---
name: offline-data
description: "Design browser storage, migrations and backup/export for offline-first HTML apps."
license: Apache-2.0
---

# Offline browser data

1. Identify data size, durability, sensitivity, browser targets and offline requirements. Use IndexedDB for structured data; small preferences may use localStorage when supported. Treat browser storage as potentially evictable.
2. Version schemas and write idempotent migrations. Test empty, old, current, corrupt and quota-exceeded states. Avoid storing secrets in unencrypted browser storage.
3. Implement export/import with schema validation, bounded file size and preview. Preserve the existing dataset before replacement and require user confirmation for destructive import.
4. Avoid network calls for offline paths; test reload, no-network mode and storage failure. Explain that file:// origins and clipboard permissions differ by browser.
5. Document backup/restore steps, browser-specific gaps and how users can recover from invalid data.
