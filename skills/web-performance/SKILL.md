---
name: web-performance
description: Audit web loading and rendering performance without changing required functionality.
license: Apache-2.0
---

# Web Performance

1. Capture the target page, device/network profile, load metrics and asset sizes. Distinguish cold cache from warm cache.
2. Rank large resources, blocking scripts, long tasks and layout shifts. Identify unused code and oversized media with measured evidence.
3. Apply narrowly scoped changes: compression, responsive media, lazy loading below the fold, caching and deferred noncritical scripts. Do not lazy-load the critical hero indiscriminately.
4. Recheck navigation, keyboard interaction, layout and critical user flows at mobile and desktop widths.
5. Compare same-condition metrics and document regressions. Do not invent Lighthouse scores if no browser runner exists.
