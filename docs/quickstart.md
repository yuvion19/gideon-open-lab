# Quick start

1. Read the English or Russian README and identify one task, such as a bug fix or an audit.
2. Open the matching SKILL.md and give the agent your goal, allowed paths, constraints and acceptance checks. In a text-only chat, paste only the needed snippets. Do not assume it can read files, execute commands or publish.
3. If using a local agent, copy one skill with `tools/install_skill.py` into a directory your client recognizes. Check the client's documentation before enabling any tool permissions.
4. Before work, capture a baseline and agree on a rollback boundary. Prefer small changes. Run real verification when tools exist; otherwise produce reproducible commands and label execution unverified.
5. Review the result with a different method or independent reviewer for consequential changes. Store only non-sensitive evidence in a public contribution.

For context sizing, use `python tools/context_budget.py docs/quickstart.md docs/recipes.md --max-chars 12000`. The tool reports characters and bytes, not a model's actual token count. Expect exit code 0 for this example. Exit code 2 with “Character budget exceeded” means the selected files exceed the limit. Choose a smaller set.

Для оценки объёма выполните команду выше. Она считает символы и байты. При превышении лимита утилита вернёт код 2. Сократите список файлов и повторите проверку.


## Start without coding / Начало без программирования

1. Open the [public library](https://drevniy-rusalka-qy3.pusk.io/) or the downloaded `docs/index.html`. Choose EN or RU.
2. Select a skill for one task, such as [test design](../skills/test-design/SKILL.md) or [code review](../skills/code-review/SKILL.md). Read it first, then copy its instructions into your preferred chat.
3. Add a small, non-sensitive example and a clear acceptance check. A chat with no tools cannot actually execute a test; request commands and a list of unverified assumptions instead.

Пример: откройте [навык проверки кода на русском](../skills/code-review/SKILL.ru.md), скопируйте инструкцию и добавьте следующее задание:

> Проверь следующий вымышленный фрагмент кода на ошибки и предложи минимальные исправления. Объясни, как проверить результат. Не утверждай, что тесты выполнены, если у тебя нет среды запуска.

Для работы в бесплатном чате установка Python не нужна. Для локального установщика сначала прочитайте [руководство](clients.md) и выполните команду без `--apply`. Результат работы любого ИИ нужно проверять отдельно.

## Choose a workflow / Выберите способ работы

| Your environment | Start with |
| --- | --- |
| Phone or ordinary free AI chat | [Open Chat Export](https://drevniy-rusalka-qy3.pusk.io/#chat-export), choose one skill or pack, review and copy the prompt, then fill in the task |
| Offline browser | Open the extracted `docs/index.html`; use the exporter without any account or API |
| Terminal with Python 3.10+ | `python tools/chat_export.py --skill hyperflow --lang ru` |
| Local coding agent | Read [client installation](clients.md); run a dry run before applying an install |

Для телефона и бесплатного чата достаточно выбрать один навык или набор, скопировать текст и заполнить цель. Для работы без интернета распакуйте архив и откройте `docs/index.html`. Для агента с доступом к файлам сначала проверьте настройки клиента. Не вставляйте конфиденциальную информацию и не считайте ответ модели доказательством выполнения.

## Help improve the library / Помогите улучшить библиотеку

Use the [public issue forms](https://github.com/yuvion19/gideon-open-lab/issues/new/choose) to share a reproducible problem or an original suggestion. Include the version and a synthetic example; do not include private prompts, credentials or customer data. The [CI page](https://github.com/yuvion19/gideon-open-lab/actions) shows actual automated results, not a model-quality rating.

## Choose a practical pack / Выберите практический набор

In Chat Export, select `cross-browser-web` for a multilingual website release or `reliable-workflows` for an interrupted batch process. Set the output language, generate the text and fill in the goal and allowed actions. For one exported 3D scene, select `3d-scene-validation` directly. The [workflow guide](practical-skills.md) explains the expected evidence; a copied instruction alone does not run checks.

В экспорте в чат выберите набор «Браузеры и многоязычный веб» или «Надёжные рабочие процессы», затем язык и цель. Для отдельной 3D-сцены доступен навык «Проверка 3D-сцены». Укажите доступные инструменты: если чат не умеет запускать программу, результатом будут инструкции и перечень непроверенного.
