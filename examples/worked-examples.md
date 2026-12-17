# Worked examples / Практические примеры

## 1. Route and install a skill

Create a disposable folder `demo-project` beside the extracted lab. From the lab directory:

```sh
python tools/skill_router.py "контекст токены"
python tools/install_skill.py hyperflow --client codex --project ../demo-project --lang ru
python tools/install_skill.py hyperflow --client codex --project ../demo-project --lang ru --apply
```

Expected: `hyperflow` is a ranked match; dry run creates no files; the applied install produces `SKILL.md`, `LICENSE`, `NOTICE`. Running apply again must fail without modifying them. The agent itself is not started.

## 2. Compare context size without making token claims

```sh
python tools/context_budget.py skills/hyperflow/SKILL.md
python tools/context_budget.py skills/hyperflow/SKILL.ru.md
python tools/evaluate_router.py --repeats 20
```

Expected: the first two commands return counts of characters and bytes. Those are not model tokens. The final command reports deterministic router accuracy on labeled synthetic tasks and local processing times, not an LLM quality or speed benchmark. Read all misses rather than using a successful top-3 match as proof of skill execution.

## 3. Verify a downloadable release

From the extracted source tree, specify a new archive path outside the tree:

```sh
python tools/check.py
python tools/build_site.py --check
python -m unittest discover -s tests -v
python tools/release.py build ../lab-example.zip
python tools/release.py verify ../lab-example.zip
```

Expected: the build is validated, the archive has a content manifest, and verify reports its checksum. Rebuilding to an already existing path is deliberately rejected. Inspect licenses and sensitive information before uploading anything; manifest verification is not a security certification.

## 4. Browser-only handoff

Paste a single appropriate skill followed by this task brief (synthetic):

> A static library page has filters that hide all entries after reset. Goal: restore all 3 entries after pressing Reset. Allowed changes: filter/reset logic only. Acceptance: empty search, category set, reset, keyboard focus, unchanged unrelated cards. Return a complete patch and explicit test steps. If you cannot run them, label them untested.

The expected output is a minimal patch, a regression test or reproducible test steps, and a factual execution report. It is not evidence that a specific AI client will comply.

Все примеры используют локальные инструменты или вымышленные данные. Они не требуют доступа к приватным проектам или ключам API.
