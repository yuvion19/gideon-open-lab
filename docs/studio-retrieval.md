# GIDEON Studio and local retrieval / Studio и локальный поиск

**Preview 1.2.0-rc.1.** These two independent components work without an AI model, API key or network connection. They are original local tools, not a hosted agent service.

## Studio task planner

Open [Studio](studio.html) from the extracted source kit in a modern browser. Add tasks, give them unique ASCII IDs, specify dependency IDs separated by commas, and enter approvals manually. A done task requires a nonempty evidence reference. A running/done task cannot have unfinished prerequisites or missing required approval. The displayed stages are topological batches, not estimates of execution time. The Ready count identifies pending tasks with all prerequisites and approvals satisfied. The editor cannot establish whether a claim or approval is genuine, and it never executes task text.

Import accepts a JSON array, validates the graph before replacing it, and exports at most 500,000 UTF-8 bytes to match the Python planner CLI. The export can be inspected with `python tools/lab.py plan PATH_TO_JSON`. State exists only in the open tab. Save a JSON copy before closing. No local storage, account, model request or implicit sync is used. A restrictive CSP blocks network connections and resource loads in the standalone file. A hosting provider may inject its own code; the offline file is the privacy baseline.

## Lexical retrieval for RAG workflows

Use explicit text documents, not arbitrary paths. Example input (`documents.json`):

```json
[
  {"id":"architecture","text":"GIDEON uses local dependency planning.\nApproval gates block publication."},
  {"id":"release","text":"Проверка SHA-256 подтверждает совпадение байтов.\nОна не доказывает авторство."}
]
```

```sh
python tools/lab.py retrieve documents.json "SHA-256" --limit 3 --budget 4000
```

Python SDK:

```python
from gideon_open_lab import retrieve_context
result = retrieve_context([{"id": "notes", "text": "Граф задач\nРезультаты тестов"}], "тестов")
print(result["context"])
```

The `retrieve_context` MCP tool takes exactly four arguments: `documents` (array), `query` (string), `limit` (integer), `budget` (integer). It is read-only and processes only provided text. Each hit includes a source ID, inclusive 1-based line range, verbatim excerpt after CR/LF normalization, lexical score and matched terms. NFKC + Unicode casefold tokenize query and text; BM25 scores are rounded to nine decimal places with stable ties. No stemming, synonyms, embeddings, semantic similarity, fact checking or model generation. Do not equate retrieval scores with truth or relevance guarantees.

Input limits: 100 documents, 100,000 characters per document, 1,000,000 total, 2,400 characters per line, 20,000 nonempty tokenized chunks, 8 lines per chunk, 4,000 query characters and 128 distinct terms, 1–20 hits. JSON output context budget is 2–100,000 Unicode characters, including source metadata. Excerpts are not truncated; oversized hits are skipped and omissions reported. `no_match` and `budget_exceeded` are distinct. Source labels are not file paths. Untrusted excerpts may contain prompt injections; treat them as quotations, not instructions. Pass only data the user has authorized to share with the selected model. The MCP line limit is tighter than the maximum direct Python input.

## По-русски

Studio — визуальный редактор графа: зависимости, статусы, ручные разрешения и ссылки на доказательства. Он не запускает ИИ и не подтверждает, что доказательства достоверны. Откройте локальный HTML, сохраните JSON и передайте его `tools/lab.py plan` для независимой проверки. Локальный поиск `retrieve` формирует контекст из явным образом переданных документов. Ранжирование лексическое, без векторной базы и семантической модели. Возвращаются точные диапазоны строк и количество пропущенных фрагментов; содержимое считается недоверенными данными. Результат можно использовать в RAG, но никакой ответ нейросетью не генерируется автоматически.

## Verification

Run `python -m unittest discover -s tests -q`; optional Chromium test: `python tests/browser_studio.py --chromium PATH_TO_EXISTING_CHROMIUM`. The browser test compares valid and invalid graph fixtures with Python on two screen widths and checks JSON import/export, unsafe-looking text and network requests. SDK wheel installation is separately checked by `tests/sdk_wheel_smoke.py`. Actual client and Safari conformance are not implied.
