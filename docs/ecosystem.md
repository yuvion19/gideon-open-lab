# GIDEON local ecosystem / Локальная экосистема

The [2.0.0-rc.1 workbench](workbench.md) adds an offline start screen, an Academy and 40 launcher commands. Core tools run locally with Python 3.10+ and its standard library; optional inference requires an already running Ollama server. The skills are instructions, not autonomous processes. No network account, model inference or paid API is required for the pure tools. Release 0.8.0 remains the separately published hosted baseline.

## Modules / Модули

| Module | Local implementation | Scope |
|---|---|---|
| Agent OS / Project Manager / HyperFlow | `tools/project_plan.py`, `tools/workflow_runner.py`, skill packs | Dependency validation, ready batches, approval gates. The existing workflow runner is sequential. The team command uses up to four local workers for six pure operations. No model is started. |
| Token Optimizer | `tools/context_optimizer.py`, `tools/context_budget.py` | Exact deduplication, mandatory blocks, priorities, character budget; optional arithmetic using measured token counts. Not a tokenizer. |
| Memory | `tools/local_memory.py` | Explicit project-scoped SQLite notes, source and creation time, search and confirmed deletion. No encryption or automatic recall; project scoping is logical, not OS-level access control. |
| AutoFix | `tools/python_diagnostics.py` | Python syntax diagnosis and conservative comment-whitespace patch preview, not autonomous bug repair. Never executes or writes user source. |
| Benchmark | `tools/paired_benchmark.py`, `tools/evaluate_router.py`, `tools/benchmark_suite.py` | Exact-answer comparison, router evaluation and [frozen suites](benchmark-suite.md) with independent pins and missing-result counts. No claimed model performance. |
| Security | `tools/check.py`, security and MCP packs | Repository validation, limited redacted secret-pattern screening, review workflows. Not a full vulnerability scanner. |
| MCP Hub | `tools/mcp_local.py`, bundled MCP skills | Six pure local tools over stdio (including explicit document retrieval and model selection). No arbitrary shell, filesystem, network or memory access. |
| 3D Toolkit | `tools/gltf_audit.py`, 3D packs | JSON glTF checks and a separate GLB 2.0 inspector with lossless embedded texture deduplication. No visual validation. |
| Web Starter | [Static starter](starter.html), web packs | Accessible offline HTML example. |
| Studio | [Offline editor](studio.html), [local job guide](studio-local.md) | Task graph and single-model job preparation, validated JSON export, no browser network or execution. |
| Local adapter | `tools/local_inference.py`, [contract](local-inference.md) | Pure preview, separately authorized metadata inspection or generation on loopback. Server observations do not verify free memory or local-only configuration. |
| Resource observation | `tools/local_resources.py`, [contract](local-resources.md) | Native client RAM and optional NVIDIA samples; pure admission check against declared needs. Unknown budgets block guarded execution; memory is not reserved. |
| Run receipts | `tools/run_receipt.py`, [contract](run-receipts.md) | Explicit append-only JSONL lifecycle, redacted summaries and bounded structural inspection. No automatic retry or proof of authenticity. |
| Free AI / Research Library | `catalog/tools.json`, research packs | External references only, source-license evidence where recorded. No assumption of ongoing free availability. |
| Installer | `tools/install_skill.py`, `tools/install_pack.py` | Preview-first, explicit apply, no overwrite. |

## Quick workflow

```sh
python tools/project_plan.py examples/project-plan.json
python tools/context_optimizer.py examples/context-blocks.json --budget 1200
python tools/paired_benchmark.py examples/paired-results.json
python tools/python_diagnostics.py tools/project_plan.py
python tools/install_pack.py agent-operations --target ../demo-skills --lang ru
python tools/chat_export.py --pack efficient-context --lang ru
```

The included examples are synthetic. `project_plan.py` trusts the supplied evidence reference, not its contents. A completed task must include a reference; an active/completed task with unmet prerequisites or missing required approval is rejected. Update task state in a reviewed copy of your JSON and rerun. Do not equate topological batches with concurrency limits or actual agent execution.

The context optimizer retains entire required blocks, rejects too-small budgets, drops only identical optional text and blocks that do not fit, and reports what it selected or omitted. Reserve separate space for the model response. No model-specific tokenizer is included; the measured-cost function accepts measured input/output token counts and explicit price per million in the same currency, excluding cache or other pricing categories unless accounted for separately.

## Memory / Память

