# Local verification — 2026-12-17, version 0.6.0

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
