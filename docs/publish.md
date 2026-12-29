# Publishing checklist / Публикация

The public repository is [yuvion19/gideon-open-lab](https://github.com/yuvion19/gideon-open-lab). See [actual CI runs](https://github.com/yuvion19/gideon-open-lab/actions) for the current commit. The website and its verified source archive are separate releases at [the public library](https://drevniy-rusalka-qy3.pusk.io/) and [download page](https://drevniy-rusalka-qy3.pusk.io/download.html), Check the version and checksum shown on the download page; it can intentionally lag a development branch. The 0.6.2 archive was verified against its exact source snapshot.

1. Review content and licensing; run `python tools/check.py`, `python tools/build_site.py --check`, `python tools/link_audit.py docs` and `python -m unittest discover -s tests -v`. Review the ZIP manifest and use a dedicated secret scanner. The built-in checker is only a basic filter.
2. Submit focused changes through an authorized Git workflow. Do not import private histories or real fixtures. Never paste credentials into chat or commit them. Do not force-push to the public branch.
3. Verify the actual remote commit and all required CI matrix jobs. Fix failures before tagging or claiming a stable release. Publish the exact archive SHA-256 alongside any release; it verifies integrity, not the identity of the author.
4. If updating the website, keep the index, archive version and checksum in sync; test the public URL anonymously. Do not label an older download as the current repository version.
5. GitHub Pages from `main` and `/docs` is an optional additional deployment; do not claim it is enabled until verified. See [GitHub's Pages documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).

Generate a standalone integrity-checking download page with [release_page.py](release-page.md) from the reviewed archive.

For maintainers: edit `skills/*/SKILL.md`, `skills/*/SKILL.ru.md` and `catalog/skills.json`, regenerate the site (`python tools/build_site.py`) and run the checks again. Never include private data in skill examples.

## Source history

The local 0.6.1 Git bundle reconstructs six older ZIP snapshots and contains seven local version tags. It is not the original development history, and those historical tags have not been verified on GitHub. Preserve the bundle separately; do not overwrite the existing public history to import it.

## Для участников

Скачайте текущий снимок через Code → Download ZIP, а результаты проверок смотрите в разделе Actions. Для предложения исправления используйте [Issues](https://github.com/yuvion19/gideon-open-lab/issues/new/choose). Архив GitHub не равнозначен сборке с проверяемым манифестом, а успешная проверка не заменяет независимый аудит безопасности.

## Candidate release workflow

The new manually dispatched `Publish reviewed release` workflow requires an explicit confirmation, a successful push CI run for the exact `main` commit with all four required core jobs and the two SDK jobs, and a previously unused tag. It rebuilds and verifies the ZIP, attaches SHA-256 sums, and marks release candidates as prereleases. It does not publish on push or on PR. The workflow itself has not yet been executed; review it before dispatch. Reference: https://cli.github.com/manual/gh_release_create. GitHub Releases and tags are not created merely by adding this file. The maintainer must dispatch the workflow using the exact reviewed run ID; if unavailable, keep the prior stable release.

## 2.0 manual release review

Supply both ci_run_id and sdk_run_id for completed push runs on the same reviewed main commit. The workflow requires four core checks (Windows and Ubuntu with Python 3.10 and 3.13) plus Windows and Ubuntu wheel checks. Job identifiers, attempts, conclusions, branch and SHA must match. A partially retried matrix can require a clean rerun of all jobs. The workflow retains explicit confirmation and never automatically publishes on push.

## Required platform policy (R8)

The automatic [core workflow](../.github/workflows/check.yml) requires Windows and Ubuntu on Python 3.10 and 3.13, including the Ubuntu Chromium smoke test. The [SDK workflow](../.github/workflows/sdk.yml) remains mandatory on both platforms. The [optional macOS workflow](../.github/workflows/macos-optional.yml) is manual-only and does not replace any required job or gate publication. Report macOS as unverified for the exact candidate unless a separate successful run is recorded. Earlier verification reports preserve their original matrix and evidence. Explicit release authorization, exact-commit/attempt checks and unused-tag protection remain unchanged.
