# Portable chat prompts / Переносимые задания для ИИ

Use `chat_export.py` when your AI chat cannot install skills. It combines only explicitly selected bundled instructions, adds a blank task brief and reports the exact character count. It does not contact an AI service or execute an agent.

```sh
python tools/chat_export.py --skill hyperflow --lang ru
python tools/chat_export.py --skill code-review --skill test-design --lang en
python tools/chat_export.py --pack web-quality --lang ru --max-chars 12000
```

Copy the result into your preferred chat and fill in the task brief. Review instructions before sharing. The default budget is 16,000 Unicode characters, not tokens. A budget violation returns an error instead of silently shortening the instructions. The program writes UTF-8 to standard output, diagnostics to standard error. Redirect to a new file only if you intend to create it; shell redirection may overwrite an existing file.

## На русском

Экспортируйте один или несколько выбранных навыков либо один тематический набор. Скопируйте текст в обычный чат, заполните цель, разрешённые действия, ограничения и критерии проверки. Python нужен только для экспорта; для ручного копирования можно использовать каталог HTML. Не добавляйте пароли, закрытые документы и ключи. Команда не читает пользовательские проекты, не устанавливает навыки и не вызывает нейросеть. При превышении заданного бюджета уменьшите набор; результат не обрезается.

При распространении исходных инструкций сохраняйте условия Apache-2.0, включая LICENSE и NOTICE. / When redistributing the instructions, preserve the Apache-2.0 terms, including LICENSE and NOTICE.

## Browser exporter / Браузерный экспорт

Open `docs/index.html` and choose **Chat export**. Select one pack or individual skills, choose the output language, set the character budget and generate. Copy the text or save a UTF-8 `.txt` file. Inputs are not sent to an AI service or persisted. Manual selections are exported in alphabetical skill order; packs preserve registry order. For identical selection and ordering, the Python and browser implementations produce the same text. Changing a selection clears old output. The search field filters the list by English or Russian names and keywords without clearing selected skills; the counter includes selections hidden by the filter. If the clipboard is unavailable, select the output manually.

Откройте `docs/index.html` и перейдите к «Экспорт в чат». Выберите навыки или набор, язык и лимит символов. Скопируйте или сохраните TXT. Поиск по русским и английским словам не отменяет выбранные навыки. Счётчик учитывает и скрытые фильтром пункты. Никакие данные не отправляются в ИИ-сервисы.

Optional browser verification (requires Playwright and a Chromium installation, separate from the core standard-library tests):

```sh
python tests/browser_chat_export.py
```

Set `CHROMIUM_PATH` to an existing Chromium executable if needed. For the 0.8.0 catalog, the smoke test exercises 94 exact CLI/browser comparisons, character-budget behavior, locale switching, file download, clipboard fallback, reset, and mobile/desktop layout. Safari and real AI-client execution are not verified.

## 0.8.0 workflow packs / Наборы 0.8.0

Choose `cross-browser-web` for browser coverage, localization and performance checks, or `reliable-workflows` for source evidence and restart recovery. Both use the same explicit selection, ordering and strict character-budget behavior. The optional exporter check derives its cases from the current registry: 40 skills and seven packs in two languages produce 94 exact comparisons. A test definition is not an execution result; see [current verification](verification-v0.8.0.md).

An optional alternative uses an already installed Node/Chrome pair without npm packages: see the [0.8.0 CDP verification scope](verification-v0.8.0.md). That run compares rendered/exported text and routing; native clipboard and downloaded TXT bytes remain outside its recorded scope.
