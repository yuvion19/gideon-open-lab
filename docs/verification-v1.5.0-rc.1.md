# 1.5.0-rc.1 verification scope

## Baseline and local evidence — 2026-12-20

The saved 1.4 archive was restored with SHA-256 `d4a160ea1b20b230874967055085f628bd1c358ceae9cf62a3996a216d2f6a0f`. Its 342 source files matched Git tree `c282947c8ccb96d7142cdb70ee9d35c191189700`, the merged main commit `e96e8406eed9882d374d8529166a2e65635755a0`. The baseline's [six core jobs](https://github.com/yuvion19/gideon-open-lab/actions/runs/50534453435) and [two installed SDK jobs](https://github.com/yuvion19/gideon-open-lab/actions/runs/50534453434) were all successful after merge.

Local candidate checks use Linux, Python 3.12.16, Node 24.24.0 and setuptools 84.2.1. The full suite passed **246 tests** with no skips: 223 prior tests retained, four mutable-input/error regressions, twelve server-inspection tests and seven optional Node/Python builder tests. Repository structure/catalog checks, generated index consistency and the HTML link audit passed. The audit checks local links only; it does not fetch the 62 external references.

## Execution and inspection boundaries

Real loopback HTTP connections to deterministic synthetic providers exercise the selected-model metadata protocol, strict bounds, redirects, authorization, error stages and generation requests. They do not execute neural models. The new inspection tests independently verify exactly three metadata requests, absence of the prompt and generation, unloaded state, omitted measurements versus zero, malformed measurements, mismatched digest, duplicate entries and cloud markers. All six existing pure workflow operations and six read-only MCP tools remain unchanged.

The mutation regressions change the caller's prompt and nested limits during the first provider request. Execution must send the original validated snapshot, preserve its fingerprint and reject token counts above the original input limit. Provider errors now distinguish a failed preflight from possible generation. No retry or hard total deadline is claimed.

Two independent offline wheel builds were byte-identical. The wheel was installed with no index or dependencies in a clean virtual environment and exercised outside the checkout: public API, CLI, pure workflows, real stdio MCP subprocesses and the installed inspection CLI against an actual loopback fake provider. The fake server saw only `/api/tags`, `/api/show` and `/api/ps`, without a prompt or `/api/generate` request.

## Browser verification gate

The seven local builder tests execute the actual inline JavaScript in Node and compare generated jobs with Python preflight. This is not a DOM or browser test. The local browser launcher was present but its Chromium binary was unavailable; local browser launch did not reach the page.

The core CI now requires a real Chromium check in its Ubuntu/Python 3.13 job, using the existing runner browser and Node without npm dependencies. `tests/studio_local_fixtures.py` supplies 24 Python-derived local-job cases and 14 graph cases. `tests/browser_studio_local_cdp.mjs` runs them at widths 390 and 1440, checks input events, invalidation, language changes, literal text, graph compatibility, layout and actual JSON downloads, and records the browser version and HTML hash. It rejects page network attempts and script errors. The test owns a new browser process and temporary profile. A missing runtime is a failed gate, not a skipped browser success.

Exact-commit remote outcomes, browser output and final archive/wheel digests belong to the separate release evidence record and [Actions history](https://github.com/yuvion19/gideon-open-lab/actions). This source report records local evidence and the gate's scope; it does not predict a remote run's outcome. An optional Playwright script provides equivalent UI coverage when Playwright and its browser are already installed.

## Limits

No actual Ollama model generation, independently measured hardware fit, model quality, server cloud configuration, billing, Safari/physical iPhone behavior or live Codex/Claude Code loading is verified. Server-reported loaded size and VRAM are observations, not free memory or resource reservations. A loopback server and matching digest remain trust assumptions. Inspection observations are not atomic and can become stale. SDK `timeout` remains a socket inactivity limit, not a computation deadline or cancellation guarantee.

The source preview is separate from PyPI, a formal GitHub Release and hosted deployment. The previously published site remains independently versioned. No paid AI request is part of these tests.
