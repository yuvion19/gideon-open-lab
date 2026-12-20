# 1.7.0-rc.1 — MCP client interoperability verification

Local verification date: **2026-12-20**. This release candidate continues the verified 1.6 tree `c21ea7d87195f50aab0ca2d83cb48a6c9b7dab7d` from main `36dd442250f8e6b32a3cf165bea46613da17e621`. Its source ZIP was recovered and all 357 manifest entries checked before use. The original source and artifacts were preserved.

## Local checks

The restored baseline passed all 322 existing unit tests. After the changes, **356 tests passed in 9.045 seconds** on Python 3.12.16/Linux, with zero skips. The additional tests comprise 24 MCP boundary regressions and 10 schema/runtime contract tests. One previous assertion intentionally changed: extra arguments to a known tool now produce `isError: true`, rather than a JSON-RPC `-32602` error.

Repository validation, generated-site consistency and local HTML link checks passed. The HTML audit checked 16 local links across three pages with zero issues; it did not fetch 62 external links. The 100 bilingual skills, 14 packs, six pure workflow operations and six MCP tools remain unchanged in number. The new schema module is internal support, not another callable tool.

## Confirmed protocol fixes

The prior server accepted Python's nonstandard JSON number parsing and could echo a malformed request ID such as `NaN`. It also reflected invalid ID types, accepted incomplete client identity and falsy cursors, and executed a final input fragment without its newline. The new raw-stdio regressions cover these cases, duplicate keys, numeric overflow, Unicode failures, oversized frames, initialization recovery and subsequent valid messages.

The server now returns complete nested input schemas and equivalent structured/text success results. Known-tool argument failures remain tool results; unknown tools, malformed envelopes and invalid cursors remain protocol errors. Internal failures use fixed generic messages. Tests verify that initialization state changes only after the bundled version is read successfully and that callers cannot mutate the shared tool definitions through discovery output.

Wire scope remains deliberately small: one serial request at a time; tools-only negotiation for 2025-11-25 and 2025-06-18; a 1,000,000-byte input frame including its newline; at most 128 integer digits excluding minus and decoded nesting depth 128. No preemptive cancellation, task augmentation, resources, sampling or HTTP transport is implemented. See [the MCP contract](mcp.md).

## External schema validation

The already installed `jsonschema` 4.26.0 `Draft202012Validator` accepted all six declared schemas. **227 synthetic cases** were checked against the schemas, the existing pure functions and the MCP call interface. All expected outcomes passed. No tested argument rejected by a schema was accepted by its MCP tool.

The corpus includes 13 deliberately schema-valid integral-float cases rejected by strict Python integer fields, 11 deliberately schema-valid semantic failures, and two Python retrieval default-argument cases rejected by the existing MCP requirement for explicit `limit` and `budget`. These are documented API distinctions, not evidence that JSON Schema alone validates every semantic rule. This is a development corpus, not independently collected user-task or model-quality evidence.

## Actual official Python MCP client exchange

The client used the existing **mcp 1.29.0**, **AnyIO 4.14.2**, **Pydantic 2.13.4** and Python 3.12.16/Linux. No client package was installed or updated. The [standalone harness](mcp-sdk-client.md) imports no GIDEON implementation into the client process: the official SDK launches the child, serializes messages, validates responses and closes the transport.

| Target | Negotiated protocol | Passing assertions |
| --- | --- | ---: |
| Final source script | 2025-11-25 | 83 |
| Final source script, typed explicit initialization | 2025-06-18 | 84 |
| Installed module using isolated Python | 2025-11-25 | 83 |
| Installed module, typed explicit initialization | 2025-06-18 | 84 |
| Installed `gideon-mcp` entry point | 2025-11-25 | 83 |

All five sessions passed, reported server version 1.7.0-rc.1 and produced zero server stderr bytes. The assertions repeat across targets; they are not 417 independent unit tests. They cover all six tools, discovery, nested schemas, Cyrillic and emoji, structured/text parity, invalid/missing/extra arguments, sanitized feedback, unknown-tool/cursor errors and later valid requests.

The server environment was created separately and received the GIDEON wheel with `--no-index --no-deps`. It contained GIDEON and pip only, with no `mcp`, `anyio` or `pydantic`. A probe using `python -I` outside the checkout confirmed the installed package location and that the source `tools` package was not importable. Source and installed server module SHA-256 matched: `a1bbfddd9caf59ddc7dfd3c6dd387433ceff5a8929b7dd6a48c5f03180ffc2d8`.

The typed SDK cannot originate every malformed wire message. Its 1.29.0 error model also requires an ID, whereas the dated MCP schema permits omission for uncorrelated malformed-message errors. Those cases are covered by raw-stdio regressions; the SDK success does not establish universal conformance. The harness does not monitor network traffic or prove a hard wall-clock limit around process creation/cleanup.

An initial source launch with `-I` and an overly specific skill-ranking expectation were corrected in the test harness before the valid baseline trial; neither was a product failure. The original 1.6 server also passed the ordinary six-tool official SDK exchange. The 1.7 changes improve malformed-input behavior, discoverability and result handling rather than repairing an inability to perform basic SDK calls.

## Installed SDK and reproducibility

Two offline wheel builds using the existing setuptools 84.2.1 backend were byte-identical: **244,868 bytes**, SHA-256 `775a0e8762ad7b6e090eeef7f122d0ce9d0763ebf17f853849c0eb85dfed0165`. The normal clean installed-wheel smoke check passed API/CLI, all six pure workflow operations, real stdio MCP subprocesses, native resource observations, receipt lifecycle and loopback metadata inspection against a synthetic provider.

The core distribution still declares no runtime dependencies. The optional official-client harness and external schema validator are separate development tools and are not part of ordinary unittest discovery or mandatory CI dependencies. The source archive has its own manifest and exact-byte verification; archive checksums do not authenticate a publisher.

## Remote and remaining gates

The mandatory CI configuration retains six OS/Python jobs (Ubuntu, Windows and macOS with Python 3.10/3.13) and two installed-SDK jobs. Its Ubuntu/Python 3.13 job also runs the real Chromium Studio test at 1440×900 and 390×844, including actual JSON downloads. Studio behavior is unchanged in this candidate; only its version label changes. Exact candidate/main CI and browser outcomes are recorded separately in [Actions](https://github.com/yuvion19/gideon-open-lab/actions), the pull request and delivered evidence.

Actual Codex/Claude Code skill discovery and application execution remain unverified. Generating a local Codex protocol schema did not launch a client session or change global configuration. Actual Ollama/model execution, independent task-quality evaluation, server/device-specific resource fit, physical iPhone/Safari behavior, package-registry publication, formal GitHub Release and hosted deployment remain separate gates. No paid model API was called.
