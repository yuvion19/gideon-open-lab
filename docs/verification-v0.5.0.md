# Local verification — 2026-12-17, version 0.5.0

Built from the verified 0.4.0 ZIP (123 manifest files). All 68 prior tests passed before modifications. The previous ZIP remains unchanged. Environment: Linux, Python 3.13.5, Chromium via Playwright. Standard-library runtime; no API or network required by core tools. No private project contents imported and no paid services used.

| Check | Result |
| --- | --- |
| Core unit tests | 86/86 passed (68 retained and 18 additions; the historical 0.4 comparison explicitly uses the frozen legacy engine) |
| Rule registry | 34 skills covered; validation of pattern grammar, registry equality and duplicates |
| Browser parity | All 168 fixture queries gave identical ranked candidates, scores, evidence and status in Python and Chromium at 1440×900 and 390×844 |
| Browser UX | Offline; manual selection, RU/EN, stale result clearing, no-match handling, prior search/filter and brief generation, no JavaScript errors, no external requests or horizontal overflow |
| Clipboard | Manual selection fallback verified in browser; native clipboard not verified in this environment |
| No JavaScript | All 34 English skill bodies accessible through native details |
| Scope | 34 bilingual original skills, 40 upstream references still catalog-only, nine command-line Python utilities and a browser-router module |

## Synthetic router measurements

Top-1 / top-3 counts include correct abstentions on no-match queries. “Suggested correct” counts only queries whose heuristic status is suggested; the denominator is the number of such queries, not all cases. Timing medians are from five repetitions per query in the local environment, in milliseconds.

| Dataset | Cases | Legacy top-1 / top-3 | Hybrid top-1 / top-3 | Suggested correct | Median ms legacy / hybrid |
| --- | ---: | ---: | ---: | ---: | ---: |
| router-cases | 58 | 58 / 58 | 58 / 58 | 54/54 | 0.3912 / 0.5716 |
| router-unseen-cases | 32 | 16 / 16 | 32 / 32 | 28/28 | 0.3926 / 0.6233 |
| router-v05-cases | 42 | 9 / 9 | 41 / 42 | 33/33 | 0.4089 / 0.6104 |
| router-v05-holdout-cases | 36 | 16 / 17 | 22 / 22 | 13/14 | 0.3944 / 0.5769 |

The first dataset was previously tuned. The second and third were visible during new rule development; improvements on them are development-set results. The 36-case final exercise set was authored after the rules were fixed, by the same assistant, with no further ranking tuning. Its 22/36 top-1 and top-3 results and 13/14 suggested results reveal remaining weaknesses, including novel accessibility and asset-license wording, CSV paraphrases, and a confidently incorrect documentation suggestion. It is not a statistically independent real-user benchmark. Eight out-of-domain/vague queries in that set had no result from the hybrid engine. The evaluation fixtures and complete rows are in `examples/router-v05-results.json`; see [router guide](router.md).

## Release limits

The browser test uses set_content with network offline; actual file:// navigation, Safari, physical iPhone and Windows are not tested here. Rule scores are not calibrated probabilities; no automatic installation or execution. There is no model quality or token-saving claim. External catalog license/runtime checks and real Codex/Claude skill execution remain outstanding. Archive manifest proves file integrity, not origin or complete safety. Basic secret-pattern screening is not a full security audit. Public GitHub repository and remote CI have not been verified. See [0.4 verification](verification-v0.4.0.md) for previous scope.
