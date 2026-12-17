---
name: csv-quality-audit
description: "Audit CSV completeness and structure without exposing cell values."
license: Apache-2.0
---

# CSV quality audit

1. Keep the original file read-only. Determine encoding and delimiter; use synthetic samples when sharing errors.
2. Run tools/csv_audit.py for UTF-8 input or use an equivalent parser. Count malformed rows, duplicate or empty headers and missing cells. Do not log raw values.
3. Inspect formula-like prefixes before opening untrusted CSV in spreadsheets. A negative number may be a false positive; do not silently rewrite values.
4. Report record positions, counts and limitations. Agree on schema, null policy and remediation before changing the source.
