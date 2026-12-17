# Local verification — 2026-12-17, version 0.4.0

Built from the verified 0.3.0 ZIP, without importing private projects. Environment: Linux, Python 3.13.5, Chromium (Playwright). Core tools use Python standard library only. Previous archive unchanged.

| Check | Result |
| --- | --- |
| 0.3.0 source archive | Verified 106 manifest files before changes; all 43 previous tests passed |
| Structure, skills and basic secret screen | Passed; 34 skills, 68 language variants, 40 unverified upstream links |
| Unit tests | 68/68 passed, including 43 retained tests and 25 additions |
| Generated HTML | Deterministic source comparison passed |
| Static HTML audit | 1 HTML page; 5 local references checked, 0 detected issues; 43 external links not fetched |
| Chromium | Passed at 1440×900 and 390×844: search, filtering, full EN/RU content, task builder, optional skill, required goal, input changes, language switch, manual copying, clearing; no horizontal overflow, external requests or JS errors |
| No JavaScript | All 34 English skills remain readable; builder intentionally unavailable |
| ZIP | Portable ASCII names, reserved names, case collisions, file/directory conflicts, special entries, traversal and integrity tested; reproducible archive build checked |

## Routing: separate synthetic evaluation

The 58 prior tuned fixtures remain 58/58. A separate set of 32 newly authored synthetic queries (16 English and 16 Russian; four no-match expectations) was created for this release. The registry was not tuned on that set. Top-1 and top-3 each matched only 16/32 (50%). Many natural paraphrases without exact keywords were missed. This is a separate, manually authored exercise set, not independently collected user data, and not a model benchmark. See the exact fixtures and outputs in `examples/router-unseen-cases.json` and `examples/router-unseen-results.json`. The original 0.3.0 tuned results remain separate. Reproduce with:

```sh
python tools/evaluate_router.py --cases examples/router-unseen-cases.json --repeats 10
```

320 timing samples: median 0.3773 ms, min 0.3523 ms, max 0.5232 ms on this environment. Timings are local router calls only, not measured LLM speed or token savings. User should choose or review skills manually when routing is uncertain.

## Limits

CSV audit measures structure, not semantics, and only counts missing cells in valid-width data rows. Formula-like counts are conservative and may include legitimate negative numbers. The link checker covers static HTML within a given root, not external links, dynamic navigation, base URL semantics, CSS or every HTML attribute. ZIP checks use a deliberately restrictive portable-path policy; they are not a full malware scan, signature or guarantee of extraction safety on every platform. Browser smoke uses exact HTML with `set_content`, not physical mobile hardware or file:// navigation. Clipboard fallback tested; native clipboard may depend on the browser environment. The original 40 upstream tools remain catalog-only. Real Codex/Claude skill execution, independent translations, full security audit and remote CI remain unverified. No paid services used; no private data exported. Public GitHub repository not verified at release preparation.
