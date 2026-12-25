# Resource-aware team scheduling / Планирование ресурсов

The existing `team` scheduler can apply declared capacity limits to its local batches. It does not create a second queue or reserve OS resources. The six allowed pure operations and dependency/approval behavior stay unchanged.

1. Add a nonempty `resources` mapping to every job; define capacity in a separate JSON object. Names use lowercase ASCII letters, digits and hyphens; units are positive integers. Unknown, missing or individually infeasible requests are rejected before execution.
2. Preview the exact jobs, capacity policy, worker limit, approvals and cancellations. Review the waves and their resource totals. Each wave respects the worker limit, one job per agent and every declared capacity.
3. To execute, repeat the same parameters with `--run --expect-admission SHA256`, replacing SHA256 with the preview's `admission_sha256`. A changed input is rejected. This hash is an input fingerprint, not a signature, approval credential or executable identity.

```sh
python tools/lab.py team examples/team-resources.json --resource-policy examples/team-capacities.json --workers 2 --approve evaluate
```

The example has two synthetic resource slots. Preview never calls an operation. Running may produce fewer waves if dependencies fail or are blocked. The report contains declared totals, not observed RAM, VRAM or CPU use. No remote workers, models, external side effects or cross-process locking are added. Legacy calls without resources keep the existing behavior.

## Русский

Ресурсный режим расширяет существующую команду team. Для каждого задания указываются целочисленные требования, для всей группы — лимиты в отдельном JSON. Конфликты ресурсов и исполнителей разделяют задания на последовательные волны. Сначала проверьте предпросмотр; для исполнения передайте тот же набор параметров, добавив `--run --expect-admission` и SHA-256 из поля `admission_sha256`. Изменённые параметры требуют нового предпросмотра. Это декларативные лимиты локального планировщика, а не аппаратные резервации, измерения производительности или разрешение на внешние действия.
