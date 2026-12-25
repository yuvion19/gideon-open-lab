# Smart Prompt Router / Маршрутизатор промптов

Compose a reviewable prompt from the existing public skill catalog and workflow recipes. Seven output profiles select eligible recipes and add original output guidance: general, development, web-design, motion, 3d, mcp and orchestration. They are formatting conventions, not integrations with external AI products.

```sh
python tools/lab.py prompt-route profiles
python tools/lab.py prompt-route suggest "MCP tool contract" --profile mcp
python tools/lab.py prompt-route compose "Review the tool schema" --recipe mcp --profile mcp --lang en
python tools/lab.py prompt-route compose "Проверка интерфейса" --recipe design --profile web-design --lang ru --skill accessibility-audit
```

Suggestions reuse the existing bilingual skill router and sum scores of matching skills within eligible recipes. Scores are heuristic, not confidence probabilities. Weak or absent matches can produce no recipe; ambiguous rankings require review. Suggestions never select, install or execute tools automatically.

Composition always requires an explicit recipe. The default includes every skill in that recipe; repeated `--skill` options select a unique subset. Whole bundled skill instructions are preserved. The output includes the goal, profile guidance, required evidence and separate approval requirements. Tool references are catalog pointers, not executable capabilities.

The JSON result includes exact character count, UTF-8 bytes and SHA-256 of the UTF-8 prompt. The character budget applies to the complete prompt; if exceeded, composition fails without partial output. Select fewer skills explicitly or adjust `--max-chars` (1 to 100000). Token counts remain unknown; no model, tokenizer, paid service or external AI client is called.

Review the complete prompt before sharing. Goals may contain sensitive text; do not put secrets on the command line or commit generated prompts. JSON serialization does not provide prompt-injection isolation or change real tool permissions.

## Русский

Профили задают формат результата и ограничивают список подходящих сценариев. Подбор использует прежний маршрутизатор навыков; сборка требует явного выбора сценария. Полные исходные инструкции сохраняются, размер проверяется, действия не запускаются. Лицензии, разрешения, подключение внешних инструментов и публикация проверяются отдельно. Контрольная сумма подтверждает идентичность текста, но не его качество или безопасность.
