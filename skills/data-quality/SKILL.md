---
name: data-quality
description: "Validate datasets for schema, missingness, duplicate keys, consistency and provenance before analysis."
license: Apache-2.0
---

# Structured data quality

1. Define the intended grain, primary key, source, time window, units and inclusion rules. Confirm that each row represents the expected entity/event.
2. Profile row counts, nulls, invalid values, duplicate keys and schema deviations. Check date/time zones, units and range constraints; quantify each issue.
3. For joins, compare row counts before and after, identify unmatched keys and unexpected many-to-many expansion. Check freshness and lineage.
4. Preserve raw input; make corrections in a derived copy with explicit transformations and tests. Do not silently drop records or impute critical values.
5. Summarize findings, impact on downstream decisions, limitations, and a reproducible validation report. Remove personal data from shared evidence.
