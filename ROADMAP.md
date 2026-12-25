# GIDEON Open Lab — public roadmap / Публичная дорожная карта

Current candidate 2.0.0-rc.2 builds on the 1.7 MCP contracts. The hosted
library remains separately versioned. This roadmap describes proposed work,
not published releases, verified capabilities or delivery dates. Track the
stable-release gates in [issue #7](https://github.com/yuvion19/gideon-open-lab/issues/7).

| Priority | Workstream | Acceptance gate |
| --- | --- | --- |
| P0 | Real local inference | Explicit trusted, already installed model; device-specific evidence; bounded execution, uncertainty and no automatic retry |
| P0 | Runtime evidence and benchmarks | Redacted receipts, known/unknown token counts, fixed task sets; real trials separate from synthetic tests |
| P0 | Distribution | Exact-commit CI, reviewed licenses and secret audit, reproducible archives; explicit release approval |
| P0 | Client compatibility | Actual Codex, Claude Code and other supported client discovery; publish versions and tested scope |
| P1 | Agent orchestration | Bounded local DAG execution, explicit approvals, isolated workspaces, replay-safe steps and cancellation semantics |
| P1 | Project knowledge | Explicit local imports, provenance, isolation, export and deletion semantics; no private data in public fixtures |
| P1 | Model hub and browser runtime | User-selected models, license and resource checks, no automatic downloads or paid dispatch; real browser/device trials |
| P1 | Studio and skills | Validated skill editor, preview-first installation, task evidence, bilingual onboarding and keyboard access |
| P1 | Project Doctor and 3D toolkit | Reproducible, read-only diagnostics; format validation and reviewed patch previews before application |
| P2 | Community catalog and academy | Curated licensed contributions, tutorials, public examples, compatibility/evidence labels and extension integrity |

## Правила развития

- Продолжаем существующие модули, не дублируем их ради нового названия.
- Сначала реальные проверки локального ИИ, совместимости и воспроизводимости;
  затем ограниченная оркестрация агентов, память проектов, браузерный запуск,
  Studio, инструменты диагностики и общественный каталог.
- Для внешних моделей и инструментов фиксируем версии, лицензию, среду и
  результаты. Синтетический тест не доказывает качество модели.
- Не переносим закрытые исходники, персональные данные, секреты и реальные
  рабочие материалы в публичную библиотеку. Платные вызовы и публикация
  релизов требуют отдельного разрешения.
- Все предложения проходят ревью, регрессионные тесты, проверку исходников и
  точного коммита. Отдельно проверяем сайт, архивы и реальные устройства.

## Release boundaries

Historical provisional milestones: 1.8 — runtime and evidence; 1.9 — orchestration and
project knowledge; 2.x — Studio, browser execution, community ecosystem.
Milestones are adjustable; no autonomous agents, browser inference, third-party
client support, release, or benchmark claim is implied by listing them here.

## 2.0.0-rc.1 implementation update

[Workbench](docs/workbench.md) includes local scheduling, SQLite transfers, measured-pair analysis, multi-skill installation, an offline Academy and a GLB tool. [Evidence](docs/verification-v2.md) distinguishes local testing, client discovery and release status. Independent model execution, authenticated distribution and hosted publication remain separate steps.
