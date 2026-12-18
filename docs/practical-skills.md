# Practical skills / Практические навыки — 0.8.0

These six original workflows extend the existing library to 40 skills. They are instructions for a person or assistant with the relevant tools. Copying a skill does not install a browser, start a worker, validate a model or authorize publication. The Python core still has no third-party dependencies.

Шесть новых инструкций расширяют библиотеку до 40 навыков. Для выполнения нужны соответствующие инструменты и доступ. В обычном чате можно подготовить план и команды; фактическое выполнение следует подтверждать отдельно.

## Choose by the result / Выберите по результату

| Skill | When to use / Когда использовать | Required output / Ожидаемый результат |
| --- | --- | --- |
| `browser-compatibility` | A web flow must work in several browsers / Сценарий должен работать в нескольких браузерах | Environment matrix, reproduction steps and tested/blocked/untested states / Матрица среды, воспроизведение и статусы проверок |
| `localization-rtl` | Locales, language switching or mixed text directions / Языки, переключение и смешанные направления письма | Locale-by-flow checklist, approved fixes and linguistic gaps / Проверки по языкам, согласованные правки и вопросы перевода |
| `performance-regression` | Compare an existing baseline and a candidate / Сравнить базовую и новую версии | Raw samples, fixed budgets, comparable conditions and a decision / Исходные замеры, пороги, одинаковые условия и решение |
| `source-verification` | A report depends on factual claims / Для отчёта нужны проверенные факты | Claim ledger with exact evidence, dates, disagreement and inference / Таблица утверждений, доказательств, дат и неопределённости |
| `resumable-jobs` | Imports or conversions may stop midway / Импорт или конвертация могут прерваться | State contract, checkpoint identity, recovery and restart evidence / Состояния, контрольные точки, восстановление и результаты перезапуска |
| `3d-scene-validation` | Hand an export to a viewer or engine / Передать экспорт в просмотрщик или движок | Export identity, validator issues, runtime views and unresolved checks / Идентификатор экспорта, ошибки, виды из движка и непроверенное |

## Packs / Наборы

`cross-browser-web` combines browser compatibility, localization/RTL, accessibility, performance regression and static-link checks. Define supported browsers and locales, then inspect critical user flows. Keep the existing design and approved copy unless the task calls for changing them.

`reliable-workflows` combines source verification, resumable jobs, backup/restore, regression testing and project handoff. Establish reliable inputs and job identity, test interruption and reconciliation, and leave recovery instructions for the next operator.

Набор «Браузеры и многоязычный веб» подходит для проверки сайта перед выпуском. Набор «Надёжные рабочие процессы» помогает проверить пакетную обработку и продолжить её после сбоя. Прежние пять наборов сохраняют свой состав и порядок.

Use the browser's **Chat export** section, select one pack, choose EN or RU and generate. Manual skill selection also works. The exporter preserves complete instructions and refuses to exceed the character budget. It does not silently shorten a workflow.

```sh
python tools/chat_export.py --pack cross-browser-web --lang ru
python tools/chat_export.py --pack reliable-workflows --lang en
python tools/chat_export.py --skill 3d-scene-validation --lang ru
python tools/install_pack.py cross-browser-web --target ./local-skills --lang ru
```

The last command is a dry run. Add `--apply` only when the target is appropriate for the client and the proposed copies are wanted. Existing files are not overwritten. Read [client installation](clients.md) for directory-profile scope; a successful copy does not establish that an agent loaded a skill.

## Small task briefs / Короткие задания

**Multilingual website.** “Check the existing release's navigation, language switch and exported text. Use only the available browsers. Record the exact revision, versions and viewport; preserve form values during language changes. Report each failed, blocked or untested case.”

**Многоязычный сайт.** «Проверь навигацию, переключение языка и экспорт текста существующей версии. Используй доступные браузеры. Зафиксируй версии и размер окна; сохрани данные формы при смене языка. Перечисли ошибки, блокировки и непроверенные случаи».

**Interrupted import.** “Use synthetic records in an isolated copy. Interrupt the job before and after acknowledging an output, then resume in a fresh process. Compare completed records and external-effect counts with an uninterrupted run. Do not retry an uncertain effect until its status is reconciled.”

**Прерванный импорт.** «Работай с вымышленными записями в отдельной копии. Прерви задачу до и после подтверждения результата, продолжи новым процессом. Сравни записи и число внешних действий с непрерывным запуском. Перед повтором неопределённого действия сначала установи его статус».

**3D export.** “Keep the editable source. Record the exact exported bytes and target runtime. Check hierarchy, transforms, textures, materials and animation boundaries. A format validator's pass and a reference screenshot are separate pieces of evidence.”

## Technical references / Технические источники

Reviewed on 2026-12-18 to check the workflow wording. These are source references, not new dependencies or records of runtime tests. The skill text is original; project-specific tool settings still require the installed version's documentation.

| Reference | Scope used |
| --- | --- |
| [Agent Skills specification](https://agentskills.io/specification) | Skill directory and frontmatter conventions; client support is separate |
| [Playwright browsers](https://playwright.dev/docs/browsers) and [emulation](https://playwright.dev/docs/emulation) | Browser identity and the boundary of simulated device parameters |
| [W3C structural text direction](https://www.w3.org/International/questions/qa-html-dir) and [inline bidirectional text](https://www.w3.org/International/articles/inline-bidi-markup/index) | Base direction, logical layout and mixed-direction isolation |
| [Lighthouse score variability](https://github.com/GoogleChrome/lighthouse/blob/main/docs/variability.md) | Repeated measurements and environmental variation |
| [W3C PROV overview](https://www.w3.org/TR/prov-overview/) | Attribution, derivation and evidence provenance; provenance alone is not truth |
| [Temporal activity definition](https://docs.temporal.io/activity-definition) and [failure detection](https://docs.temporal.io/encyclopedia/detecting-activity-failures) | Repeated effects, destination-enforced idempotency, progress and cancellation boundaries; Temporal is not required |
| [Khronos glTF Validator](https://github.com/KhronosGroup/glTF-Validator) and [glTF 2.0 specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html) | Format checks, transforms, resources and target-runtime verification |

See [0.8.0 verification](verification-v0.8.0.md) for checks actually executed for this library. None of these instructions are a claim that external products or the user's unrelated projects have already been tested.
