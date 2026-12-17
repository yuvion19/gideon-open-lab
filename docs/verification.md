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
