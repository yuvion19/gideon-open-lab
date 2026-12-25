# GIDEON Open Lab

Maintainer: [yuvion19](https://github.com/yuvion19). [Local ecosystem](docs/ecosystem.md) · [Web starter](docs/starter.html) · [Releases](https://github.com/yuvion19/gideon-open-lab/releases).

**Open-source AI agent skills, offline Python engineering tools and MCP workflows.**

An independent community-oriented collection of agent instructions and small tools, based on reusable engineering practices. No API keys, paid services or access to a private project are required for the starter kit. Development candidate 2.0.0-rc.1; the hosted library is independently versioned.

[Русский](README.ru.md) · [Browse skills](docs/index.html) · [Quick start](docs/quickstart.md) · [Catalog](catalog/tools.json) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Roadmap](ROADMAP.md) · [Receipt audit](docs/receipt-audit.md)

[GitHub repository](https://github.com/yuvion19/gideon-open-lab) · [CI results](https://github.com/yuvion19/gideon-open-lab/actions) · [Live library](https://drevniy-rusalka-qy3.pusk.io/) · [Verified site archive](https://drevniy-rusalka-qy3.pusk.io/download.html)

**New to AI skills?** [Open the online chat exporter](https://drevniy-rusalka-qy3.pusk.io/#chat-export) or [start without installing anything](docs/quickstart.md). Download the current repository snapshot from GitHub using Code → Download ZIP; that snapshot is not the separately manifest-verified site archive.

## Start in a browser

Extract the archive, open `docs/index.html` and describe a task. Choose a suggested skill, check the instructions and download a prompt. Try ten interactive lessons and the local token calculator. The hosted library has a separate release cycle.

[2.0 guide and limits](docs/workbench.md) · [Verification](docs/verification.md) · [Benchmark suites](docs/benchmark-suite.md)

## Start here

Requires Python 3.10+ and optionally Git. No pip dependencies for core tools and unit tests. Optional browser smoke tests use Playwright.

```sh
python tools/check.py
python -m unittest discover -s tests -v
python tools/install_skill.py hyperflow --target ./local-skills
python tools/install_skill.py hyperflow --target ./local-skills --apply
```

The first installation command is a dry run; `--apply` copies the selected skill and license notices to a new directory and refuses to overwrite an existing one. Choose a skills location supported by your agent. For a browser-only chat, paste the contents of the relevant SKILL.md and provide only non-sensitive task context.

## What's included

- 100 original reusable skill instructions in Agent Skills-style directories. They are text workflows, not independently running agents.
- 42 commands in the local Python launcher (including the SDK API, extension verifier and wheel builder). Original tools: repository validator, safe skill installer, context size estimator, hybrid rule-based skill router, static site generator, verified ZIP builder, router evaluator, CSV structure audit, static HTML link audit, skill-pack installer, chat-prompt exporter and verified download-page generator. New tools: project planning, context selection, local memory, paired benchmark, Python diagnostics, glTF audit, local MCP server, allowlisted workflow runner and unified CLI.
- 9 practical example templates, worked examples and routing fixtures and a curated starter catalog of upstream projects; each catalog entry is a pointer, not a local installation or endorsement.
- Offline HTML index, English/Russian onboarding, quality policy, tests, and CI configuration.

Skill format reference: https://agentskills.io/specification. Support and loading paths vary by client. No client-specific integration, hardware benchmark, external project runtime test or token savings guarantee is claimed.

## Explore and package

```sh
python tools/skill_router.py "regression test"
python tools/build_site.py --check
python tools/release.py build ../GIDEON-Open-Lab.zip
python tools/release.py verify ../GIDEON-Open-Lab.zip
```

Open `docs/index.html` in a browser. It contains complete English and Russian skill bodies, search, filters, manual skill recommendations, task brief builder and copy support (manual copy fallback). The 55 upstream references remain catalog-only. See [recipes](docs/recipes.md) and [publication steps](docs/publish.md). Rule-based routing is deterministic but not semantic; no skill is selected automatically. An archive manifest verifies integrity, not provenance or security.

## MCP inventory

[Offline MCP inventory](docs/mcp-inventory.md) fingerprints supplied tool descriptors, compares snapshots and checks explicit review pins. It does not connect to or call external tools.

## Smart Prompt Router

[Prompt Router](docs/prompt-router.md) connects seven output profiles to the existing skill ranking and twelve workflow recipes. Compose only explicitly selected public skills, within a character budget.

## Creative Studio

[Creative Studio](docs/creative-studio.md) builds original offline HTML design and motion examples and a material-bearing GLB cube, with exact manifests and reproducible verification.

## Resource-aware scheduling

[Resource-aware team scheduling](docs/team-resources.md) extends the existing team command with declared capacity limits, per-wave accounting and explicit review fingerprints.

## Control Center

[Open the offline Control Center](docs/control-center.html) for integrated recipe selection, prompt command previews, original creative previews, bundled MCP inventory and synthetic resource scheduling. See the [guide](docs/control-center.md).

## Workflow recipes

Use the [12 workflow recipes](docs/workflow-recipes.md) to select existing skills, external tool references and evidence requirements. Preview with `python tools/lab.py recipe design`; no external tool is started.

## Principles

Reuse verified work. Prefer reproducible evidence, least privilege, minimal context, free/open options and explicit approval for external side effects. Keep private data separate from public contributions. Mark proposed, tested and unverified results distinctly.

## License

Code, skill instructions and templates: Apache-2.0. Original educational prose in `docs/`: CC BY 4.0 (see [NOTICE](NOTICE)). External linked projects retain their own licenses. No affiliation with the linked projects is implied.

## Client profiles and evaluation

See [client installation](docs/clients.md) and [worked examples](examples/worked-examples.md). Run `python tools/evaluate_router.py --repeats 20` for a local synthetic router benchmark; this does not evaluate any AI model.

## Practical offline tools

[Export selected skills as one chat prompt](docs/chat-export.md), without installing an agent or contacting an AI service. Maintainers can also [generate a verified download page](docs/release-page.md) for a reviewed ZIP.

See [mini tools](docs/mini-tools.md) for CSV structure checks, local HTML link checks and the bilingual task brief builder. See [routing guide](docs/router.md) for controlled prefix matching, evidence, uncertainty and reproducible comparisons. On the new 36-case synthetic exercise set authored after rule freeze, top-1 improved from 16 to 22; the older 32-case set improved from 16 to 32 after tuning on its known results. Neither is an independently collected real-user benchmark. See [verification](docs/verification.md).

## Community

[Contribution guide](docs/community.md) · [Code of conduct](CODE_OF_CONDUCT.md). Fourteen skill packs can be previewed with `python tools/install_pack.py --list`. The catalog has 55 references, including 26 dated upstream license-source reviews; none are claimed to have passed runtime tests.

Browser exporter: search by bilingual name or keyword, select skills or one pack, then copy or save the generated text. Filtering never removes your selections. See [the guide](docs/chat-export.md).

## Practical workflow expansion / Новые практические навыки

Six new bilingual skills cover browser compatibility, localization/RTL, performance regression, source verification, resumable jobs and 3D scene validation. Two new packs — `cross-browser-web` and `reliable-workflows` — reuse existing installation and chat export tools. [Choose a workflow and see its evidence contract](docs/practical-skills.md). [0.8.0 verification scope](docs/verification-v0.8.0.md).

## Previous 1.0 milestone

100 bilingual workflows, 14 packs and nine new executable local tools. See the [module guide](docs/ecosystem.md) for precise limitations and examples. No actual model execution or agent-client discovery is claimed. The 0.8.0 verification record describes the historical hosted baseline.

## Developer SDK preview

[SDK guide](docs/sdk.md) — offline wheel, Python API, `gideon doctor`, and a data-only extension descriptor with explicit integrity checks. No published PyPI package or external-client conformance is claimed.

## Studio and document retrieval

[Open the offline Studio planner](docs/studio.html) · [Studio and retrieval guide](docs/studio-retrieval.md). Edit task dependencies, evidence references and approvals, export a compatible JSON plan, and retrieve bounded local excerpts by lexical BM25 ranking. The SDK exposes `retrieve_context`; MCP exposes the same read-only function as one of its six tools. No model is run, no documents are automatically discovered and no task is executed.

## Model selection and local execution

[Model routing guide](docs/model-routing.md) — select from explicit model metadata by capabilities, input plus reserved output tokens, available RAM/VRAM, declared API prices and separate remote/paid permissions. Every exclusion has a reason; missing prices or resource limits are not treated as zero.

```sh
python tools/lab.py model-route examples/model-routing.json
python tools/lab.py workflow examples/model-routing-workflow.json
```

The SDK exposes `route_model` and `run_workflow`; installed CLI offers `gideon model-route PATH`. The workflow runs six allowlisted pure operations. A model selection with no eligible candidate fails the step and blocks descendants. The Studio browser editor remains a planner. Model routing makes no model calls and does not reserve funds or verify supplied model metadata.

## Explicit local inference (preview)

[Local Ollama adapter](docs/local-inference.md): preview a digest-pinned local model job without network access; explicitly opt into one loopback generation request only on a trusted cloud-disabled server. No model downloads, paid/remote dispatch or output execution. Actual model runtime has not been verified.

## Prepare and inspect a local job

[Open Studio](docs/studio.html) to prepare a single-model job and save `local-job.json`. Enter the installed model's name/digest and reviewed memory/context figures; the builder never fills unknown memory with zero. [Builder guide](docs/studio-local.md).

```sh
python tools/lab.py local-infer local-job.json
python tools/lab.py local-infer local-job.json --inspect --confirm-local-only
```

The first command is offline. The second explicitly reads metadata from a trusted cloud-disabled loopback server and never sends the prompt. Loaded-model measurements are dated server assertions, not free-memory measurements or a guarantee of fit. Generation requires a separate `--execute --confirm-local-only` call. The SDK freezes each job before checking it; provider failures identify their stage and whether generation may have started. [Verification scope](docs/verification-v1.6.0-rc.1.md).

## Resource admission and run receipts

```sh
python tools/lab.py resources
python tools/lab.py local-infer local-job.json --inspect --confirm-local-only --require-resources --report inspect-run.jsonl
python tools/lab.py receipt inspect-run.jsonl
```

The optional [resource gate](docs/local-resources.md) samples client memory after server metadata checks and blocks an insufficient or unknown budget before prompt submission. It does not reserve memory or prove fit in the server process. Explicit [JSONL receipts](docs/run-receipts.md) record prepared, started and terminal states without prompt or response text. A new receipt must be writable and synced before HTTP begins; uncertain generation is never retried automatically. Installed CLI equivalents: `gideon-resources`, `gideon-local-infer`, `gideon-receipt`. Studio now displays these guarded command examples.

## MCP client interoperability (1.7 preview)

The six pure MCP tools now describe their nested input fields, required properties, ranges and unknown values in discoverable JSON Schemas. Successful results include `structuredContent` and the equivalent legacy JSON text. A known tool's invalid arguments produce a recoverable tool error; unknown tools and malformed protocol requests remain protocol errors. The transport rejects ambiguous JSON and invalid identifiers without echoing arbitrary error details.

[MCP launch and contract guide](docs/mcp.md) · [Optional official-client trial](docs/mcp-sdk-client.md). The standalone trial uses an already available official Python MCP client to launch the source or installed GIDEON server and exercise all six tools. It is separate from the dependency-free core tests and does not invoke models. Its evidence establishes the tested SDK/version exchange, not Codex/Claude Code skill discovery, full MCP conformance or model quality.
