# Local verification — 2026-12-17, version 0.3.0

Environment: Linux, Python 3.13.5, Chromium 144, installed Playwright and PyYAML (optional verification tools, not runtime dependencies). Previous 0.2.0 archive retained separately.

| Check | Result |
| --- | --- |
| `python tools/check.py` | Passed repository structure, registry, both language variants, catalog and basic secret patterns |
| `python tools/build_site.py --check` | Passed deterministic site generation comparison |
| `python -m unittest discover -s tests -v` | 43/43 passed; covers prior regressions, language selection, no overwrite, project paths, symlink rejection, router fixtures |
| YAML parsing with PyYAML | 60/60 skill frontmatters parsed and names matched |
| Markdown internal links | All inspected relative links resolved |
| `python tests/browser_smoke.py --chromium /usr/bin/chromium` | Passed at 1440x900 and 390x844 offline; 30 skills, search, filters, reset, complete RU/EN body switching, manual copy selection, no overflow or JS errors; no external HTTP requests |
| JavaScript-disabled mobile-sized browser | Passed: all 30 English skills visible; native details opens |
| `python tools/evaluate_router.py --repeats 20` | See synthetic routing evaluation below |

## Router evaluation

58 synthetic queries (29 English, 29 Russian; includes four expected abstentions) were defined for a functional test. Before expanding keywords, 52/58 top-1 and top-3 expectations were met. Six realistic paraphrases missed; adding keyword aliases fixed these specific cases. After tuning on the same fixtures, 58/58 expectations were met (including correct abstentions). This is an in-sample regression result, not a held-out test or evidence of semantic understanding. The fixtures include deliberately direct keywords. Natural phrasing, ambiguity and unseen tasks can still fail.

The observed median local router runtime after tuning was 0.3387 ms across 1,160 calls; min 0.319 ms, max 3.8558 ms, on the stated environment. Before tuning it was 0.2773 ms median, also 1,160 calls. These are local keyword-router times only, not LLM latency, token costs, or a hardware performance claim. Run again to obtain your own results. The fixed inputs and exact scored outputs are in `examples/router-cases.json` and `examples/router-results.json`.

## Scope and limitations

Browser tests loaded exact generated HTML via Playwright `set_content`. Direct file:// navigation was previously blocked by the test environment. Native clipboard write was not exercised; manual selection fallback was. No real mobile hardware or other browser engines were tested. All instructions are translated, but not independently professionally reviewed. Project-local installation was tested against generated folders; Codex/Claude Code skill discovery and real model behavior were not exercised. All 40 third-party catalog entries remain references only; live availability, exact licenses and runtime behavior have not been independently reviewed. A basic secret filter is not a comprehensive security audit. Archive checksums establish integrity, not trust or authorship. GitHub Actions was not executed remotely; no public repository or website publication was verified. No paid services used; no private project files imported.
