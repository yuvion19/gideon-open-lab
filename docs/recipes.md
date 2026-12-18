# Practical workflows / Практические сценарии

These recipes combine skills, not new autonomous services. No paid API or external access is required to read them.

## Fix an existing project / Исправление существующего проекта

Use `repository-onboarding` → `bug-triage` → `test-design` → `code-review`. Give the agent a reproducible failure and permitted paths. The expected output is a minimal patch, regression test and exact verification commands. Do not rewrite an existing project by default.

## Optimize an AI workflow / Оптимизация работы ИИ

Use `hyperflow` → `prompt-evaluation` → `benchmark-design`. Keep model and task fixed; compare completion and actual measured cost. Character count is not token count. Report limitations if token telemetry is unavailable.

## Publish an independent tool / Публичный выпуск инструмента

Use `privacy-sanitize` → `dependency-audit` → `security-release` → `release-packaging`. Start with a fresh allowlisted export, record third-party licenses and do not upload private history. Verify exact release artifact and public access separately.

## Build a lightweight 3D experience / Лёгкая 3D-сцена

Use `3d-reference-audit` → `3d-performance` → `game-loop` → `benchmark-design`. Establish reference fidelity and repeatable camera paths, retain editable source, compare frame timing and visual quality before and after changes.

## Build an offline browser tool / Автономное веб-приложение

Use `html-offline-app` → `offline-data` → `accessibility-audit` → `test-design`. Validate import, migration and recovery, including quota or unsupported features. Run actual offline and mobile browser checks where possible.

## Check a multilingual web release / Проверка многоязычного веб-релиза

Use the `cross-browser-web` pack: `browser-compatibility` → `localization-rtl` → `accessibility-audit` → `performance-regression` → `static-link-audit`. Establish the supported environments and an unchanged baseline first. Deliver a browser/locale checklist, reproducible defects and measurements with explicit untested cases. Emulation is not a physical-device test.

## Resume interrupted work / Возобновление прерванной работы

Use the `reliable-workflows` pack: `source-verification` → `resumable-jobs` → `backup-restore` → `test-design` → `project-handoff`. Start from verified inputs, preserve checkpoints and reconcile unknown external outcomes before repeating actions. Deliver restart evidence and a recovery handoff. The instructions do not supply a queue or start a service.

## Validate a delivered scene / Проверка передаваемой сцены

Use `3d-reference-audit` → `3d-scene-validation` → `3d-performance`. Record export identity and inspect it in the target runtime. Separate format validity, visual quality, measured resource use and agreement with real-world references.
