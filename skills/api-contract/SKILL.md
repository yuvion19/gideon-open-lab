---
name: api-contract
description: "Specify and test API schemas, error cases and backward compatibility."
license: Apache-2.0
---

# API contract validation

1. Map endpoint, HTTP method, request and response schema, auth requirements and side effects. Record exact versions and consumers.
2. Define success, validation, authorization, conflict and timeout behavior. Avoid assuming that a 2xx response proves the intended mutation.
3. Use synthetic fixtures and isolated test services; test missing fields, wrong types, duplicates, boundary sizes and denied requests.
4. Check schema changes against old consumers. Apply retries only when safe; use idempotency keys for supported mutation paths.
5. Report contract test outcomes, breaking changes and migration/rollback steps. Never place secrets in fixtures.
