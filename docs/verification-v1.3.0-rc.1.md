# Verification — 1.3.0-rc.1

Recorded on 2026-12-19. This report describes the local candidate and the verified 1.2 baseline. The new candidate's remote outcome must be read from its exact commit in [GitHub Actions](https://github.com/yuvion19/gideon-open-lab/actions); it is not inferred from local results.

## Verified baseline

[PR 9](https://github.com/yuvion19/gideon-open-lab/pull/9) was merged after all six core and both SDK jobs passed. Merge commit `c7c0f031d280ae8a7a1cdeacf16d72996f3cf27e` has tree `3d69b09b76c9650cf9bc0bd4c0bc9d2f4931e13f`, identical to the recovered 1.2 source archive. Its SHA-256 is `6285bb8a734ca0b5494bb560ffda1a326b84d98713b4b7bcbfdb0d3fc19f12fe`; all 328 source files matched the manifest.

The exact merged baseline also passed all six [core jobs](https://github.com/yuvion19/gideon-open-lab/actions/runs/50530945720) and both [SDK jobs](https://github.com/yuvion19/gideon-open-lab/actions/runs/50530945715). These are baseline results, not evidence for later code.

## Local candidate checks

Environment: Linux, Python 3.12.16; wheel backend setuptools 84.2.1. Core runtime remains Python 3.10+ standard library only.

| Check | Observed result |
| --- | --- |
| Full Python unit suite | 211 passed: 182 existing tests plus 20 routing contract and 9 integration tests |
| Repository validation | Passed structure, registries and existing basic secret-pattern checks |
| Generated HTML | Exact match with the deterministic site generator |
| Local HTML link audit | 3 pages, 14 local links, no issues; 62 external links enumerated, not fetched by this audit |
| Wheel | Built offline from the explicit source allowlist and installed into a fresh temporary virtual environment |
| Installed API and CLI | Executed outside the checkout with Python `-I`; valid and blocked `model-route` input returned exit 0 and 1 |
| Installed workflow | All six allowlisted operations exercised; unsuccessful model selection blocked the dependent retrieval step |
| Installed MCP subprocess | Initialization, tool listing, planning, actual retrieval and actual model-selection calls passed |
| Synthetic source examples | Selection and successful workflow exited 0; blocked selection and workflow exited 1; independent diagnostic still passed |

The routing checks cover exact price rounding, budget boundaries, input plus reserved output context, output limits, local RAM/VRAM, independent remote/paid permissions, unknown metadata, deterministic ordering, input immutability, bounded JSON reading and invalid types. The integration tests were authored separately from the module implementation. They are contract checks, not independent evaluations of model quality or latency.

## Scope and limitations

`route_model` uses supplied metadata. Availability, capabilities, resource requirements, token counts and prices are not verified. The selector makes no model calls and does not reserve funds. The API price estimate excludes hardware, energy, taxes, retries and additional tariffs. Remote and paid policy fields are inputs to this plan, not authorization for a separate executor.

The workflow runner performs six bounded pure local operations sequentially. A routing failure blocks descendants. The runner does not substitute earlier outputs into later arguments, discover documents, execute task text, start agents or manage an external spending balance. Studio remains a browser task editor; its JavaScript and UI were unchanged in this increment. The earlier 1.2 browser checks are historical evidence, not a new Safari or physical-device test.

All 100 bilingual skills, 14 packs and the upstream catalog remain unchanged. No external runtime dependency, model weights, provider credential or private project data was added. The built-in secret screening and archive integrity checks are limited consistency checks, not a security certification or publisher authentication. No real AI-client conformance, PyPI publication, official GitHub release or upgraded hosted deployment follows merely from these source changes.

## Reproduce

```sh
python tools/check.py
python tools/build_site.py --check
python tools/link_audit.py docs
python -m unittest discover -s tests -v
python tools/build_sdk.py ../new-wheelhouse
python tests/sdk_wheel_smoke.py ../new-wheelhouse
python tools/lab.py model-route examples/model-routing.json
python tools/lab.py workflow examples/model-routing-workflow-blocked.json
python tools/release.py build ../GIDEON-Open-Lab-v1.3.0-rc.1.zip
python tools/release.py verify ../GIDEON-Open-Lab-v1.3.0-rc.1.zip
```

Choose unused output paths. The blocked workflow intentionally exits 1; this demonstrates failure propagation, not a failed installation.
