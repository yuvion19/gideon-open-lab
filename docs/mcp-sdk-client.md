# External MCP client trial / Проверка внешним MCP-клиентом

`tests/mcp_sdk_client.py` exercises the GIDEON stdio server with the official
Python MCP SDK's `ClientSession` and `stdio_client`. The SDK creates the server
subprocess, serializes requests, validates protocol responses and closes the
transport. This is a separate client implementation, rather than a second copy
of GIDEON's request handler.

The trial is optional. GIDEON's installed package and ordinary unit tests remain
standard-library only. The client environment must already contain the official
`mcp` package and its dependencies; this script never installs or updates them.
It is not named `test_*.py`, so unittest discovery does not import it. `--help`
works without those optional client packages.

## Source checkout

Run the harness with the Python environment that already has the client SDK.
The server interpreter may be different. Use an existing absolute server path
and a new report filename:

```sh
python tests/mcp_sdk_client.py \
  --server /absolute/path/gideon-open-lab/tools/mcp_local.py \
  --expected-version 1.7.0-rc.1 \
  --report /absolute/path/source-client.json
```

`--python /absolute/path/python` selects the server interpreter. The source
script uses its sibling modules, so source mode does not pass Python's `-I`
flag. It nevertheless starts from a fresh temporary working directory rather
than relying on the repository being the current directory.

By default, the harness calls `ClientSession.initialize()`. To check the older
negotiated revision, add `--protocol 2025-06-18` and choose another new report
filename. This path uses the client's public typed initialization request and
notification methods. It does not patch the SDK's version constants or manually
serialize JSON-RPC. An explicit `--protocol 2025-11-25` is also supported.

## Installed wheel

Install the reviewed GIDEON wheel in the chosen server environment separately.
The client SDK need not be installed in that environment:

```sh
python tests/mcp_sdk_client.py \
  --python /absolute/path/server-venv/bin/python \
  --module gideon_open_lab.tools.mcp_local \
  --expected-version 1.7.0-rc.1 \
  --report /absolute/path/installed-client.json
```

Installed module mode uses `python -I -m` from the temporary directory. This
checks the package visible to the selected interpreter, independently of the
source checkout. On Windows, select the environment's `Scripts/python.exe`.
Alternatively, `--entry-point /absolute/path/gideon-mcp` launches the installed
console entry point directly; on Windows use its `.exe` path.

## What is checked

| Area | Assertion |
| --- | --- |
| Session | Initialization, negotiated revision, reported name/version, tools capability and ping |
| Discovery | Exactly six tools, complete nested required fields, read-only annotations and no next cursor |
| Valid calls | Skill recommendation, dependency plan, context deduplication, exact answer comparison, lexical retrieval and metadata-only model selection |
| Text transport | Cyrillic and emoji survive context output and source retrieval |
| Results | Each successful structured result equals the JSON decoded from its text content |
| Invalid arguments | Domain errors and missing/extra arguments return tool errors; added fixture text is not echoed |
| Protocol errors | Unknown tool and unissued cursors return an error through the SDK; subsequent valid calls still work |
| Shutdown | Client session and transport contexts close; server stderr is empty for these fixtures |

The fixtures are synthetic and the expected outcomes are written independently
of the GIDEON implementation. The harness imports no GIDEON Python modules into
the client process. The model-selection fixture contains only invented local
metadata; no inference endpoint, model, sampling callback or remote tool is
configured.

Each request has a five-second client read timeout. The session has a thirty-
second cooperative deadline; process creation and SDK shutdown are not a proven
hard wall-clock bound. This is a test of the reviewed local server, not a sandbox
for untrusted executables.

## Evidence and limits

The JSON report records actual client package and Python versions, platform,
negotiated revision, server identity, passing assertion labels and sanitized
failure metadata. Source mode also records the server script SHA-256. A wheel
trial should be associated with the separately verified wheel hash and source
commit in the release evidence. `--report` creates a new file and refuses to
overwrite an existing path. Exit codes are 0 for a passing trial, 1 for a trial
failure and 2 for command-line/report-writing errors.

A passing run demonstrates the exercised stdio exchanges with that exact client
environment. It is not full MCP conformance, HTTP/SSE support, a Codex or Claude
Code session, skill discovery in those products, model execution or a quality
benchmark. Network traffic is not monitored by this harness. Raw malformed
JSON and invalid request IDs are covered separately by the stdlib protocol
tests: the typed client cannot originate every invalid wire message.

The development environment contained `mcp` 1.29.0, `anyio` 4.14.2 and `pydantic`
2.13.4. This describes the tested installation, not a recommendation to downgrade
another environment or a claim that those are the latest releases. Exact
version-specific outcomes belong in the dated verification report.

## Русский

Проверка запускает настоящий клиент официального Python MCP SDK и отдельный
процесс GIDEON. Она проверяет шесть вычислительных инструментов, схемы аргументов,
русский текст и эмодзи, структурированные ответы и восстановление после ошибок.
Используются только синтетические данные. Модель не вызывается, пакеты не
устанавливаются, настройки Codex и Claude Code не меняются.

Для исходников укажите абсолютный `--server`; для установленного wheel —
интерпретатор через `--python` и модуль через `--module`. Для отдельной проверки
предыдущей версии протокола добавьте `--protocol 2025-06-18`. Каждый запуск
сохраняйте в новый `--report`. Успешный обмен с SDK не подтверждает работу
пользовательского интерфейса стороннего клиента или реальной ИИ-модели.

## Primary references

- [Official Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [Official stdio client example](https://github.com/modelcontextprotocol/python-sdk/blob/main/examples/snippets/clients/stdio_client.py)
- [MCP 2025-11-25 stdio transport](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)
- [MCP 2025-11-25 tools and error handling](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)

The upstream main branch may document a newer SDK API than the recorded trial.
For this check, the installed client source and the versions in the JSON report
identify the implementation actually executed.
