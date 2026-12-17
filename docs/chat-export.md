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

## Browser preview / Браузерная предварительная версия

Open `docs/index.html` and choose **Chat export (preview)**. Select one pack or individual skills, choose the output language, set the character budget and generate. Copy the text or save a UTF-8 `.txt` file. Inputs are not sent to an AI service or persisted. Manual selections are exported in alphabetical skill order; packs preserve registry order. For identical selection and ordering, the Python and browser implementations produce the same text. Changing a selection clears old output. The search field filters the list by English or Russian names and keywords without clearing selected skills; the counter includes selections hidden by the filter. If the clipboard is unavailable, select the output manually.

Откройте `docs/index.html` и перейдите к «Экспорт в чат (предпросмотр)». Выберите навыки или набор, язык и лимит символов. Скопируйте или сохраните TXT. Поиск по русским и английским словам не отменяет выбранные навыки. Счётчик учитывает и скрытые фильтром пункты. Никакие данные не отправляются в ИИ-сервисы.

Optional browser verification (requires Playwright and a Chromium installation, separate from the core standard-library tests):

```sh
python tests/browser_chat_export.py
```

Set `CHROMIUM_PATH` to an existing Chromium executable if needed. The smoke test exercises 78 exact CLI/browser comparisons, character-budget behavior, locale switching, file download, clipboard fallback, reset, and mobile/desktop layout. Safari and real AI-client execution are not verified.
