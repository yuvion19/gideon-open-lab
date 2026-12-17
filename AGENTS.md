# GIDEON Open Lab — repository working guide

- Continue the existing version; do not import private project history or data.
- Skills are instructions, not autonomous agents. Keep English and Russian variants synchronized with `catalog/skills.json`.
- Use Python 3.10+ standard-library tooling for the core. Ask before adding external dependencies, paid services or publishing.
- Never claim external tool compatibility, model performance, token savings or deployment without evidence. Keep catalog pointers marked unverified unless reviewed.
- Before changes, inspect `VERSION`, `CHANGELOG.md` and `docs/verification.md`. Run `python tools/check.py`, `python tools/build_site.py --check`, `python tools/link_audit.py docs` and `python -m unittest discover -s tests -v`. Regenerate the offline HTML after source edits.
- Do not tune on the separate evaluation set and then call it unseen. Record exact scope and test results. Preserve original artifacts and use a new versioned output.
- No credentials, real customer fixtures or private files in a public release. Review all candidate content and licenses before publishing. Archive verification does not authenticate the publisher.
