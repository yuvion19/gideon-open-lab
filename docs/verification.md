# Verification history

Current integration candidate: [2.0.0-rc.3 verification scope](verification-v2-rc3.md). Its own exact-commit CI and publication remain separate gates. Earlier [2.0.0-rc.2 verification scope](verification-v2-rc2.md) remains historical evidence.

Hosted stable baseline: [0.8.0 verification report](verification-v0.8.0.md). The [2.0.0-rc.1 candidate](verification-v2.md) has its own local record. Earlier repository preview: [1.7.0-rc.1 local and external MCP client verification](verification-v1.7.0-rc.1.md). Previous resource/receipt baseline: [1.6.0-rc.1](verification-v1.6.0-rc.1.md). Repository integration and hosted deployment are recorded separately. The sections below preserve evidence and limitations as recorded for earlier versions.

## Local verification — 2026-12-17, version 0.6.0

The 0.5.0 archive was verified against its 131-file manifest before extraction; all 86 existing unit tests passed before modifications. The prior ZIP remains unchanged. This is a local release candidate, with no imported private-project files or paid services.

| Check | Result |
| --- | --- |
| Unit tests | 102/102 passed (86 retained, 16 new) |
| Skill library | 34 skills, 68 language variants; unchanged router rules |
| Pack registry | Five packs, 26 skill memberships |
| Pack installation | 20 clean installs across Codex/Claude Code directory profiles and EN/RU; 104 skill copies matched source bytes and license/notice files |
| Conflict checks | Dry run does not write; preflight refuses an existing skill, case-insensitive collision, file ancestor or symlink |
| Catalog | 43 external references, 16 dated source-license records, 27 pending; all 43 runtime tests not run |
| Browser | Chromium, offline set_content, 1440×900 and 390×844; catalog filters, evidence status, RU/EN counters, pack display, prior task-builder and search tests, 168 Python/browser router parity cases |
| Browser fallback | All 34 English skills remain accessible without JavaScript; manual copy selection tested |
| Local links | Six internal HTML anchors checked, zero issues; 62 external links not fetched by local link audit |
| Packaging | Manifest, basic secret screening, deterministic build and portable path checks |

License-source review used upstream repository license files or official project documentation, with URLs, review date and scope stored in `catalog/tools.json`. These are snapshots of unpinned sources, not legal opinions, binary/dependency audits, model licensing reviews or runtime tests. The other 27 license records remain pending. The 0.5 router evaluation remains in [the previous report](verification-v0.5.0.md); ranking was not tuned in this release.

## Limitations

Pack installation was tested against project-local folders, not actual Codex or Claude Code skill discovery. Preflight detects conflicts before writes in normal single-process use; a concurrent filesystem change or I/O error can leave partial output. No automatic rollback or privilege escalation. No physical Windows/iPhone or Safari test. Catalog license scopes are currently written in English. Native clipboard and direct file:// navigation have not been verified. Secret scanning is a basic pattern filter, not an external security audit. Manifest integrity is not authenticity. The public GitHub repository does not yet exist in the connected account; remote CI and deployment are not verified. See [publishing checklist](publish.md).

## 0.6.1 Git distribution checks

The 0.6.0 report above remains historical evidence. The 0.6.1 changes do not alter skill or router content. Git history is reconstructed from all six supplied release ZIPs, not an original repository. Each restored commit tree was compared byte-for-byte with its corresponding archive. Earlier source versions remain unmaintained. Local verification uses the Python standard library and Git; the new GitHub Actions matrix is configured but not executed remotely. A basic scan of the archived snapshots found no matches for the tested credential patterns or internal workspace paths; this is not a comprehensive secret audit. The public website still serves 0.6.0.


## 0.6.2 — first remote CI findings and local fix

