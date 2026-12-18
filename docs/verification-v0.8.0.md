# GIDEON Open Lab 0.8.0 — verification, 2026-12-18

## Baseline and change scope

The source ZIP for 0.7.0 had SHA-256 `600199c8b00142f520f5f10429ec7c65aeb92c3e9068b829142f57c1bd3a4acf`. Its 152 source files reproduced Git tree `cd689084b1835a26aea05b75ad396ccd919f7445`, the tree of public main commit `1c8d02283726f587524a2847f783f05659474702`. The original archive remains unchanged. All 131 baseline unit tests passed before the expansion.

This release adds six original bilingual instruction workflows and two packs. The previous 68 language files, 34 domain-rule lists and five ordered pack definitions were compared with the original archive and remain unchanged. Core application behavior and the 43-entry upstream reference catalog are unchanged. The archive allowlist now includes optional `.mjs` test scripts; no third-party dependency was added to the Python core.

## Local checks actually executed

| Check | Result and scope |
| --- | --- |
| Full standard-library unit suite | 137 passed: 131 retained and six new test methods |
| Repository validation | Skill metadata, catalog/rule consistency, supported structure and selected secret patterns passed |
| Generated offline index | Matches source rendering exactly |
| Catalog | 40 skills, 80 language variants, seven packs and 36 pack memberships |
| Single-skill installation | 80 EN/RU copies through the real installer; exact source, LICENSE and NOTICE bytes checked |
| New pack installation | 40 skill copies across two packs, two directory profiles and two languages; exact contents and destination order checked |
| Installation previews | No target creation; previous conflict, path, symlink and platform-alias tests retained |
| Chat export | Every skill and pack fits when exported individually at the default budget; largest pack is 8178 Unicode characters, below 16000 |
| Local HTML links | Seven local anchors passed; 62 external links were enumerated but not fetched by the local auditor |

Installation checks cover directory copies, not actual skill discovery or execution by an AI client. Character counts are not model token counts. The basic pattern screen is not a dedicated secret scanner or an independent security audit.

## Router regression evidence

All 168 historical query results were compared before and after the expansion, including ordered top-three results, scores, matched terms, domain cues and recommendation status. There were zero changed results. Historical top-one totals remain 58/58, 32/32, 41/42 and 22/36; the imperfect sets have not been relabeled or rewritten.

The new [32-case development set](../examples/router-v08-cases.json) passes 32/32 top-one expectations. It includes English and Russian positives, prior-domain tasks, unrelated queries and counterexamples found during review. A generic Russian scenario must not select a 3D scene workflow; crime/theatre scenes and power supplies must not trigger the unrelated factual/3D checks. The findings were used to narrow rules and are development regressions, not an unseen benchmark. Full current results and comparison counts are in [the recorded JSON](../examples/router-v08-results.json).

No LLM, token-efficiency, external-client or real-user-quality measurement is implied. Prefix matching still cannot understand arbitrary negation, context or polysemy; a user must select a suggestion explicitly.

## Browser checks

The local Python Playwright tests could not start because the installed Chromium wrapper has no executable. A separate Node/CDP DOM-event harness then passed on Windows using the existing Node 26.13.1 and Chrome 158.0.8127.108. This is not a claim that the Python Playwright scripts ran.

At each viewport, 1440×900 and 390×844, the harness verified all 40 skill identities, 80 source-pane hashes/Unicode lengths, seven pack controls, 200 Python/browser routing results and 94 Python/browser export hashes/lengths. It also checked language counters, source visibility, search, retained hidden selections, default/exact character limits, rejection without partial export, explicit route selection and horizontal overflow. Each viewport had zero page JavaScript errors and zero observed outbound page requests while page networking was disabled.

With application JavaScript disabled, all 40 skill identities remained available and a native mouse click opened the English instruction details. The owned temporary browser and profile were closed and removed. This does not audit browser background traffic or establish physical-device behavior.

The exact tested HTML SHA-256 is `a2d78365bc16f595b4bd26c34b7dd088285ed8a45c1c281a5994a443b3097902`. The [captured report](../examples/browser-v08-cdp-report.json), [Python-derived fixture](../examples/browser-v08-fixtures.json) and [optional harness](../tests/browser_cdp.mjs) are included for reproduction. Native clipboard, actual TXT download and secure-context download-page behavior were not exercised in this CDP run.

```sh
node tests/browser_cdp.mjs --browser /path/to/chrome --html docs/index.html --fixtures examples/browser-v08-fixtures.json
```

This optional check requires an existing Node 22+ runtime with built-in WebSocket and a compatible Chrome executable; only the recorded Windows/Node/Chrome combination was executed. It installs no packages and launches an isolated temporary browser profile.

## Reproduce the core gate

```sh
python tools/check.py
python tools/build_site.py --check
python tools/link_audit.py docs
python -m unittest discover -s tests -v
python tools/release.py build ../GIDEON-Open-Lab-0.8.0-check.zip
python tools/release.py verify ../GIDEON-Open-Lab-0.8.0-check.zip
```

Use a new archive path: the builder refuses to overwrite an existing artifact. Optional Playwright commands are documented in the browser test files and require a working browser installation. See [GitHub Actions](https://github.com/yuvion19/gideon-open-lab/actions) for the exact remote commit's six OS/Python configuration results; a local result alone does not establish remote CI success.

## Remaining boundaries

The six skills are instructions, not implementations of a queue, source-verification service, performance monitor or 3D validator. The referenced technical sources were read to review wording; external products were not installed or benchmarked for this release. The upstream catalog still has 16 dated source-license reviews, 27 pending reviews and no claimed runtime tests. [Practical workflow documentation](practical-skills.md) identifies source scope and expected outputs.

Archive manifests and SHA-256 comparisons establish byte consistency, not publisher identity or security. Physical-phone behavior, Safari, native clipboard permissions, real AI-client loading and secure-context download behavior require separate evidence and must not be inferred from a desktop viewport.
