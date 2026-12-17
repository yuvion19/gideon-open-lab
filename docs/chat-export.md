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
