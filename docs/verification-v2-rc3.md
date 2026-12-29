# GIDEON Open Lab 2.0.0-rc.3 — candidate verification scope

Prepared 29 December 2026 as a versioned candidate after R8. This is not a published release or a stable-support claim. The earlier [rc.2 report](verification-v2-rc2.md) and its release assets remain unchanged.

## Reviewed R8 baseline

[PR #19](https://github.com/yuvion19/gideon-open-lab/pull/19) merged as [main 958057f4](https://github.com/yuvion19/gideon-open-lab/commit/958057f4e2bd4697212792a479e2315e5894eef8), exact tree `c3c15400a3c676caee6d74a2c45c2f138ba62b74`.

- [Core push CI](https://github.com/yuvion19/gideon-open-lab/actions/runs/52606587212): four required Windows/Ubuntu Python 3.10/3.13 jobs succeeded. The Ubuntu 3.13 log reports 472 tests, OK. Generated-page checks, local link checks, Chromium Studio/catalog smoke and 426-file archive verification passed.
- [SDK push CI](https://github.com/yuvion19/gideon-open-lab/actions/runs/52606587222): both Windows/Ubuntu wheel builds and installed SDK smoke tests passed.
- Independent Gitleaks 8.30.1 audit of this exact R8 baseline: 426 files, 55 reachable commits, 43 mirrored refs; both source and merge-inclusive history scans exited zero with no findings. The evidence and limitations are recorded in [issue #7](https://github.com/yuvion19/gideon-open-lab/issues/7#issuecomment-8198990234).
- macOS is optional and not verified for this candidate. All 55 external reference runtime statuses remain not-run. Existing source-license review records do not certify legal compatibility.

## RC3 scope and remaining gates

RC3 changes only the release version, current documentation and generated page version labels. Functional modules, SDK API, existing skills, source evidence and CI policy are unchanged from the reviewed R8 tree. The candidate must pass fresh generated-page parity, source checks, unit tests, Chromium, SDK and archive validation. Baseline evidence is not proof of the new commit's results.

Before publishing, review the exact candidate and its source, refresh secret screening for the changed snapshot, require the successful exact-main push CI and use the existing explicitly authorized manual release workflow. Do not reuse the rc.2 or R8 archive hashes as RC3 archive hashes.

Independent model/task evaluations, real external-client execution, device/Safari trials, untested upstream tools and hosted-site deployment remain separately scoped and unverified. The release candidate does not establish general stable support. No paid API, remote model invocation, registry upload or automatic release is introduced.

## Reproduce

Follow [publishing checklist](publish.md), [core CI](../.github/workflows/check.yml) and [SDK CI](../.github/workflows/sdk.yml). Use fresh archive destinations and record exact commit and attempt for every gate.