Use a new local database **outside the public repository**, in a private directory with OS permissions that you control. The CLI creates the file if missing. The database is plaintext and not suitable for credentials or sensitive records. Command-line text may appear in shell history. Use the Python interface in a trusted process for sensitive workflows, but do not use this sample database as a secret store.

```sh
python tools/local_memory.py --db ../demo-notes.sqlite --project demo add decision-1 "Use offline HTML" --source synthetic-example
python tools/local_memory.py --db ../demo-notes.sqlite --project demo search offline
python tools/local_memory.py --db ../demo-notes.sqlite --project demo delete decision-1 --confirm
```

Search uses Unicode case folding and literal substring matching, including % and _. Deletion removes the logical row; backups or SQLite pages may retain copies. Export a bounded result via search and review it before sharing. No automatic synchronization.

## MCP stdio / Локальный MCP

This experimental implementation targets a small tools-only subset of the dated 2025-11-25 MCP protocol and accepts 2025-06-18 negotiation. It is not a complete SDK or a conformance claim. Alongside the dependency-free subprocess checks, a separate [official Python client trial](mcp-sdk-client.md) exercises the actual stdio exchange without a model call. No live Codex or Claude Code account is exercised. The server has no HTTP listener and reads only its bundled version and registry files. It does not expose memory or source file paths. The [MCP guide](mcp.md) documents complete nested schemas, structured results, error recovery and launch paths. Example launch command: `python tools/mcp_local.py`.

Protocol references:

- https://modelcontextprotocol.io/specification/2025-11-25/basic/transports
- https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle
- https://modelcontextprotocol.io/specification/2025-11-25/server/tools

## Русский: порядок работы

1. Выберите набор и сначала выполните предпросмотр установщика, без `--apply`.
2. Составьте граф задач из примера `examples/project-plan.json`. Завершённые задачи содержат ссылку на доказательство; сам планировщик не запускает процессы и не проверяет достоверность этой ссылки.
3. Передайте только необходимые блоки контекста в `context_optimizer.py`. Обязательные блоки не обрезаются, дополнительные исключаются при превышении бюджета. Считаются символы и байты, не токены модели.
4. Храните разрешённые записи памяти в отдельной локальной базе. Удаление логическое, шифрования нет. Запрещено помещать в неё пароли и API-ключи.
5. Для диагностики Python используйте `python_diagnostics.py`: проверка синтаксиса и предварительный diff очистки пробелов в комментариях. Для glTF — `gltf_audit.py` с явным путём к локальному `.gltf`, без открытия URI и бинарных ресурсов. Эти проверки не заменяют запуск программы или рендер.
6. Для сравнения ИИ самостоятельно получите реальные ответы на одинаковые задания и заполните `examples/paired-results.json` в копии. Инструмент сравнит точное совпадение, не вызывает модели.
7. Сервер MCP предоставляет шесть вычислительных инструментов. Установка в клиент и реальные вызовы модели проверяются отдельно.

## Publication / Публикация

Maintainer: [yuvion19](https://github.com/yuvion19). This is an independent public project, not an official product of an AI vendor. Code and skills use Apache-2.0; original educational prose uses CC BY 4.0. Keep private project data out of public changes.

## Unified CLI and local pipeline / Единый CLI и локальный конвейер

```sh
python tools/lab.py --help
python tools/lab.py workflow examples/local-workflow.json
python tools/lab.py plan examples/project-plan.json
```

The dispatcher invokes only bundled scripts, not arbitrary shell commands. The local workflow runner prevalidates the DAG, executes only six bounded pure functions, records input SHA-256, result status and blocked descendants, and can write an explicitly chosen new report with `--report`. Tasks run sequentially in deterministic dependency order, not as autonomous agents; there is no remote execution, retry loop or persistence of external effects. Reports contain supplied inputs/results and must be reviewed before sharing.

Локальный конвейер проверяет зависимости и выполняет шесть ограниченных вычислительных операций последовательно. Ошибка блокирует зависимые задачи; отчёт содержит хэш входа и результаты. Произвольные команды, сетевые вызовы и запуск моделей отсутствуют.

## Model policy / Политика выбора модели

The pure `route_model` operation and [model routing guide](model-routing.md) use explicit metadata, reserved output context, local memory and integer API cost estimates. A `no_eligible_model` result fails the step and blocks descendants. The pure `retrieve_context` operation keeps the existing bounded lexical retrieval contract; `no_match` is a valid empty result. The SDK exposes `run_workflow`; this pure runner does not invoke models, bind results implicitly, retry or execute remotely. A separate opt-in adapter is described in [local inference](local-inference.md).
