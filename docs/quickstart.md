# Quick start

1. Read the English or Russian README and identify one task, such as a bug fix or an audit.
2. Open the matching SKILL.md and give the agent your goal, allowed paths, constraints and acceptance checks. In a text-only chat, paste only the needed snippets. Do not assume it can read files, execute commands or publish.
3. If using a local agent, copy one skill with `tools/install_skill.py` into a directory your client recognizes. Check the client's documentation before enabling any tool permissions.
4. Before work, capture a baseline and agree on a rollback boundary. Prefer small changes. Run real verification when tools exist; otherwise produce reproducible commands and label execution unverified.
5. Review the result with a different method or independent reviewer for consequential changes. Store only non-sensitive evidence in a public contribution.

For context sizing, use `python tools/context_budget.py README.md docs/quickstart.md --max-chars 12000`. The tool reports characters and bytes, not a model's actual token count. Avoid feeding an entire repository into a model if targeted files suffice.
