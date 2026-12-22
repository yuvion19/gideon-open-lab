# Frozen benchmark suites / Фиксированные наборы проверок

The source CLI extends the existing paired exact-answer comparator with a fixed
case denominator and an independently retained suite digest. It does not execute
models, fetch data, verify model identity, or estimate cost or speed.

1. Prepare a reviewed local JSON object with `schema_version: 1` and `cases`.
   Each case has a unique lowercase ASCII `id`, a nonempty `prompt`, and an
   `expected` string. Freeze it before collecting results. Keep the original
   source and record the suite SHA-256 separately in a trusted location.
2. Collect baseline and candidate answers under controlled conditions. Supply
   `schema_version`, `suite_sha256`, and a `cases` list with `id`,
   `prompt_sha256`, `baseline` and `candidate`. Use `null` for missing answers;
   an empty string is an observed answer. Omitted cases remain in the denominator.
3. Score against the previously retained pin, not a digest copied from an
   untrusted results packet. Unknown cases, repeated IDs and changed prompt
   fingerprints or references are rejected. Only jointly observed cases enter
   the paired comparison. Counts of correct, missing and observed answers are
   reported for each side, without returning answer text.

## Offline example

The three JSON files below contain **hand-authored synthetic answers**, not AI
measurements. The example deliberately contains one missing answer and one
trailing newline mismatch. To inspect the manifest:

```sh
python tools/benchmark_suite.py freeze examples/benchmark-suite.json
python tools/benchmark_suite.py score examples/benchmark-suite-manifest.json examples/benchmark-suite-results.json --pin cd7b4b44d7ebe14af25261e133db820ff269a72d9fe85caaa68c4b364f176d67
```

Expected: four frozen cases; baseline 3 correct of 4 observed; candidate 2
correct of 3 observed and one missing; three paired cases (one win, one loss,
one tie). Exit code 1 means incomplete coverage, 0 means complete coverage
(not necessarily correct answers), and 2 means invalid/unreadable data.

Limits: 1–256 frozen cases, 20,000 UTF-8 bytes per text, 2 MB per input and
aggregate text budget. Exact UTF-8 bytes are compared; normalization,
case-folding, whitespace stripping, semantic grading and statistics are not
performed. Hashes can expose equality or enable guesses of short text; they are
not encryption. Keep private prompts, outputs, manifests and identifiers out of
the public repository. A trusted pin identifies a reviewed byte-level task
contract; it does not prove provenance, that supplied answers came from models,
that evaluation was blinded, or that real-world quality improved.

## Русский

Сначала зафиксируйте задания и эталонные ответы командой `freeze`, сохраните
контрольную сумму набора отдельно. Соберите ответы двух систем на одинаковые
задания и передайте их в `score` вместе с исходной контрольной суммой. Пропуски
не исчезают из знаменателя. `null` означает отсутствие ответа, пустая строка —
реально переданное значение. Сравнение строго побайтовое, без изменения текста.
Утилита не запускает ИИ и не подтверждает происхождение результатов. Пример
выше синтетический; его нельзя выдавать за независимый бенчмарк моделей.
