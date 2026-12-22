# GIDEON Open Lab 2.0.0-rc.1 verification scope

Prepared on 22 December 2026. The candidate builds on [main f6ec3ef](https://github.com/yuvion19/gideon-open-lab/commit/f6ec3efbae5b636949e573e6aee3b47e39f4d209) and incorporates the changes from [15](https://github.com/yuvion19/gideon-open-lab/pull/15) at 4f2073d8 and [16](https://github.com/yuvion19/gideon-open-lab/pull/16) at bdfb501d. No public release or hosted deployment is implied.

## Local observations

- Linux with Python 3.12.16. The merged baseline and R1 fixes passed 382 tests. The 42 new unit tests passed separately. They cover paired usage, token packing, blocked jobs, actual worker overlap, scoped SQLite copy and rollback, release gates, project scans, GLB handling and routing.
- Chromium 141.0.7390.0 and Node 24.24.0 verified both 390 and 1440 widths with the generated catalog. The CDP test compared 352 Python/browser recommendations, 200 skill texts and 228 exported prompts per width. The optional Playwright tests also covered Starter, Studio, local job forms, manual copy fallback and TXT downloads. Additional checks at widths 320, 390 and 1440 exercised all ten Academy questions and the calculator.
- Codex CLI 0.172.0-alpha.2 reported 100/100 English and 100/100 Russian skills through skills/list in separate disposable test folders. No model turn ran. A temporary-home PATH helper warning did not prevent discovery. No Claude Code execution or physical phone test is claimed.
- The Python MCP SDK 1.29.0 passed 83 source-server checks. The wheel was installed and exercised outside the source directory. No real model, price, latency or savings claim follows from the synthetic examples.
- The GLB CLI compacted a 508-byte synthetic container to 436 bytes with a repeated embedded PNG. All view payloads were compared. No statement about other assets, rendering fidelity or frame rate is made.
- The review of release checks used actual historical main job metadata for both workflows and synthetic negative cases. Candidate CI is separate. A real release requires a manual confirmation after review.
- The extra 16 synthetic routing examples from the earlier audit are development data. Six misses were used to refine the rules. The result on these phrases cannot estimate independent accuracy.
- The local resource observer returned an unknown RAM budget inside a container with an unconfirmed cgroup layout. Hub selection correctly declined that sample. No client device was measured.

## Reproduce from a fresh extracted copy

```sh
python tools/check.py
python tools/build_site.py --check
python tools/link_audit.py docs
python -m unittest discover -s tests -v
python tools/lab.py doctor .
python tools/release.py build ../open-lab-source.zip
python tools/release.py verify ../open-lab-source.zip
python tools/build_portable.py ../open-lab.html --lang ru
```

With a preinstalled build backend, browser and Node 22 or later, use the commands in [SDK CI](../.github/workflows/sdk.yml) and [catalog CI](../.github/workflows/check.yml). The optional [MCP verification procedure](mcp-sdk-client.md) requires its own client. Use new destinations for each write.

## Проверки и ограничения

Проверки проведены в Linux и Chromium. Codex обнаружил все 100 навыков отдельно на русском и английском. Применение навыков моделью, работа Claude Code, физический iPhone, Safari, реальная экономия и состояние опубликованного сайта не проверялись. Тестовые примеры предназначены для разработки. Публикация требует отдельного подтверждения.
