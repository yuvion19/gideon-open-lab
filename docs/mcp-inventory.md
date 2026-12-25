# Offline MCP inventory / Инвентаризация MCP

The inventory command reads a complete, explicitly supplied `tools/list` result object (not the JSON-RPC envelope), or the six bundled descriptor definitions. It does not discover servers, connect, execute calls, grant permissions or inspect credentials. Use only a trusted local input file.

```sh
python tools/lab.py mcp-inventory --server demo inventory --builtin
python tools/lab.py mcp-inventory --server demo inventory --file before.json
python tools/lab.py mcp-inventory --server demo compare before.json after.json
python tools/lab.py mcp-inventory --server demo review after.json policy.json
```

Outputs contain names, SHA-256 fingerprints of canonical JSON descriptors and input schemas, and four boolean annotation hints. Missing hints are null. Descriptor metadata, descriptions and schemas are hashed, not reproduced. A changed description also changes its fingerprint. These fingerprints detect exact representation drift, not semantic equivalence.

To prepare a reviewed policy, independently examine a complete descriptor set and explicitly record the reviewed name and descriptor hash for each tool:

```json
{"schema_version":1,"server":"demo","pins":[]}
```

Each pin has exactly `name` and `descriptor_sha256`. Empty policies never pass review. The caller must replace the empty list with genuinely reviewed pins; there is no automatic trust or approval. Even matching pins require explicit read-only, non-destructive and closed-world hints. The alias is a local label, not a verified server identity. Annotations are untrusted claims, not evidence of actual effects. A positive review does not authorize a call.

Review exit codes: 0 = all nonempty pins match with expected hints; 1 = review required; 2 = invalid input. Pagination is rejected; collect a complete snapshot before reviewing. Limit: 1 MB per input and 256 tools/pins. Never commit private snapshots or policies.

## Русский

Команда сравнивает сохранённые снимки, отмечает добавленные, удалённые и изменённые инструменты. Политика ручной проверки содержит имена и SHA-256 дескрипторов. Совпадение отпечатков не подтверждает безопасность сервера и не разрешает выполнение. Данные не отправляются в сеть. Снимки реальных интеграций и политики доступа храните локально.
