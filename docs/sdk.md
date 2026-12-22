# GIDEON SDK — preview / Предварительная версия

This SDK is a local Python distribution of the existing library, not a model or autonomous agent. The wheel is assembled from an explicit source allowlist, preserving the original catalog, skills, licenses and tested functions. No runtime third-party dependencies, API calls or credentials are required. The `gideon-open-lab-sdk` distribution name is proposed; it is not a claim that the package is published or reserved on PyPI.

## Offline build and install

Python 3.10+, pip and a preinstalled setuptools >=77.0.3 build backend are required to build. The builder refuses an existing output directory and uses `--no-index --no-deps --no-build-isolation`. It never installs build dependencies. Run from a checked-out, reviewed source kit:

```sh
python tools/build_sdk.py ../wheelhouse
```

Install the resulting wheel into a dedicated virtual environment using `python -m pip install --no-index --no-deps PATH_TO_WHEEL` (replace the path with the actual produced filename). Use only a verified wheel from a trusted source. Python normalizes the source release-candidate version in wheel metadata.

```sh
gideon doctor
gideon route "browser compatibility"
gideon prompt --skill hyperflow --lang ru
gideon-mcp
```

`gideon-mcp` is a stdio server; configure a supported client to launch it instead of typing arbitrary text into its stdin. The SDK's client compatibility is not inferred from a successful package install.

Version 1.7 adds complete nested input schemas and successful structured MCP results alongside the existing JSON text. Known-tool argument errors are recoverable `isError` results; unknown tools and malformed protocol messages remain JSON-RPC errors. See the [launch/contract guide](mcp.md) and [optional official-client exchange](mcp-sdk-client.md). The server itself still uses only the standard library, and the six pure tools do not expose inference, resource observation or receipt I/O.

```python
from gideon_open_lab import doctor, suggest_skills, make_prompt, plan_tasks
print(doctor())
print(suggest_skills("browser compatibility"))
text = make_prompt(["hyperflow"], lang="ru")
print(plan_tasks([{"id": "review", "title": "Review the result"}]))
```

The API also exposes `list_skills`, `list_packs`, `get_skill`, `optimize_context`, `compare_answers`, `validate_extension` and `verify_extension`. These functions do not call models or execute supplied task text. The doctor checks bundled metadata and data availability, not installed agent-client behavior, network reachability or security posture. Keep API compatibility under test before declaring it stable.

## Extension registry descriptor v1

See [the machine-readable schema](../catalog/extension-schema.json). Submit a descriptor containing a namespace/name id, version, kind, declared license, source HTTPS URL without credentials/query/fragment (reachability is not verified), actual artifact size and SHA-256. The runtime validator is authoritative for additional bounds, URL and identifier rules. Validate and verify explicitly provided bytes using:

```sh
gideon-verify-extension PATH_TO_DESCRIPTOR --artifact PATH_TO_ARTIFACT
```

Without `--artifact`, the command validates metadata only. It never follows the source URL, extracts archives, loads plugins or executes code. The digest checks identity against a supplied descriptor; it is not a publisher signature, proof of safety or verification of the declared license. External content needs separate human review before distribution. Registry discovery, signed publisher identities, automated installs and a remote MCP service are outside this preview.

## По-русски

SDK предоставляет существующие навыки и локальные вычислительные функции как устанавливаемый пакет. Сборка использует проверенные файлы текущего репозитория, а не вторую копию библиотеки. Команда `gideon doctor` проверяет наличие ресурсов, `gideon route` рекомендует навыки, `gideon prompt` формирует инструкции, `gideon-mcp` запускает локальный сервер stdio. Реальный вызов модели и совместимость с каждым клиентом проверяются отдельно. Публикация в PyPI и MCP Registry пока не выполнена.

Формат расширений v1 описывает метаданные и хэш локального файла. Проверка целостности не означает доверия автору, проверки лицензии или безопасности содержимого. Автоматическое скачивание, импорт и исполнение расширений запрещены на данном этапе.

## Reproducible checks

