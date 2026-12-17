# Publishing checklist / Публикация

This package is a local release candidate, not a published GitHub repository. Do not make a private repository public to reuse its history.

1. Review content and licensing; run `python tools/check.py`, `python tools/build_site.py --check` and `python -m unittest discover -s tests -v`. Review the ZIP manifest and inspect the exact files for secrets with a dedicated scanner. The built-in checker is only a basic filter.
2. Create a new, empty repository using your own signed-in GitHub account: https://github.com/new. Choose public visibility only after review. Do not import private histories or real fixtures. Upload the reviewed tree (including dotfiles), or initialize and push it using your normal approved Git workflow. No credentials should be pasted into a chat or committed.
3. Enable GitHub Pages from the `main` branch and `/docs` folder in Settings → Pages if desired. The generated index is self-contained and does not rely on files outside `/docs`. See [GitHub's Pages documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).
4. Check the actual remote commit, CI run, site URL and anonymous accessibility. Record exact evidence. The CI workflow is configured but has not been run on GitHub in this package.
5. Create a version tag/release only after validation. Publish checksum alongside the archive. A checksum is not a signature.

For maintainers: edit `skills/*/SKILL.md`, `skills/*/SKILL.ru.md` and `catalog/skills.json`, regenerate the site (`python tools/build_site.py`) and run the checks again. Never include private data in skill examples.
