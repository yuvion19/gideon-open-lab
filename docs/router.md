# Skill router / Подбор навыков

The 0.5 router combines the existing exact keyword registry and explicitly authored domain cues from `catalog/router-rules.json`. Tokens are normalized using Unicode NFKC, lowercased, and Russian ё is treated as е. Rules such as `нейросет* видеокарт*` require both cues, with `*` denoting a controlled word prefix. Cue words can occur in any order. The score is a heuristic, not a probability. It cannot reliably understand negation, intent, word order, arbitrary languages or all inflections. Broad keywords have reduced weight and repeated aliases have capped bonuses.

## Use / Использование

```sh
python tools/skill_router.py "Нейросети для видеокарты" --json
python tools/skill_router.py "keyboard accessibility WCAG" --limit 3
python tools/skill_router.py "контекст токены" --legacy
```

In the HTML task builder, enter a goal and click Suggest skills from goal / «Подобрать навыки по цели». Review each candidate's evidence, explicitly select a skill, then generate the brief. No installation, agent execution, external calls or automatic skill selection occurs. The query stays in the page for browser use. Avoid putting private content in the goal.

| Status | Meaning / Значение |
| --- | --- |
| no-match | No qualifying cues / Нет подходящих признаков |
| weak | Top score below 4 / Слабое совпадение |
| ambiguous | Top two scores differ by at most 2, unless weak / Несколько близких вариантов |
| suggested | Higher heuristic score and margin / Возможный вариант, требующий проверки |

A suggested result can still be wrong. Always inspect the instructions and the fit to the actual task. A weak or ambiguous result is an invitation to select manually, not an instruction to execute. The router is not a safety classifier or an access-control mechanism.

## Reproduce / Воспроизведение

```sh
python tools/evaluate_router.py --cases examples/router-v05-holdout-cases.json --engine legacy
python tools/evaluate_router.py --cases examples/router-v05-holdout-cases.json --engine hybrid
python -m unittest discover -s tests -v
```

The legacy engine reproduces the older exact-match algorithm. The new rules were designed with the known 32-case set and the new 42-case development set visible. The final 36-case exercise set was written after rule freeze by the same assistant, without further ranking changes. All sets are synthetic, not independently collected data. Full rankings and uncertainty labels are preserved in `examples/router-v05-results.json`. Timings measure local lookup only, not model latency, token usage or client skill execution.

Contributors: add domain cues rather than full sentences copied from benchmarks. Add separate evaluation cases, report both matches and errors, and regenerate the site. See [verification](verification.md).

## 0.8.0 expansion

Six added domains use explicit phrases and controlled prefixes. Russian scene-check rules require a 3D/3Д cue so that words such as “сценариев” do not route generic test scenarios to 3D validation. The 32 cases in `examples/router-v08-cases.json` are labeled development/regression examples authored with the rules visible. They are not an unseen or independent quality benchmark. Historical fixtures and saved result files remain unchanged. See [the release verification report](verification-v0.8.0.md) for before/after ranking comparisons and execution scope.
