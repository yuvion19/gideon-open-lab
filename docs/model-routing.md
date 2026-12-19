# Model routing / Выбор модели

**Preview 1.3.0-rc.1.** `route_model(models, request)` selects a candidate from explicit metadata. It checks capabilities, context, declared memory requirements and declared API prices. It never calls a model, discovers installations or reserves money. The existing `route` command recommends **skills**; `model-route` evaluates **model configurations**.

**По-русски:** модуль выбирает подходящую конфигурацию по переданному каталогу, требованиям задачи и ограничениям. Доступность, возможности, память и цены задаёт вызывающая сторона. Выбор не подтверждает работоспособность модели и не запускает её.

## Try it / Запуск

From the reviewed source directory:

```sh
python tools/lab.py model-route examples/model-routing.json
python tools/lab.py model-route examples/model-routing-blocked.json
```

After installing the local wheel described in [the SDK guide](sdk.md):

```sh
gideon model-route PATH_TO_MODEL_ROUTING_JSON
```

Both examples use synthetic model records and prices, not a live provider catalog. The blocked example demonstrates an unmet policy. CLI exit codes are `0` for a selected candidate, `1` for no eligible candidate, and `2` for invalid or unreadable input.

Оба примера используют вымышленные конфигурации и тарифы. Файл содержит ровно два верхних поля: `models` и `request`. CLI принимает явно указанный обычный UTF-8 JSON-файл размером до 1 000 000 байт. Повторяющиеся ключи, дробные числа, NaN/Infinity и конечная символическая ссылка отклоняются. Эта проверка не изолирует файловую систему.

Installed Python API:

```python
from gideon_open_lab import route_model

# models and request are explicit dictionaries matching the tables below.
result = route_model(models, request)
print(result["status"], result["selected"])
```

The sixth read-only MCP tool, `route_model`, requires exactly `models` and `request`. It uses the same selection function. Its transport limits also apply; no external client compatibility is implied.

## Input contract / Поля

Every listed field is required; unknown fields are rejected. A model catalog may contain **0–100** records. An empty catalog produces `no_eligible_model`.

### Each model / Каждая модель

| Field | Meaning / Значение |
| --- | --- |
| `id` | Unique lowercase ASCII ID: 1–64 characters, first character a letter or digit, then letters, digits, `.`, `_`, `-`. |
| `location` | `local` or `remote`: declared execution location / заявленное место исполнения. |
| `availability` | `available`, `unavailable`, or `unknown`. Only `available` is eligible. |
| `capabilities` | 1–16 distinct lowercase ASCII labels, such as a synthetic `text` capability. These are assertions, not quality scores. |
| `context_tokens` | Effective configured context capacity, or `null` / настроенное окно контекста либо неизвестное значение. |
| `max_output_tokens` | Configured output limit, or `null`. |
| `ram_mib`, `vram_mib` | Declared requirements for this configuration in MiB, or `null`. Remote candidates do not use these memory checks. |
| `input_microusd_per_million` | Declared input price in integer micro-US dollars per million tokens, or `null`. |
| `output_microusd_per_million` | Declared output price in the same units, or `null`. |
| `priority` | Integer 0–100; higher breaks a price tie. A declared preference, not measured intelligence or quality. |

### Request / Запрос

| Field | Meaning / Значение |
| --- | --- |
| `capabilities` | All required labels must appear in the model record / требуются все перечисленные возможности. |
| `input_tokens` | Declared input quantity, including caller-accounted overhead; may be zero. |
| `max_output_tokens` | Positive output reserve / резерв выходных токенов. |
| `available_ram_mib`, `available_vram_mib` | Explicit resource budgets or `null`; not automatically measured. |
| `max_cost_microusd` | Nonnegative per-request API cost threshold in integer micro-US dollars. |
| `allow_remote` | Boolean permission within this plan to consider remote candidates. |
| `allow_paid` | Boolean permission within this plan to consider any positive declared API rate. |
| `policy` | `local_first` or `lowest_cost`. |

Token values are bounded by 10 000 000, memory by 10 000 000 MiB, and prices and cost threshold by 1 000 000 000 000. Boolean values are not accepted as integers. Capability labels begin with `a`–`z`, continue with lowercase letters, digits, `_` or `-`, and contain at most 32 characters.

