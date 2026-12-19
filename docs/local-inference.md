# Explicit local inference / Явное локальное исполнение

Version 1.5.0-rc.1. This optional adapter calls an already running trusted Ollama server on `127.0.0.1`. The core skill library, pure routing, SDK doctor, MCP and workflow runner remain usable offline without Ollama. No models are shipped or downloaded; a model license must be reviewed separately. The existing [offline Studio](studio.html) can now [prepare a compatible job](studio-local.md) without contacting the server.

## Preview first

From the extracted source tree:

```sh
python tools/lab.py local-infer examples/local-inference.json
```

The example is synthetic; it does not identify a real available model. The output shows the selected declared ID, local tag, expected digest, token limits, prompt byte count and hash. It performs no network request and does not echo the prompt. `blocked` means the routing policy, binding or declared context prevents a selection. The example must be replaced with actual measured or independently checked local metadata before execution.

## Request contract

The JSON has exactly five top-level fields: `models` and `request` follow the [model routing contract](model-routing.md); `bindings` explicitly maps each declared ID to a simple lowercase `name:tag` and exact lowercase 64-hex manifest digest; `prompt` is text; `context_tokens` is the requested context. Remote and paid permissions must be false, budget zero, capabilities exactly `["text"]`. Context is limited to 256–32768 tokens and output to 1–2048 tokens. Reserve at least the UTF-8 prompt bytes plus 16 as declared input tokens; this is a conservative input guard, **not** a model-specific tokenizer or a proof of fit. The selected model's declared context and memory checks must pass. Actual RAM/VRAM usage is not measured by this adapter.

## Execute only on a trusted cloud-disabled server

The operator must independently configure and verify the server's local-only mode. Ollama documents `OLLAMA_NO_CLOUD=1` or `disable_ollama_cloud` in server configuration. Configure and restart it yourself if appropriate; the adapter never changes settings or starts services. Obtain the name and digest from your own local model list; review the model license and ensure resources are sufficient. Do not copy the synthetic digest into a real job. No private prompts should be sent to a server whose provenance or cloud configuration is uncertain.

## Inspect without sending the prompt

After the pure preview, explicitly observe the trusted server with:

```sh
python tools/lab.py local-infer local-job.json --inspect --confirm-local-only
# Installed wheel:
gideon-local-infer local-job.json --inspect --confirm-local-only
```

Inspection sends only `GET /api/tags`, `POST /api/show` with the selected model name, and `GET /api/ps`. It never sends the prompt, requests generation, loads a model, pulls weights, changes services or saves the report automatically. A policy-blocked job returns before making a request. The input still contains a prompt so the same job can be validated consistently. The report includes its byte count and hash, not its text; fingerprints should also be treated as potentially sensitive metadata.

`status: "inspected"` means the checked metadata was accepted. It is not a guarantee of inference readiness. `observation` contains:

| Field | Meaning |
| --- | --- |
| `installed_size_bytes` | Server-reported installed model size; not a RAM requirement |
| `architecture_context_tokens` | Architecture context from model metadata; not an allocation measurement |
| `loaded` | Whether this exact name and digest appeared in the current loaded-model response |
| `loaded_context_tokens` | Reported current loaded context; missing value becomes `null` |
| `loaded_size_bytes`, `loaded_vram_bytes` | Reported loaded size/VRAM allocation; missing values become `null`, genuine zero remains zero |

`observed_at` records the client's UTC time after reading the responses, not a server hardware timestamp. The requests are not an atomic snapshot, and observations may become stale immediately. An unloaded model is a valid observation and may be loadable later. A different loaded context does not by itself reject a later explicitly configured context. None of these fields measures free host memory, reserves resources or proves fit: `memory_verified` and `server_local_only_verified` remain false. Generation performs its own fresh metadata checks and does not treat an earlier inspection as authorization or a reusable guarantee.

## Generate after review

```sh
python tools/lab.py local-infer reviewed-local-job.json --execute --confirm-local-only
```