`python tests/sdk_wheel_smoke.py ../wheelhouse` installs the exact wheel in a temporary environment and tests the installed entry points outside the source tree. Separate read-only SDK CI pins the build backend by wheel SHA-256, then builds and installs without network dependencies. Local source/wheel checks and remote workflow outcomes must be recorded separately. No source distribution is produced; the builder uses an explicit ASCII path allowlist and stages only public source bytes.

## Explicit lexical retrieval

`retrieve_context(documents, query, limit=5, budget=16000)` accepts only explicitly supplied document IDs and UTF-8 text. It returns BM25-ranked excerpts with normalized line ranges, an exact JSON context string and omission counts. It does not retrieve files, verify factual claims, execute retrieved instructions or generate answers. See [the Studio and retrieval guide](studio-retrieval.md). The MCP server now offers the same function with required arguments `documents`, `query`, `limit`, `budget`.

## Model selection and workflow API (1.3 preview)

`route_model(models, request)` checks explicit capabilities, context including reserved output, local RAM/VRAM, remote/paid permissions and integer API price estimates. `run_workflow(jobs)` executes six allowlisted pure local operations and blocks dependent steps after an unsuccessful model selection. [Contracts, examples and limitations](model-routing.md).

```python
import json
from pathlib import Path
from gideon_open_lab import route_model, run_workflow

payload = json.loads(Path("examples/model-routing.json").read_text(encoding="utf-8"))
print(route_model(**payload))
jobs = json.loads(Path("examples/model-routing-workflow.json").read_text(encoding="utf-8"))
print(run_workflow(jobs))
```

Run these examples from the extracted source kit after installing the wheel; examples are not bundled inside the wheel. The installed command `gideon model-route PATH_TO_JSON` reads one explicit bounded input and exits 0 for selection, 1 for no eligible model, or 2 for invalid input. MCP's sixth tool is `route_model` with required `models` and `request` arguments. It remains read-only. No model is executed and no spending balance is enforced.

## Local inference adapter (1.6 preview)

`plan_local(job)` is pure. `inspect_local(job, confirm_local_only=True, port=11434, timeout=60)` observes installed/loaded metadata without sending the prompt. `generate_local(job, confirm_local_only=True, port=11434, timeout=60)` separately opts into a generation request. Neither network operation is part of MCP or the pure workflow runner. See [the adapter contract](local-inference.md) for snapshot behavior, observation limits and structured failure stages. Installed entry point: `gideon-local-infer`; `--inspect` and `--execute` are mutually exclusive. The provider response is not independent proof of local execution, resource fit or billing. [Studio](studio.html) can prepare compatible JSON offline.

Both network APIs accept `require_resources=True` to collect a fresh client resource sample and block an insufficient or unknown budget. Default behavior is preserved. `observe_local_resources(include_gpu=False)` reads native memory facts without network access; GPU collection is explicit. `evaluate_resource_budget(requirements, observation, now_utc=UTC_ISO_STRING)` is pure and validates sample shape and age. `summarize_run_receipt(PATH)` reads one explicit bounded local journal and reports structural completion or uncertainty. New installed entry points: `gideon-resources [--gpu]` and `gideon-receipt PATH`; `gideon-local-infer --report NEW_PATH` creates receipts. These operations are not added to MCP or the pure workflow runner. See [resources](local-resources.md) and [receipts](run-receipts.md) for supported scope and limits.

По-русски: SDK умеет получить свежие сведения о памяти клиента, проверить заявленный бюджет и прочитать журнал запуска. Проверка ресурсов включается явно, не резервирует память и не доказывает работу настоящей модели. Журнал не содержит текста задания или ответа; неполный журнал не приводит к автоматическому повтору.

## 2.0 command-line entry points

The wheel also installs `gideon-install`, `gideon-token-plan`, `gideon-measure`, `gideon-doctor`, `gideon-team`, `gideon-memory`, `gideon-memory-transfer`, `gideon-hub`, `gideon-suite`, `gideon-receipt-audit` and `gideon-glb`. Each takes the arguments of the corresponding [source command](workbench.md). No publishing or account setup is required.
