# Workflow recipes / Рабочие сценарии

12 read-only plans connect existing skills and catalog references. Run:

```sh
python tools/lab.py recipe
python tools/lab.py recipe mcp
python tools/lab.py recipe orchestration
python tools/lab.py recipe 3d
```

The preview returns skill IDs, tool references, evidence requirements and actions requiring explicit approval. It does not execute programs, install tools, make network requests, write project files or invoke models. Catalog references retain their existing license and runtime-test status.

| ID | Purpose |
| --- | --- |
| skills | Provenance and license review |
| prompts | Prompt evaluation and context budget |
| design | Design system and responsive UI |
| motion | Motion and reduced-motion review |
| 3d | Scene, materials, LOD and validation |
| mcp | Tool contracts and permissions |
| orchestration | DAG, leases and recovery |
| remote | Authorized targets and reconnect evidence |
| memory | Scoped retrieval and restore |
| security | Local code review and supply chain |
| benchmark | Frozen cases and paired measurements |
| integration | Preview, backup and restoration |

Use the existing [workbench](workbench.md) for allowlisted local operations. The recipe command does not expand the SDK or MCP tool allowlist.

## Русский

Команда без аргумента показывает идентификаторы; команда с идентификатором возвращает JSON-план. Внешние программы представлены ссылками. Проверяйте версии, лицензии, разрешения и среду перед применением. Установка, запись, удаленный доступ, сетевые операции, расходы и публикация требуют отдельного согласования. План не подтверждает запуск инструментов.

## Source evidence / Лицензии

The new upstream entries have twelve commit-pinned root-license observations in the repository catalog. Ten have an identified root-license source; Natron and Semgrep remain pending because the upstream API reported NOASSERTION. The recipe preview includes the applicable source evidence records, including the observed commit, file path and digests. These observations refer only to the retrieved root files, not to installed versions, dependencies, other source files, binary distribution, assets or hosted terms. Local validation checks metadata consistency, not upstream authenticity or legal compatibility.

В каталоге зафиксированы точные коммиты и контрольные суммы 12 файлов лицензий. Для 10 определён корневой документ; Semgrep и Natron остаются на ручной проверке. Эти записи не подтверждают лицензию установленного пакета, всех его компонентов или безопасность запуска.
