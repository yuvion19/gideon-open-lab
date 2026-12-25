# GIDEON Open Lab 2.0.0-rc.2 verification scope

Prepared on 25 December 2026. This candidate packages the R1-R7 ecosystem integration already merged in [main 734c8a2](https://github.com/yuvion19/gideon-open-lab/commit/734c8a2bf9b8bf93af77daf99ec4bc745cc0e98b). The earlier [2.0.0-rc.1 release](https://github.com/yuvion19/gideon-open-lab/releases/tag/v2.0.0-rc.1) belongs to commit ddcadc5113fc7bf26f2551b1907060add4a74764 and remains unchanged. This record distinguishes local candidate checks from the subsequent exact-commit CI and release workflow.

## Candidate boundary

- Retain all 100 original skills in English and Russian, 14 packs and the existing 42 source launcher commands.
- Include 55 catalog-only upstream references, 12 workflow recipes, seven prompt output profiles and three original Creative Studio presets.
- Preserve the six-tool MCP boundary. The Control Center is an offline preview; it does not connect to a remote computer, execute shell commands or invoke a model.
- Keep catalog source reviews separate from runtime tests. The 12 pinned root-license observations include 10 source-reviewed entries and two pending entries. Neither the pending Semgrep/Natron entries nor any runtime-test status is promoted by this release.
- The rc.2 preparation changes version labels, current documentation and generated pages. It does not import the separately prepared R8 source-evidence panel.

## Baseline provenance and earlier R7 observations

The R7 source ZIP had SHA-256 b08ac2c60309c59418bed4bf1820424115a602b1501d39d369a5b745f806db96. All 423 source entries were verified before extraction; only the generated archive manifest is omitted from the editable source tree. The R7 archive was previously compared byte-for-byte with the reviewed GitHub source.

Earlier R7 checks on Windows with Python 3.12.16 discovered 466 tests: 448 passed and 18 were skipped for unavailable environment-specific facilities. The standalone Control Center browser test passed six viewport/color-scheme scenarios. An additional acceptance run checked 108 interaction cases in Chrome 159.0.8154.113, with zero JavaScript errors and no HTTP requests. These are development and regression checks, not independent product-accuracy or physical-device measurements.

The repaired R7 SDK wheel was installed and exercised outside its source directory. Its prior SHA-256 was 3ce2bb3786591d11e9d22016f3eeccb2e62a37639f84e18599e444eaedc980c5. The rc.2 wheel is rebuilt from the new VERSION rather than relabeling that artifact.

The reviewed R7 pull-request core run [51672570311](https://github.com/yuvion19/gideon-open-lab/actions/runs/51672570311) and SDK run [51672570296](https://github.com/yuvion19/gideon-open-lab/actions/runs/51672570296) completed successfully. Those runs do not establish CI for the new version commit.

## Current rc.2 local verification

<!-- RC2_LOCAL_RESULTS -->
- Native Windows with Python 3.12.16 and PYTHONUTF8=0: source validation, deterministic generated-page checks and local documentation link audit passed.
- Unit discovery ran 466 tests: 448 passed and 18 environment-specific cases were skipped; no failures or errors.
- Chrome 159.0.8154.113: the existing offline catalog CDP checks passed; the Control Center passed all six viewport/color-scheme scenarios (320, 390 and 1440 widths; light and dark), with no JavaScript errors or HTTP requests in those scenarios.
- An additional native Windows Studio CDP diagnostic stopped with Browser canceled download at the actual-download stage. Its failure log is retained; no successful Windows Studio download test is claimed. The unchanged repository workflow runs that harness on Ubuntu, whose fresh exact-commit CI is required separately.
- The SDK wheel was rebuilt offline with the previously installed build backend and passed the existing isolated installation/CLI smoke test. Wheel: gideon_open_lab_sdk-2.0.0rc2-py3-none-any.whl; SHA-256 8b86b29ce6bffd5d796b5ddbdc5b28b4ee35a0ff4f574d0f998fa25da5ed2bf6.
- Both generated HTML pages were checked again after recording these results. The source archive is built from this candidate with its own manifest and verified separately. Local checks do not substitute for the new exact-commit CI or release workflow.
<!-- END_RC2_LOCAL_RESULTS -->

## CI, audit and publication boundary

The new version commit requires fresh successful push runs covering six core combinations (Windows, Ubuntu and macOS with Python 3.10/3.13) and both SDK jobs. Each release-gate job must match its run's exact commit and attempt. Follow [GitHub Actions](https://github.com/yuvion19/gideon-open-lab/actions) for the actual state.

The dedicated R7 source-only Gitleaks 8.30.1 scan reported zero source findings. Two initial generated-manifest matches were independently verified as file hashes. A separate Gitleaks 8.30.1 scan of all cloned public refs at baseline main 734c8a2 used --all --full-history -m, examined 48 commits (32 ordinary and 16 merge commits), and returned zero findings in approximately 5.87 MB of Git diffs. The merge-inclusive redacted report was an empty JSON array. This baseline audit does not cover future commits or establish that all possible secrets are absent. Final exact-candidate review remains a release prerequisite.

A new Git tag and uploaded release assets are not implied by this document. The existing manual release workflow rebuilds and verifies the source archive, confirms the exact main commit, rejects an existing tag and publishes ZIP plus SHA256SUMS.txt only after its gates succeed. Hosted-site deployment is independently versioned and must be verified separately.

## Reproduce

~~~sh
python tools/check.py
python tools/build_site.py --check
python tools/link_audit.py docs
python -m unittest discover -s tests -v
python tools/release.py build ../GIDEON-Open-Lab-v2.0.0-rc.2.zip
python tools/release.py verify ../GIDEON-Open-Lab-v2.0.0-rc.2.zip
~~~

With the previously installed build backend, browser and Node runtime, follow the [SDK workflow](../.github/workflows/sdk.yml) and [core workflow](../.github/workflows/check.yml), plus the standalone [Control Center browser test](../tests/browser_control_center.mjs). Use fresh output destinations. No package-registry upload, paid model call, real model-performance claim, Safari check or physical iPhone test follows from this evidence.
