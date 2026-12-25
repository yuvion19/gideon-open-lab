# GIDEON Open Lab 2.0.0-rc.1

[English](#english) · [Русский](#русский) · [Catalog](index.html) · [Studio](studio.html) · [SDK](sdk.md)

## Русский

Распакуйте архив и откройте `docs/index.html`. Нажмите RU, напишите «Проверь репозиторий» и выберите подходящий навык. Проверьте задание, отредактируйте его и сохраните TXT. Никакой текст не отправляется в чат автоматически. Подбор работает по правилам. Знак ≈ означает предполагаемое исправление опечатки. Не вставляйте секреты.

Десять уроков GIDEON Academy содержат команды и вопросы для самопроверки. Прогресс хранится до обновления страницы. Калькулятор принимает ваши измеренные счётчики и три ставки в долларах за миллион токенов. Укажите кэш как часть общего входа. Пример использует вымышленные значения.

Для команд откройте терминал в корне распакованного проекта. Нужен Python 3.10 или новее. В Windows при необходимости замените `python` на `py -3`. Все примеры ниже, кроме явно отмеченных операций с файлами, рассчитаны на работу без установки дополнительных пакетов и подключения к сети.

| Задача | Команда | Что проверить |
| --- | --- | --- |
| Подбор навыка | `python tools/lab.py route "Проверь репозитроий" --json` | В первой строке рекомендаций ожидается repository-onboarding. Выбор ручной. |
| Установка | `python tools/lab.py install hyperflow code-review --target ./local-skills --lang ru` | Сначала посмотрите план. Добавьте --apply для копирования. Поддерживаются несколько --pack и профили --client codex или claude-code вместе с --project. |
| Бюджет контекста | `python tools/lab.py token-plan examples/token-plan.json` | Обязательная цель и два наиболее ценных совместимых блока помещаются в бюджет. Счётчики задаёт пользователь. |
| Расходы и скорость | `python tools/lab.py measure examples/measurements.json` | Обе пары содержат замеры времени. Расходы сопоставимы у одной пары. |
| Проверка папки | `python tools/lab.py doctor .` | Проверяются поддерживаемые файлы в доверенной папке. Опция --patches добавит локальные фрагменты кода. |
| Команда исполнителей | `python tools/lab.py team examples/team.json --workers 2` | Сначала просмотрите план. Для выполнения добавьте --run. Проверенный этап разрешайте отдельно через --approve evaluate. |
| Память | `python tools/lab.py memory --db ../demo.sqlite --project demo search решение` | Поиск учитывает проект, регистр русских букв значения не имеет. SQLite может создать отсутствующую базу. |
| Локальные модели | `python tools/lab.py hub examples/model-routing.json` | Пример содержит условные модели. --observe запрашивает память компьютера, --gpu дополнительно проверяет NVIDIA. |
| Сравнение ответов | `python tools/lab.py suite freeze examples/benchmark-suite.json` | Сохраните контрольную сумму отдельно до получения ответов. Команда score описана в руководстве по наборам. |
| Файлы GLB | `python tools/lab.py glb scene.glb` | Подставьте имя своего файла. Для записи новой копии добавьте --output scene-small.glb. |

### Перенос памяти

Используйте доверенную личную папку вне репозитория. База и выгрузка содержат открытый текст. Импорт требует того же идентификатора проекта. Предпросмотр проверяет формат и поля. При конфликте идентификаторов транзакция импорта откатывается. Существующий файл выгрузки не заменяется.

```sh
python tools/lab.py memory --db ../demo.sqlite --project demo add choice "Offline HTML" --source demo
python tools/lab.py memory-transfer export ../demo-notes.json --db ../demo.sqlite --project demo
python tools/lab.py memory-transfer import ../demo-notes.json --db ../copy.sqlite --project demo
python tools/lab.py memory-transfer import ../demo-notes.json --db ../copy.sqlite --project demo --apply
```

### Границы проверки

- Команда team запускает шесть разрешённых типов локальных вычислений. Названия исполнителей обозначают очереди. Внешние ИИ-клиенты не запускаются. --cancel действует до начала работы. При сбое соседние независимые задачи продолжаются.
- В расчёте токенов значения для каждого сообщения должны включать соответствующие расходы на форматирование. Сверяйте итоговый запрос с реальным токенизатором. Экономия и качество реальной модели не измерялись.
- Подбор модели исходит из заявленного наличия и нулевой цены API. Неизвестная или недостаточная память блокирует выбор при замере. Установка, лицензия, затраты на электроэнергию и возможности сервера требуют отдельной проверки.
- Проверка 3D охватывает подмножество формата GLB 2.0. Оптимизатор сохраняет байты каждого диапазона данных, объединяет одинаковые данные встроенных изображений и не перекодирует их. Проверьте изображение и анимацию в целевом просмотрщике. Внешние ссылки, расширения и пересекающиеся диапазоны не поддерживаются при упаковке.
- Для программ с вводом из файлов используйте доверенные локальные файлы. Неполная установка из-за системной ошибки может оставить уже скопированные папки. Перед повтором осмотрите их. Проверка структуры не заменяет аудит безопасности.

## English

Extract the source ZIP, then open `docs/index.html`. Enter a goal, inspect the suggested matches, choose one and edit the resulting prompt before copying or downloading it. The page runs offline. The ≈ symbol marks a possible correction. The ten Academy lessons keep progress in page memory. The calculator expects total input including cached input, output counts, and three user-supplied USD rates per million tokens.

From the extracted root with Python 3.10+, run `python tools/lab.py --help` for the full list of 42 commands. Existing command names and the six-operation MCP interface are retained.

```sh
python tools/lab.py route "Review my repositroy" --json
python tools/lab.py install hyperflow code-review --pack starter --target ./local-skills
python tools/lab.py token-plan examples/token-plan.json
python tools/lab.py measure examples/measurements.json
python tools/lab.py doctor .
python tools/lab.py team examples/team.json --run --approve evaluate
python tools/lab.py hub examples/model-routing.json
python tools/lab.py suite freeze examples/benchmark-suite.json
```

### Input contracts and limits

- **Install** combines individual names and repeated --pack options. Choose --target or a supported --client with --project. All destinations are checked before copying. Use --apply to write. A subsequent I/O failure may leave partial output for manual inspection.
- **Token plan** accepts 1–128 individually counted messages. Values are integers from 1 to 10,000. The sum of response and overhead reservations is deducted first. All required messages remain, even repeated ones. Identical optional text keeps the highest value. A bounded knapsack maximizes total declared value and prefers lower usage for ties. Inputs exceeding four million potential optional states are rejected. Only IDs and counts are returned. Counts must use one tokenizer with framing costs accounted for. Verify the final assembled request separately.
- **Measure** consumes 1–256 paired cases as in [measurements.json](../examples/measurements.json). Rates are decimal strings in input, cached-input and output order. Counts and durations are nonnegative integers. Use JSON null for unknowns. The total is calculated only on jointly known pairs for each metric. Reductions are baseline minus candidate. Negative values mean increases. Timings are supplied milliseconds. Quality compares exact strings. No billing or inference occurs.
- **Doctor** scans up to 2,000 entries, with a 96 MiB overall read budget. Hidden, vendor, build, dependency, cache and symlink entries are skipped. Checks cover UTF-8 Python syntax, strict JSON keys, simple Markdown targets, glTF and GLB subsets. Up to 256 Markdown targets per file are examined. --patches includes up to 16 short diffs that may contain source. No source is run or rewritten.
- **Team** takes a [job graph](../examples/team.json) with an agent label per job. It uses up to four local threads for the six allowlisted operations. It serializes jobs with the same agent, respects explicit approvals, supports pre-run cancellation and blocks dependent jobs after failure. Omit --run to preview. Agent labels are scheduling identities. The scheduler does not invoke remote agents, shell commands or models, and never forwards task results as instructions. A failed, cancelled or pending gated run exits 1.
- **Memory** is a plaintext SQLite store. Use a private path. See the four transfer commands above for export, import preview and explicit --apply. A snapshot holds one project, at most 1,000 records and 2,000,000 bytes. Duplicate IDs roll back inserted rows together. Preview validates the snapshot without checking DB conflicts. No automatic synchronization or secure erasure is provided.
- **Hub** consumes the existing [routing inventory](model-routing.md), requiring declared local availability and both rates equal to zero. --observe checks fresh client RAM and optional --gpu checks single-device NVIDIA memory with 512/256 MiB reserves. Unknowns block admission. This is a shortlist from supplied metadata. Nothing is installed, reserved or licensed by the command.
- **Suite** reuses the [frozen benchmark contract](benchmark-suite.md). Keep a separate trusted pin before evaluating. **Receipt audit** aggregates explicit records under the [receipt contract](receipt-audit.md).
- **GLB** inspects a local file with `python tools/lab.py glb scene.glb`. Add --output with a new filename to compact compatible assets. Maximum size 64 MiB with a 5 MB JSON chunk. Only GLB 2.0 JSON and optional single BIN are supported. Compaction requires self-contained, extension-free, non-overlapping views. It shares identical aligned embedded image bytes, compares every view byte-for-byte, and keeps the original representation if no smaller output is available. It does not decode images, validate the entire glTF specification or measure visual quality. See [Khronos GLB layout](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#glb-file-format-specification).

For any command, code 2 generally indicates invalid input or an unsupported operation. Tool-specific exceptions are documented separately. Review generated content before sharing.

See [resource-aware team scheduling](team-resources.md) for the optional capacity policy and review fingerprint.
