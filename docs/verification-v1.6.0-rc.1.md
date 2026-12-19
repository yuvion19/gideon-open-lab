# 1.6.0-rc.1 verification scope

## Baseline and local evidence — 2026-12-20

This continues the merged [1.5 candidate, PR 12](https://github.com/yuvion19/gideon-open-lab/pull/12), main commit `a7599272dba412ba56519ea4cbd59314f2055add` and tree `09e7e0e9350c108f2cc51a2397e44aa6cd570700`. The previous [six core jobs](https://github.com/yuvion19/gideon-open-lab/actions/runs/50542790392) and [two SDK jobs](https://github.com/yuvion19/gideon-open-lab/actions/runs/50542790348) all passed after merge. Existing skill content and the hosted 0.8.0 baseline are preserved.

The full local suite passed **322 tests**, with no skips, on Linux/Python 3.12.16: 246 retained tests, 33 resource tests, 29 receipt tests and 14 adapter integration tests. The reported suite duration was 18.551 seconds. These are engineering correctness checks, not model quality or throughput measurements.

Two offline wheel builds using the existing setuptools 84.2.1 backend were byte-identical. The wheel was installed without index or dependencies in a clean virtual environment and exercised outside the checkout with isolated Python. Checks covered the public API, installed CLIs, six pure workflow operations, real stdio MCP subprocesses, native resource collection, pure budget evaluation, receipt creation/inspection and the installed inspection CLI against an actual loopback fake provider. Attempting to reuse its receipt path made no second HTTP request sequence.

Exact archive/wheel digests, repository/index/link checks and exact-commit remote outcomes are recorded in the accompanying release evidence and [Actions history](https://github.com/yuvion19/gideon-open-lab/actions). This source report does not predict an unobserved remote result.

## Resource boundaries

Tests cover Linux parent and leaf constraints, `memory.high` pressure boundaries, hidden or incomplete cgroup ancestry, changed membership/limits, strict native values, Windows ABI/job decisions using synthetic native functions, whole-MiB rounding, reserves, freshness boundaries, invalid observation schemas and ambiguous multiple GPUs. Optional GPU probes are bounded by output size and timeout. Real synthetic subprocesses exercise excess output, stderr discard, timeout and inherited-pipe cleanup; they do not query NVIDIA hardware.

The actual collector in the current local container returned `ram.status: unknown` with `reason: linux_cgroup_mount_unknown`, `gpu.status: not_requested`, `network_used: false` and `resources_reserved: false`. This is a valid uncertainty result, not a successful hardware sizing result. Windows APIs and NVIDIA samples in local unit cases are fixtures. macOS RAM observation is deliberately unsupported and returns unknown; the rest of the core remains portable.

Adapter integration uses real loopback HTTP connections to synthetic model responses. It verifies that the fresh resource sample follows metadata preflight, that insufficient/stale/invalid or ambiguous measurements prevent `/api/generate`, and that no prompt is present in those requests. Positive VRAM requests do not sum devices. Private input copies include the selected model's RAM/VRAM requirements, so caller mutation during metadata requests cannot relax admission. Default calls do not invoke the resource collector. A failed gate preserves `network_used: true` because metadata HTTP has already occurred.

The sample describes the client environment, not the separate inference server's process, service, namespace, selected GPU or allocation limits. Requirements remain caller estimates. A sufficient result does not reserve memory or prove fit, and other processes can allocate memory immediately afterward. `memory_verified` and `fit_verified` remain false. See [the resource contract](local-resources.md).

## Receipt boundaries

Tests exercise exclusive creation, no overwrite, POSIX permissions, symlink/FIFO refusal, strict bounded JSON, UTF-8 fingerprints without plaintext, identity/sequence/schema validation, invalid flag combinations, incomplete tails, partial writes and failed syncs. A newline-terminated malformed record is rejected; an unterminated tail remains incomplete even if it is valid JSON.

The adapter is tested for failed prepared/started syncs before all HTTP, a failed terminal sync after exactly one generation attempt, resource-blocked/preflight/postflight summaries, and preservation of known generation uncertainty when writing a failure record also fails. No retry is performed. A terminal record written before fsync fails can later look structurally complete: the verifier does not claim successful synchronization, authenticity or actual model execution. Parent-directory fsync and protection against external edits are not provided. Fingerprints can expose equality or guesses of known inputs. See [the receipt contract](run-receipts.md).

## First candidate CI findings and correction

The [first 1.6 core run](https://github.com/yuvion19/gideon-open-lab/actions/runs/50546645523) passed Linux and macOS but found seven failure/subtest results on each Windows configuration. The synthetic Linux tests had retained the host's Windows `Path` flavor despite patching the platform name; the fixture now uses explicit POSIX paths and a mocked symlink probe, without skipping Linux branches. A separate real Windows test showed that exclusive CRT creation can follow a pre-existing dangling symbolic link. The writer now rejects existing entries with `lstat` before opening, retains exclusive creation and verifies the open descriptor against the final regular/non-reparse path before any bytes are written. Four additional path/race regressions preserve the target and file-descriptor boundaries. The [first installed SDK run](https://github.com/yuvion19/gideon-open-lab/actions/runs/50546645529) passed both configurations.

This correction still requires a trusted output directory. On Windows, concurrent insertion of a dangling link can create an empty redirected target before the post-open check rejects it. The implementation documents that limit, closes the handle on detected replacement, never unlinks another process's path and never starts HTTP after the failure. The corrected candidate must pass the full remote matrix before merge; earlier successful jobs do not substitute for its exact-commit results.

## Browser and remote gates

The existing mandatory real-Chromium gate remains in the Ubuntu/Python 3.13 core job. It checks 24 local-job fixtures and 14 graph fixtures at 390×844 and 1440×900, literal text, form events, language switching, graph compatibility, layout, actual downloaded JSON, page JavaScript errors and page network attempts. The three fixed command examples now include the optional guard and separate new receipt paths; browser code still does not execute them. Node/Python builder checks pass locally; an installed local browser binary is not available, so exact-commit browser evidence comes from CI.

The release requires all six OS/Python core jobs and both installed SDK jobs for the reviewed candidate, followed by the same checks on merged main. A job success on a CI runner does not become evidence of actual model execution, GPU availability, the user's computer, or a physical mobile browser. Exact outcomes belong to the separate evidence record.

## Remaining limits

An actual already-installed Ollama/model trial on an authorized available device remains outstanding. No model performance, hardware fit, quality, cloud-disabled server configuration, independent billing verification, physical iPhone/Safari behavior or real Codex/Claude Code client loading is claimed. The adapter retains its socket inactivity timeout; it does not provide a total inference deadline or cancellation guarantee.

Repository integration is separate from PyPI, a formal GitHub Release and hosted deployment. No paid model API is used by these tests. The 100 bilingual skills, 14 packs, six pure workflow operations and six read-only MCP tools remain unchanged.
