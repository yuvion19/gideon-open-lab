# MCP tools: launch and contract / Запуск и контракт MCP

GIDEON exposes six local computations through a small stdio MCP server. A client starts a child process, negotiates a supported protocol version, lists tools and sends explicit arguments. The server does not start agents, call models, open arbitrary paths or connect to a network service. It reads its bundled version and skill catalog. The caller's text remains data.

The supported handshake versions are **2025-11-25** and **2025-06-18**. This is a tools-only subset, not a complete MCP implementation or a claim about newer revisions. The [optional SDK trial](mcp-sdk-client.md) records the exact external client and exchange tested.

See also [offline MCP inventory and drift review](mcp-inventory.md).

## Launch

From a reviewed source checkout:

```sh
python tools/mcp_local.py
```

This process waits for newline-delimited protocol messages; it is not an interactive chat. In a client configuration, use the absolute path to the chosen Python executable and the absolute source script path as a separate argument. Do not rely on the client's working directory.

For an installed GIDEON wheel, the equivalent entry point is `gideon-mcp`. A Python module launch also works:

```sh
python -I -m gideon_open_lab.tools.mcp_local
```

Use the Python executable from the environment in which the GIDEON wheel is installed. `-I` is suitable for the installed module. It is not suitable for launching the source script directly, because that script's sibling imports need its directory. No MCP client package is required by the server itself.

Client configuration formats differ. The portable values to configure are the executable, an argument array and stdio transport. The server needs no API key or URL. These launch instructions do not modify any existing client settings. Skill installation is a separate operation described in [clients.md](clients.md).

## Discoverable tools

`tools/list` returns nested JSON Schema descriptions, including the fields inside each object. Successful `tools/call` results carry both a JSON object in `structuredContent` and the same value serialized into `content[0].text`. Existing clients that parse the text can continue to do so. The structured result is ordinary server-produced data, not constrained output from a model.

| Tool | Required top-level arguments | Result and boundary |
| --- | --- | --- |
| `suggest_skills` | `query` | Rank bundled instructions; no skill execution or semantic model |
| `plan_tasks` | `tasks` | Validate dependencies, state, evidence references and approvals; no execution or evidence-content verification |
| `optimize_context` | `blocks`, `budget` | Select whole context blocks, collapse exact duplicates; count characters, not tokens |
| `compare_answers` | `cases` | Compare supplied baseline/candidate strings to exact expected answers; no generated answers |
| `retrieve_context` | `documents`, `query`, `limit`, `budget` | BM25 excerpts and source line ranges from explicit text; no file discovery or fact verification |
| `route_model` | `models`, `request` | Select from declared capabilities, memory and integer prices; no model call, reservation or independent metadata check |

For example, after initialization and its notification, a client can send:

```json
{
  "jsonrpc": "2.0",
  "id": "plan-1",
  "method": "tools/call",
  "params": {
    "name": "plan_tasks",
    "arguments": {
      "tasks": [
        {"id": "review", "title": "Review the synthetic example"},
        {"id": "check", "title": "Check the result", "depends_on": ["review"]}
      ]
    }
  }
}
```

The result reports `review` as ready and `check` as blocked by its dependency. It does not execute either title. In code, read `result.structuredContent` or decode the existing JSON text; they represent the same value.

### Schema and runtime checks

Schemas reveal required keys, nested records, ranges, nullable measurements and enums. Runtime functions additionally reject duplicate record IDs, invalid graphs, blank text where prohibited, invalid Unicode, excessive combined sizes and other semantic violations. A schema-valid task can therefore still produce a tool error. `null` memory or price means unknown; zero is an explicit zero.

Integer fields require actual JSON integer values in the implementation. Send `1`, not `1.0`: JSON Schema treats mathematically integral numbers as integers, while the existing Python APIs deliberately distinguish their representation. The wire message limit also applies to the whole serialized request, including JSON escaping, rather than to an individual field's character limit.

## Errors and recovery

| Situation | Server behavior |
| --- | --- |
| Known tool, missing/extra argument or invalid value | A normal tool result with `isError: true`; no successful computation is claimed |
| Unknown tool, malformed call envelope or unsupported cursor | JSON-RPC `-32602` error |
| Unknown request method | JSON-RPC `-32601` error |
| Tool request before completed initialization | JSON-RPC `-32002` error |
| Malformed complete JSON frame | Parse error; a later valid complete frame can still be handled |
| Invalid request ID | Invalid-request error without echoing the invalid value |
| Missing bundled resource or unexpected internal failure | Sanitized internal error; no traceback or private argument data in the protocol result |
| More than 1,000,000 input bytes in one frame, or EOF before its newline | Exit status 2; incomplete input is not executed |

Duplicate object keys, nonfinite JSON values and invalid Unicode are rejected. Both LF and CRLF line endings are supported. Standard output contains protocol messages only. The caller must use unique request IDs within the session; the server does not maintain an ever-growing replay registry. An uncorrelated malformed-message error omits its ID, as permitted by the dated MCP error schema; it is distinct from a reply to a valid typed request.

This bounded parser permits at most 128 digits in an integer literal, excluding its minus sign, and at most 128 levels in the decoded JSON walk, counting object keys as children. These are implementation limits, not claims about the full protocol's value space. The regular regression suite checks rejected frames and subsequent recovery independently of the typed external client.

The server handles one request at a time. It does not implement task-augmented execution, subscriptions, sampling, resource access, progress streaming or preemptive cancellation. A cancellation notification cannot interrupt a computation already running in this synchronous process. A host should enforce its own process lifetime and call timeouts. This transport is not an HTTP service or an operating-system sandbox.

## Русский

Для подключения нужен путь к Python и путь к `tools/mcp_local.py`; после установки GIDEON SDK можно запускать `gideon-mcp` либо модуль с `python -I -m gideon_open_lab.tools.mcp_local`. Сервер ждёт сообщения MCP, а не обычные реплики чата. Формат настроек зависит от клиента.

Клиент видит шесть инструментов с описанием всех вложенных полей. Успешный ответ можно читать как объект `structuredContent`; прежний JSON-текст сохранён. Некорректные аргументы известного инструмента возвращаются как ошибка инструмента, после которой можно отправить исправленный запрос. Сервер не раскрывает детали внутренних исключений и не исполняет оборванное сообщение.

Числа памяти, цены и характеристики моделей остаются сведениями вызывающей стороны. Поиск работает только по явно переданным документам. Проверка официальным MCP SDK подтверждает обмен с этой версией клиента; она не подтверждает загрузку навыков в Codex/Claude Code и не запускает ИИ-модель. Результаты отдельных испытаний доступны в [журнале проверок](verification.md).

## Primary references

The implementation was reviewed against these dated protocol documents on 2026-12-20:

- [MCP 2025-11-25 stdio transport](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)
- [MCP 2025-11-25 lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)
- [MCP 2025-11-25 tools, structured content and error handling](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)
- [MCP 2025-11-25 protocol schema](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2025-11-25/schema.json)
- [Official Python SDK](https://github.com/modelcontextprotocol/python-sdk)
