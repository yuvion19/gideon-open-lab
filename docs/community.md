# Community starter / Для участников

The library is an unpublished release candidate. Once a repository is created, use the tool and skill suggestion forms in `.github/ISSUE_TEMPLATE/`. Until then, keep feedback as local Markdown. No external account or service is required to use the offline package.

## Add evidence, not popularity claims

- External references have `status: catalog-only`, `runtime_test: not-run` until a reproducible installation and test exists. Current schema deliberately does not support a runtime-tested promotion; changing it requires a reviewed schema extension.
- `license_review: source-reviewed` means an upstream license page or project label has been consulted. Store `license_id`, `license_source`, `license_checked` and `license_scope`. The record is dated, not pinned to a release. It does not certify third-party components, models, hosted services or all redistribution obligations.
- Use `pending` without evidence fields when a source has not been consulted. Recheck before redistribution. Do not execute unreviewed download/install commands simply to populate a catalog.

## Install a pack locally

```sh
python tools/install_pack.py --list --lang ru
python tools/install_pack.py starter --target ./local-skills --lang ru
python tools/install_pack.py starter --target ./local-skills --lang ru --apply
```

For an existing disposable project, use `--client codex --project ../demo` or `--client claude-code --project ../demo` instead of `--target`. Every selected destination is preflighted before writing. Overlapping existing skills cause refusal; use a fresh target. An interrupted or failed write can leave partial output, so inspect it before retrying. No client is started and no client compatibility guarantee is made.

## Русский

Предлагайте не просто ссылки, а конкретную задачу, первоисточник, условия лицензии, ограничения и воспроизводимый результат. Статус `source-reviewed` означает только просмотр источника лицензии, не аудит всей программы. Для установки набора сначала выполните команду без `--apply`. Если один из навыков уже существует, установщик откажется от записи всего набора на этапе предварительной проверки. При ошибке диска возможна неполная запись. Публичный репозиторий и служба модерации пока не запущены.