The 0.6.1 public `main` commit `fd5d616fc8f26dab04e719356370fb58197983c5` was checked against the local bundle: both trees were `eaf099f254a2d62c528a0d55108b20fd6c64eb3f`. The [first CI run](https://github.com/yuvion19/gideon-open-lab/actions/runs/50160672644) showed four successful Linux/Windows jobs and thirteen installer-related errors on macOS/Python 3.13 when inspected. The macOS/Python 3.10 job was still in progress at that inspection. The log shows a target under `/var/folders/…`; the installer incorrectly rejected the standard macOS system alias.

The patch shares a narrowly scoped path check between both installers and the client-profile resolver. It does not generally dereference links. Local Python tests: 111 passed, including seven new simulated alias cases. Existing skills, router rules and the upstream catalog are unchanged. The new remote CI results must be checked separately. No concurrency safety guarantee or independent security certification is made.


The [first 0.6.2 candidate CI run](https://github.com/yuvion19/gideon-open-lab/actions/runs/50162864614) passed both macOS jobs and both Linux jobs. Its Windows/Python 3.13 job found two test-only assertion failures: a Windows short (8.3) path and the expanded long path identify the same directory but are different strings. The follow-up changes the two profile tests to check the existing project directory identity with `samefile` and the exact expected client suffix. Installer behavior and symlink checks are unchanged. The final candidate requires another remote matrix run.


## 0.6.2 verified remote baseline and chat export

The [final 0.6.2 CI matrix](https://github.com/yuvion19/gideon-open-lab/actions/run/50163272427) completed with six successful Windows/Linux/macOS and Python 3.10/3.13 jobs. The [CLI chat export PR](https://github.com/yuvion19/gideon-open-lab/pull/1) passed its six-job matrix and was merged. The browser exporter is developed in [PR 2](https://github.com/yuvion19/gideon-open-lab/pull/2).

The 0.7.0-rc.1 candidate adds a search-only filter and selection counter to the browser exporter without changing skill content or the Python export algorithm. Local results are recorded below after the checks; the candidate is not a claim of full remote CI or Safari support.

Candidate local checks: 125 unit tests passed (123 retained, 2 new); 78 exact Chromium/Python chat export comparisons, bilingual filtering with retained selections, budget boundaries, copy fallback, TXT download and reset; 168 router parity cases at each of 1440×900 and 390×844; no JavaScript errors or HTTP requests in those offline browser checks; no-JavaScript skill reading; repository validation and 7 local HTML anchors with zero issues. The browser test loaded generated content with Playwright, not Safari or a physical phone. The 62 external links were not fetched by the local link auditor.


## 0.7.0 consolidation

[RC1 branch CI](https://github.com/yuvion19/gideon-open-lab/actions/runs/50172169012) and [release-page PR CI](https://github.com/yuvion19/gideon-open-lab/actions/runs/50175831228) each passed all six configurations. [PR 3](https://github.com/yuvion19/gideon-open-lab/pull/3) and [PR 4](https://github.com/yuvion19/gideon-open-lab/pull/4) were merged through the normal GitHub merge operation. The RC1 duplicate PR run still had one queued job when merged; its branch run had passed all six. This version consolidates the checked implementations, version labels and documentation. See [Actions](https://github.com/yuvion19/gideon-open-lab/actions) for the exact final commit result. Secure-context Chromium navigation was also blocked by the local environment when testing an intercepted HTTPS origin. No physical iPhone or Safari test is claimed.


## 1.0.0-rc.1

The baseline 0.8.0 archive was verified against Git tree `73b0631391ca9435bed1dedf97830e4a657f856a`. The local ecosystem tests exercise deterministic inputs and a real stdio subprocess, not external AI clients or model calls. See the candidate CI and final verification notes for actual results.

Candidate local validation: 160 unit tests passed (including all 100 skills installed in both languages and 14 packs exported within the default budget). The previous 200 routing cases produced identical full recommendations; 120 new exact-title cases are development regressions, not an independent holdout. Chromium/Playwright verified 228 exact export comparisons, offline catalog at 390×844 and 1440×900, literal input in the starter, no JS errors or network requests during those local tests. No physical iPhone/Safari tests or live model inference. Codex was present on a Windows machine, but launching its PowerShell shim was blocked by the local execution policy; no policy was changed. Claude Code was unavailable. The new manually dispatched release workflow has not been run.
