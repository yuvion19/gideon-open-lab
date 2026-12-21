# Batch receipt audit / Сводный аудит запусков

The optional source CLI combines explicit run receipt files using the existing
`summarize_run_receipt` validator. It does not launch a model, retry an uncertain
run, scan folders, open URLs or write output files.

```sh
python tools/receipt_audit.py inspect-run.jsonl execute-run.jsonl
```

Provide 1–64 paths to existing receipts in a trusted directory. Identified run
IDs must be unique; a duplicate or conflicting copy fails the entire report.
An incomplete file with no readable identity is counted as a file, not as a
known distinct run. Output is aggregate only: mode/state counts, number of
unidentified files, server-reported completions, and known token totals. A zero
`known_runs` count means the associated sum has no observed data. Uncertain
identified execute failures/incomplete runs are counted separately; unidentified
incomplete files are also unresolved, not proof that no generation began.

Exit codes: 0 all receipts structurally completed; 1 at least one blocked,
failed or incomplete receipt; 2 invalid, duplicate or unreadable input.
No output text, prompt text, filenames, IDs or hashes are included in the report.
The report does not establish authenticity, runtime, latency, throughput,
resource fit, billing or actual model execution. See [receipt contract](run-receipts.md).

## Русский

Передайте явные пути к 1–64 журналам. Утилита проверяет их существующим
валидатором, считает итоги по режимам и состояниям, отдельно учитывает
неопределённые запуски и известные счётчики токенов. Повторный идентификатор
запуска отклоняется. Пустые или неполные журналы без идентификатора считаются
файлами, а не уникальными запусками. Ноль известных измерений не означает
нулевой расход. Генерация, сеть и повторный запуск не выполняются. Это
структурный аудит, а не доказательство выполнения модели или её скорости.
