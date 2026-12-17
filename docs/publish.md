# Publishing checklist / Публикация

This package is a local release candidate, not a published GitHub repository. Do not make a private repository public to reuse its history.

1. Review content and licensing; run `python tools/check.py`, `python tools/build_site.py --check` and `python -m unittest discover -s tests -v`. Review the ZIP manifest and inspect the exact files for secrets with a dedicated scanner. The built-in checker is only a basic filter.
2. Create a new, empty repository using your own signed-in GitHub account: https://github.com/new. Choose public visibility only after review. Do not import private histories or real fixtures. Upload the reviewed tree (including dotfiles), or initialize and push it using your normal approved Git workflow. No credentials should be pasted into a chat or committed.
3. Enable GitHub Pages from the `main` branch and `/docs` folder in Settings → Pages if desired. The generated index is self-contained and does not rely on files outside `/docs`. See [GitHub's Pages documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).
4. Check the actual remote commit, CI run, site URL and anonymous accessibility. Record exact evidence. The CI workflow is configured but has not been run on GitHub in this package.
5. Create a version tag/release only after validation. Publish checksum alongside the archive. A checksum is not a signature.

For maintainers: edit `skills/*/SKILL.md`, `skills/*/SKILL.ru.md` and `catalog/skills.json`, regenerate the site (`python tools/build_site.py`) and run the checks again. Never include private data in skill examples.

## Git distribution candidate 0.6.1

The existing public 0.6.0 library is at https://drevniy-rusalka-qy3.pusk.io/ and its 0.6.0 source download at https://drevniy-rusalka-qy3.pusk.io/download.html. These are not a GitHub repository or a 0.6.1 deployment.

The prepared Git bundle contains a `main` branch and annotated version tags. Its older commits reconstruct the previously supplied ZIP snapshots, not original development commits. The commit author is a project-only placeholder; set your own Git identity for future commits.

After reviewing the bundle and creating an empty public GitHub repository with no auto-generated README/license/gitignore, use an authenticated Git client:

```sh
git clone -b main GIDEON-Open-Lab-v0.6.1.bundle gideon-open-lab
cd gideon-open-lab
git remote set-url origin https://github.com/YOUR-ACCOUNT/gideon-open-lab.git
git push -u origin main
git push origin --tags
```

Replace `YOUR-ACCOUNT` with the signed-in account. Use normal browser/credential-manager authorization, never disclose a token in chat. Do not force-push or modify an unrelated repository. Confirm the remote branch and tags, anonymous visibility, and the actual CI results before claiming a successful GitHub release. The GitHub Actions workflow includes a six-job OS/Python matrix and a release-build verification step, but it has not executed remotely yet.