`null` means unknown. Unknown context, output limit or either price excludes the candidate. A local candidate also needs known requirements and known available values for both RAM and VRAM. All local memory comparisons are independent; no automatic CPU/GPU offloading is inferred.

## Selection and cost / Порядок и стоимость

The total required context is **input plus reserved output**. The output reserve must also fit the model's separate output limit. Each failed condition is returned in `rejected[].reasons`; no constraint is silently relaxed.

One micro-US dollar is `0.000001 USD`. All arithmetic uses integers:

```text
numerator = input_tokens * input_rate + max_output_tokens * output_rate
estimated_cost_microusd = ceil(numerator / 1_000_000)
```

The combined amount is rounded upward once. Any positive input or output rate requires `allow_paid=true`, even if that rate contributes nothing to this request. There is no currency conversion or built-in provider price list.

Eligible candidates are ordered by:

| Policy | Order |
| --- | --- |
| `local_first` | Local before remote; then lower cost, higher priority, ascending ID. |
| `lowest_cost` | Lower cost; then higher priority, ascending ID, regardless of location. |

The result contains `status` (`selected` or `no_eligible_model`), `selected` (ID or `null`), `estimated_cost_microusd`, `ranked`, `rejected`, `policy` and `cost_scope`. All four flags remain **false**: `model_executed`, `network_used`, `metadata_verified`, `budget_enforced`.

По-русски: результат объясняет выбор и отказы. Стоимость рассчитана по переданным количествам токенов и двум тарифам. Ограничение бюджета применяется при выборе, но деньги не резервируются и будущий счёт не контролируется. `allow_paid` и `allow_remote` не являются разрешением для отдельного исполнителя совершать вызовы.

## Pure workflows / Локальные последовательности

The SDK also exports `run_workflow(jobs)`. Its six allowlisted operations are `optimize_context`, `compare_answers`, `diagnose_python`, `audit_gltf`, `retrieve_context` and `route_model`. A routing result with no eligible model marks that job failed and blocks dependent jobs. Dependencies control order and failure propagation; outputs are not automatically substituted into another job's arguments. Jobs run sequentially after graph validation.

Исполнитель обрабатывает явно переданные данные шестью локальными функциями. Он не запускает текст задачи, нейросети, команды оболочки или произвольные плагины. Поиск и выбор модели можно включить в один граф, но передача данных между ними требует явного указания аргументов. Studio остаётся редактором плана, а не средой исполнения Python.

## Limits and future adapters / Границы

Selection does not verify availability, capability quality, tokenizer accuracy, memory fit or prices. Declared memory requirements must describe the intended context and execution configuration; model file size alone is insufficient. API estimates exclude hardware, electricity, taxes, retries and other tariffs. No provider benchmark, savings claim or live inference is implied.

Future provider adapters must keep discovery, authorization and execution separate from this function. LiteLLM already provides dispatch and routing strategies; its documentation informed this separation. Ollama lists installed models through `/api/tags`, details through `/api/show`, and loaded models through `/api/ps`. A local Ollama endpoint can represent remote models: localhost alone does not establish local execution. Architecture metadata and allocated context must remain distinct.

Ограничения обязательны и для будущих адаптеров: неизвестные данные нельзя заменять нулевыми, а локальный адрес сервера нельзя считать доказательством локального исполнения. Сам маршрутизатор не подключает провайдеров. Отдельный [адаптер локального исполнения](local-inference.md) требует явного запуска и проверки метаданных сервера.

Primary references / Первичные источники:

- [LiteLLM routing strategies](https://docs.litellm.ai/docs/router/learn/strategies)
- [Ollama model listing](https://docs.ollama.com/api/tags)
- [Ollama model details](https://docs.ollama.com/api-reference/show-model-details)
- [Ollama running models](https://docs.ollama.com/api/ps)
- [Ollama API types, including remote model metadata](https://github.com/ollama/ollama/blob/main/api/types.go)
- [Ollama local/cloud configuration](https://docs.ollama.com/faq)
