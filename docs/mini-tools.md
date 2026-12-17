# Mini tools / Мини-инструменты

All core tools require Python 3.10+ and use the standard library only. Run locally, without uploading data.

## CSV structure / Структура CSV

```sh
python tools/csv_audit.py path/to/local.csv --delimiter ';'
```

The first record is the header. Reports column positions, record counts, wrong-width rows, duplicate or blank headers and missing cells in valid-width data rows. The report never includes cell values or header names. Formula-like counts are a conservative warning, including negative numbers; they do not prove malicious content. Exit 0: structurally valid with at least one data record; 1: structural issue; 2: unsupported input or parse error. UTF-8/BOM only, up to 16 MB, 100,000 records, 512 header columns; Python CSV field size limit also applies. No schema inference, type checking or modifications.

Первая запись — заголовок. Выводятся только позиции и агрегаты, без значений и названий столбцов. Отрицательные числа могут попасть в счётчик признаков формул. Утилита не проверяет бизнес-схему и не меняет данные. Код 0 — структура корректна и есть данные; 1 — проблемы; 2 — ошибка формата или лимита.

## Static HTML links / Локальные HTML-ссылки

```sh
python tools/link_audit.py docs
```

Checks static local HTML targets and anchors within the given deployment root. Root-relative paths assume the supplied directory is the site root; subpath deployment must be checked separately. Recognizes common href/src attributes, not CSS URLs, JS routes, srcset, text fragments or runtime-loaded content. External URLs are counted, not fetched. Base href is reported as unsupported. UTF-8, max 1,000 HTML pages, max 1 MB per page. Reports file names and issue kinds, not URL contents. No writes. Exit 0: checked a nonempty site without detected issues; 1: issues or no pages; 2: input error.

Проверяет локальные адреса и якоря в пределах указанного корня. Внешние ссылки не открывает. Динамические переходы, CSS, srcset и размещение в подпапке проверяйте отдельно. Отчёт содержит имена файлов и типы проблем. Исходники не меняются.

## Task brief builder / Конструктор задания

Open [the offline library](index.html), select EN or RU, enter a goal, context, constraints and acceptance criteria, optionally select one skill, and generate the brief. Copy it to your assistant only after review. The page code does not transmit or persist the fields; a browser or its extensions may independently retain data. No model calls, no account, no clipboard requirement (manual selection fallback). Empty optional fields are explicitly marked as unknown. JavaScript is required for the builder; skill reading still works without it.

Откройте библиотеку, выберите язык, укажите задачу, контекст, ограничения и критерии приёмки. При необходимости добавьте навык. Проверьте текст перед отправкой в чат. Код страницы не отправляет и не сохраняет введённые данные; браузер или его расширения могут иметь собственное поведение. Конструктор требует JavaScript. Не вводите секреты.