With the SDK wheel installed the equivalent is `gideon-local-infer reviewed-local-job.json --execute --confirm-local-only`. Optional `--port` is an integer; there is no configurable host, URL, proxy, authentication header or remote fallback. Execution uses the numeric IPv4 loopback address and only `/api/tags`, `/api/show` and `/api/generate`. It rejects redirects, cloud/remote name markers and known remote metadata, requires a positive installed size and exact manifest digest, GGUF completion capability and adequate reported architecture context. It then sends at most one non-streaming raw text completion with `num_ctx` and `num_predict` limits. It checks reported completion, model name and token counts. A transport or postflight failure may happen after a request has been sent; it is not evidence that inference did not occur. No retry is performed. Socket timeout is an inactivity limit, not a hard end-to-end execution deadline or cancellation guarantee.

Before validation, inspection and generation take a private copy of the complete job. Later changes to the caller's prompt, binding or nested token limits cannot change that in-progress call. This fixes a 1.4 SDK defect where a result fingerprint could describe the old prompt while generation sent a changed one. It does not lock a server model tag or freeze external resources.

## Failure contract

Successful and policy-blocked results use JSON stdout. A provider/transport failure exits 2 and emits sanitized JSON on stderr. Invalid input or argument errors also exit 2, using a generic message or argparse help. Provider failures expose `error`, `stage`, `generation_may_have_started` and `retry_performed: false` through `LocalInferenceError.as_dict()`:

| `stage` | Could generation have started? |
| --- | --- |
| `preflight` | `false`: the adapter did not attempt `/api/generate` |
| `inspection` | `false`: metadata-only path |
| `generation` | `true`: conservative uncertainty, including failed send/read attempts |
| `postflight` | `true`: a generation response was received but rejected |

Do not automatically retry uncertain generation failures. No cancellation or proof of non-execution is supplied. Raw provider bodies, prompts and generated text are absent from these errors. `--inspect` and `--execute` are mutually exclusive; both require explicit `--confirm-local-only`.

A successful response is **server-reported completion**, not an independent hardware, model provenance or billing attestation. A loopback server could be a proxy, or change models between preflight and generation. Confirmation is an operator assertion, not automatically verified. Use external network isolation if a stronger guarantee is needed. Response data is untrusted text; it is not evaluated as commands or inserted into other jobs. The adapter is deliberately not exposed through MCP or the pure workflow runner. No actual provider execution has been verified in this release; the tests use a deterministic fake provider via real loopback HTTP.

## Python API

```python
import json
from pathlib import Path
from gideon_open_lab import plan_local, inspect_local, generate_local

job = json.loads(Path('examples/local-inference.json').read_text(encoding='utf-8'))
print(plan_local(job))
# After independently reviewing a real job and server, the operator may call:
# inspect_local(reviewed_job, confirm_local_only=True)
# generate_local(reviewed_job, confirm_local_only=True)
```

## По-русски

Сначала подготовьте JSON в Studio и выполните предварительную проверку без сети. Пример из исходников содержит вымышленные модель и хэш. Для реального запуска нужно самостоятельно подтвердить доверенный локальный Ollama, отключённое облако, лицензию, свободную память и идентификатор уже установленной модели с её SHA-256. Режим `--inspect --confirm-local-only` проверяет метаданные и показывает состояние загруженной модели без отправки текста задания. Неизвестные измерения остаются `null`; размер файла и занятая моделью VRAM не означают свободную память. Адаптер не доказывает локальность исполнения. `--execute --confirm-local-only` разрешает один запрос генерации; скрытых повторов, скачивания, внешних адресов и платных вызовов в адаптере нет. Ошибка сообщает этап и возможность уже начавшейся генерации. Сгенерированный текст не исполняется.

## Primary technical references

- [Ollama list models](https://docs.ollama.com/api/tags)
- [Ollama loaded model observations](https://docs.ollama.com/api/ps)
- [Ollama model details](https://docs.ollama.com/api-reference/show-model-details)
- [Ollama generate](https://docs.ollama.com/api/generate)
- [Ollama local/cloud configuration](https://docs.ollama.com/faq)
