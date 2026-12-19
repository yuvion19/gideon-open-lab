# Studio local job builder / Задание для локальной модели

Open [Studio](studio.html#local-run) in a browser. Version 1.5 extends the existing task planner with a separate form that exports the [local inference contract](local-inference.md). The page is self-contained and makes no network requests. It does not start Python, contact Ollama, download a model, reserve memory or execute the prompt.

## Prepare a reviewed job

1. Enter one already installed GGUF text model's local `name:tag`, exact lowercase SHA-256 manifest digest and an ID for this job. Names with a URL, registry namespace, `cloud` or `remote` are rejected.
2. Enter the model's declared context/output limits, estimated RAM and VRAM requirements for the requested context, and available RAM and VRAM that you have checked. Blank resource fields remain unknown and block export. Enter zero only when it is a deliberate, checked value. Model file size is not a RAM requirement.
3. Enter the prompt and requested limits. The page shows its UTF-8 byte count. Reserve at least that count plus 16 for input; this guard is not a model tokenizer. Input reserve plus maximum output must fit the requested context and the model's declared limits.
4. Preview and download `local-job.json`. It contains the full prompt. Editing a field invalidates the displayed preview; invalid values disable both preview and download. A language switch preserves your entries. Save before closing the tab: there is no persistent browser storage.

The builder deliberately supports one local model with text completion, zero declared API tariffs and remote/paid permissions disabled. It does not import provider credentials or construct commands from user-entered names or prompts. More complex policy jobs can still be prepared directly using the documented Python contract.

## Continue in the terminal

With the SDK wheel installed, run in the directory containing the saved JSON:

```sh
gideon-local-infer local-job.json
```

This first command performs no networking. After independently checking a trusted cloud-disabled local server, inspect its metadata without sending the prompt:

```sh
gideon-local-infer local-job.json --inspect --confirm-local-only --require-resources --report inspect-run.jsonl
```

A separate explicit execution request is:

```sh
gideon-local-infer local-job.json --execute --confirm-local-only --require-resources --report generation-run.jsonl
```

From the source tree, replace `gideon-local-infer` with `python tools/lab.py local-infer`. The page itself never runs these commands. Server inspection, model execution and resource assertions retain the [adapter's documented trust boundaries](local-inference.md). A valid form is not proof of installation, resource fit, server provenance or model license.

Version 1.6 adds the explicit resource gate and separate new receipt filenames to these examples. An unknown or insufficient client memory budget blocks the guarded operation. The journal must be writable before any HTTP request and is never overwritten. Inspect it with `gideon-receipt generation-run.jsonl`; it reports completion or uncertainty without repeating the request. Resource sampling does not reserve memory, and journal structure does not prove inference. See [resources](local-resources.md) and [receipts](run-receipts.md).

В версии 1.6 примеры команд включают свежую проверку памяти и журнал без текста запроса и ответа. Недостаточные или неизвестные ресурсы блокируют запуск. Для каждой операции требуется новое имя журнала; проверка журнала ничего не запускает повторно. Studio только показывает команды и сохраняет JSON задания.

## По-русски

В [Studio](studio.html#local-run) появилась форма подготовки одного задания для уже установленной локальной модели. Укажите точное имя, SHA-256, ограничения модели и проверенные вами ресурсы. Пустая память не превращается в ноль. Оценка потребления памяти должна относиться к выбранному контексту. Нулевая VRAM допустима только как явно введённое значение для подходящего режима.

Введите запрос, задайте контекст и предел ответа. Резерв входа — минимум число байтов UTF-8 плюс 16; это технический ограничитель, а не точное число токенов. Скачиваемый JSON содержит весь запрос. Изменение полей убирает устаревший предпросмотр, ошибка блокирует скачивание. RU/EN сохраняет введённые данные. После закрытия вкладки данные теряются, если JSON не сохранён.

Далее используйте три отдельные команды выше: проверка без сети, проверка метаданных доверенного локального сервера без отправки запроса, затем явно разрешённая генерация. Studio не обращается к серверу и не запускает команды. Все значения памяти в форме введены пользователем, а не измерены приложением.

## Reproducible checks

`tests/test_studio_local.py` executes the actual inline builder under Node and compares schema/eligibility with Python `plan_local`. It skips explicitly if Node is absent; the SDK itself does not require Node. These checks cover Unicode, UTF-8 reserve boundaries, unknown and insufficient memory, model identifiers and exact integer limits.

The optional real-browser checks use Python-generated expectations and an already installed Chromium browser. They require Node 22 or newer and no npm dependencies:

```sh
python tests/studio_local_fixtures.py /tmp/studio-local-fixtures.json
node tests/browser_studio_local_cdp.mjs --browser /path/to/chrome --html docs/studio.html --fixtures /tmp/studio-local-fixtures.json
```

The fixture generator refuses to overwrite an existing output. The browser check owns a new temporary profile; it compares job and graph contracts, uses actual Blob downloads, checks RU/EN state retention, invalidation, literal text and two viewport widths. Its result report distinguishes a successful run from a launch failure. It does not establish Safari, physical phone or actual model compatibility. Python/Playwright checks are also available in `tests/browser_studio_local.py` for environments where both dependencies already exist.
