# Installation and client compatibility / Установка навыков

The installer has no runtime dependencies outside Python 3.10+ and never starts the agent, connects an API, modifies a project policy file or changes permissions. It copies one reviewed language variant as `SKILL.md`, plus license and notice. Use a disposable project first; a dry run does not write anything.

## Codex

From the Open Lab source directory, with an existing test project at `../demo-project`:

```sh
python tools/install_skill.py hyperflow --client codex --project ../demo-project --lang en
python tools/install_skill.py hyperflow --client codex --project ../demo-project --lang en --apply
```

This targets `.agents/skills/hyperflow/SKILL.md` under the selected project. Start a new agent session there and request the HyperFlow workflow. Inspect what the client loads and what it actually executes. Client behavior is not guaranteed by the installer.

## Claude Code

```sh
python tools/install_skill.py code-review --client claude-code --project ../demo-project --lang ru
python tools/install_skill.py code-review --client claude-code --project ../demo-project --lang ru --apply
```

This targets `.claude/skills/code-review/SKILL.md`. Review the instructions and start the client from that project. An existing installation is never overwritten by the installer, even when changing languages. Back it up and choose a fresh target before migrating.

## Browser-only ChatGPT, DeepSeek or another chat

Open `docs/index.html`, choose EN/RU, open a relevant skill and copy its instructions. Add the actual task, necessary non-sensitive excerpts and acceptance checks. Ask the assistant to distinguish tested behavior from proposed code. A text-only chat cannot acquire local files or execute local tests merely because a skill requests them.

## Русский

Создайте тестовый проект, выполните команду без `--apply` для просмотра целевого пути и повторите с `--apply`, только если путь верен. Для Codex используется `.agents/skills`, для Claude Code — `.claude/skills`. Параметр `--lang ru` устанавливает русский вариант в виде обычного `SKILL.md`. Без CLI просто скопируйте инструкцию из HTML-каталога. Существующие файлы не перезаписываются. При ошибке ввода-вывода проверьте возможную неполную установку; не удаляйте чужие данные автоматически.

## Documentation basis

- Agent Skills specification: https://agentskills.io/specification
- Codex skill guide: https://developers.openai.com/codex/skills
- OpenAI CLI documentation with both project-local paths: https://developers.openai.com/api/reference/cli
- Claude Code skills documentation: https://code.claude.com/docs/en/skills

Project-local file placement and installer output are tested locally. See the [2.0 discovery record](verification-v2.md) for a single Codex CLI version. Claude Code discovery, skill execution and model quality remain unverified. No paid API was called.

MCP tool loading is separate from these skill folders. See the [MCP launch guide](mcp.md) and [standalone official Python client trial](mcp-sdk-client.md) for the six-tool stdio server. An SDK protocol exchange does not demonstrate that a particular agent application loads or follows a `SKILL.md` file.

## macOS paths (0.6.2)

The installer accepts the standard direct `/var` → `/private/var` and `/tmp` → `/private/tmp` aliases on macOS, showing the canonical destination in its preview. Unexpected alias targets, arbitrary symlinks and symlinks below the canonical path are still rejected. If using another symlinked workspace, choose the actual directory deliberately; the installer does not resolve arbitrary links for you. This is not a defense against concurrent filesystem changes.

На macOS штатные ссылки `/var` и `/tmp` преобразуются в соответствующие реальные пути только при точном совпадении системной ссылки. Другие символические ссылки по-прежнему отклоняются. Перед `--apply` проверьте путь в предварительном просмотре.

## Skill packs (0.6.0)

See [community guide](community.md) for installing multiple curated skills into a project without overwriting existing skills.
