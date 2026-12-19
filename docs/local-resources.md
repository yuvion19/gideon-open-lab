# Local resource observations and budget admission

GIDEON can observe a limited amount of local RAM and optional NVIDIA memory, then compare that observation with a caller-declared budget. The implementation uses Python 3.10+ and the standard library. It does not allocate or reserve memory, benchmark a model, download software, change a service, or use the network.

`sufficient` means only that a fresh, structurally valid observation covers the supplied requirement plus the configured reserve. Every evaluation retains `requirement_source: "caller_declared"`, `resources_reserved: false`, and `fit_verified: false`.

An inference server can run in a different cgroup, Windows Job Object, container, account, or GPU visibility context from this CLI. A host RAM sample and the CLI's visible limits do not establish the server's allocation limits, selected GPU, usable model context, or model fit. See [local inference](local-inference.md) for the separate server preflight and execution contract.

## Commands

From a source checkout:

```bash
python tools/lab.py resources
python tools/lab.py resources --gpu
```

The standalone source command is `python tools/local_resources.py`. The installed SDK command is `gideon-resources`; it accepts the same optional `--gpu` flag. No GPU tool is executed unless that flag or the API's explicit `include_gpu=True` is supplied.

These commands print one observation as JSON and return exit code 0 even when a measurement is `unknown`. A successful command is not a successful budget admission; consumers must inspect the JSON status. Invalid command arguments return argparse's exit code 2.

The optional `--require-resources` local-inference guard collects a fresh observation after server metadata preflight and before the generation request. A non-sufficient result blocks generation. Existing execution behavior remains unchanged when that guard is omitted. Collection itself does not contact the server; server preflight has its own network evidence.

## Observation API

```python
from tools.local_resources import observe_local_resources

snapshot = observe_local_resources(include_gpu=False)
```

`include_gpu` must be a real boolean; integers and strings raise `ValueError`. Unsupported platforms, unavailable native APIs, incomplete limits, invalid native output, and probe failures produce explicit unknown values with fixed reason codes. Native error messages, command output, filesystem paths, hostnames, UUIDs, model names, and GPU serial numbers are not returned.

The exact top-level fields are:

| Field | Contract |
| --- | --- |
| `schema_version` | Integer `1` |
| `observed_at` | Aware UTC ISO timestamp captured before collection starts |
| `ram` | RAM record described below |
| `gpu` | GPU record described below |
| `network_used` | Boolean `false` |
| `resources_reserved` | Boolean `false` |

The RAM record has exactly `status`, `total_mib`, `available_mib`, `source`, `scope`, and `reason`. An `ok` record contains integer amounts and `reason: null`. An `unknown` record contains null amounts and a fixed reason code. Memory values are whole MiB, rounded down, between 0 and 10,000,000 inclusive; availability cannot exceed total. On Linux, `total_mib` is the conservative visible capacity after cgroup boundaries, not necessarily installed physical RAM.

The GPU record has exactly `status`, `devices`, `source`, and `reason`. Its status is `ok`, `unknown`, or `not_requested`. Every device contains only `index`, `total_mib`, and `available_mib`. Device indices are unique integers from 0 through 1023; amounts obey the same MiB limits as RAM. Unknown and unrequested records have an empty device list. An unrequested record has `reason: null`.

For example, the following is a synthetic illustration of an uninspectable Linux environment, not a hardware measurement:

```json
{
  "schema_version": 1,
  "observed_at": "2026-12-20T12:00:00+00:00",
  "ram": {
    "status": "unknown",
    "total_mib": null,
    "available_mib": null,
    "source": "linux_proc_meminfo_cgroup_v2",
    "scope": "unknown",
    "reason": "linux_cgroup_mount_unknown"
  },
  "gpu": {
    "status": "not_requested",
    "devices": [],
    "source": "not_requested",
    "reason": null
  },
  "network_used": false,
  "resources_reserved": false
}
```

## Platform coverage and scope

### Linux

The collector uses `MemTotal` and `MemAvailable` from the fixed `/proc/meminfo` interface. It does not substitute `MemFree`, swap, cached memory arithmetic, or a guessed percentage when `MemAvailable` is absent. The kernel describes `MemAvailable` as an estimate for new applications without swapping; it is not an allocation guarantee. [Kernel proc documentation](https://docs.kernel.org/filesystems/proc.html)

The collector requires one unambiguous cgroup-v2 membership and one visible cgroup-v2 mount at `/sys/fs/cgroup`, with a mount root of `/`. It verifies that the memory controller is discoverable and inspects every visible non-root ancestor from the hierarchy root to this process's group. At each ancestor it reads `memory.current`, `memory.max`, and `memory.high`.

For every finite limit, available headroom is bounded by `max(0, limit - memory.current)`. The final RAM availability is the minimum of host `MemAvailable` and all these visible headrooms. Total capacity is bounded by the same finite limits. This includes `memory.high` conservatively: that value is a throttle boundary, while `memory.max` is the hard boundary. Parent usage includes descendants, so a permissive leaf cannot bypass a tighter parent. [Kernel cgroup-v2 documentation](https://docs.kernel.org/admin-guide/cgroup-v2.html)

Both limit values are read again, and membership/mount layout is checked again after the sample. A detected change returns unknown. These checks do not make the measurements atomic and do not stop other processes from allocating memory immediately afterward.

The following cases return unknown rather than host-wide memory presented as usable client memory:

- cgroup v1, a mixed hierarchy, multiple/absent mounts, unsupported paths or path components, or an unreadable required file;
- a non-root mount root, or `memory.max` at the mounted root, indicating hidden ancestry;
- an undiscoverable memory controller, missing accounting in the process's group, or changed limits/layout;
- malformed, duplicate, inconsistent, excessive, or non-ASCII native data.

The implementation does not evaluate address-space limits, `RLIMIT_AS`, `RLIMIT_DATA`, NUMA placement, cpuset placement, pinned-memory limits, reclaim behavior, or a separate server's cgroup. The successful scope label is `host_physical_and_visible_client_cgroup_v2`. It deliberately does not promise that this process, an inference server, or a model can allocate the reported amount.

### Windows

The collector calls `GlobalMemoryStatusEx` through `ctypes`, initializes the exact `MEMORYSTATUSEX` structure size, and reads physical total and available bytes. It does not treat pagefile/commit or virtual-address capacity as free physical RAM. [Microsoft GlobalMemoryStatusEx](https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/nf-sysinfoapi-globalmemorystatusex), [MEMORYSTATUSEX fields](https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/ns-sysinfoapi-memorystatusex)

It also calls `IsProcessInJob` with a null Job Object handle to check this process's membership in any job. Membership, or failure to determine membership, produces unknown because this implementation does not inspect all job limits. Successful observations are labeled `host_physical_client_not_in_job`; they still do not describe the independent inference server's job, process commit limit, or future allocation success. [Microsoft IsProcessInJob](https://learn.microsoft.com/en-us/windows/win32/api/jobapi/nf-jobapi-isprocessinjob)

### macOS and other systems

RAM is `unknown` with `platform_unsupported`. The implementation does not report synthetic available memory on unsupported systems. Adding an adapter requires a separately reviewed native source, explicit scope, and tests; installing a dependency is not an automatic fallback.

## Optional NVIDIA observations

Only two executable locations are considered: `/usr/bin/nvidia-smi` on Linux and `nvidia-smi.exe` in the Windows system directory obtained from `GetSystemDirectoryW`. The Linux executable and ancestors must be root-owned and not group/world writable; symlinks are refused. Windows reparse-point executables are refused. User installs, `PATH` search, shell commands, and the legacy Program Files NVSMI location are not used.

The fixed, read-only query requests `index,memory.total,memory.free,mig.mode.current` in CSV without headers or units. Only index and memory amounts appear in public results. NVIDIA documents selective queries and CSV formatting, and warns that command output is not guaranteed to remain backward compatible; unrecognized output therefore returns unknown. [NVIDIA nvidia-smi documentation](https://docs.nvidia.com/deploy/nvidia-smi/index.html)

The parser accepts ASCII numeric amounts, exactly four columns, LF or CRLF line endings, at most 1024 unique indices, and at most 65,536 bytes. It refuses units, identifiers, duplicate indices, unavailable memory values, extra data, impossible amounts, and unrecognized MIG modes. `Enabled` MIG mode returns `gpu_partition_scope_unknown`; `Disabled` and the explicitly unsupported-mode spellings `N/A`/`[N/A]` are accepted.

Any explicitly present `NVML_MPS_DEVICE_ENUMERATION`, `CUDA_MPS_PIPE_DIRECTORY`, `CUDA_VISIBLE_DEVICES`, or `NVIDIA_VISIBLE_DEVICES` environment variable causes `gpu_visibility_scope_unknown`. This includes empty or zero-valued overrides: the adapter makes no inference about the relationship between a process-local view and the inference server. NVIDIA documents an MPS mode in which enumeration represents process-local views. [NVIDIA nvidia-smi documentation](https://docs.nvidia.com/deploy/nvidia-smi/index.html)

The subprocess receives a minimal environment, has no shell or stdin, and discards stderr. Output reads are nonblocking and bounded; the read/wait deadline is three seconds after process creation, with up to one additional second to reap a terminated child. A process-creation system call itself is not covered by that deadline. Linux probes own a separate process session so a timeout can terminate the probe's descendants. Windows manages the direct child and uses nonblocking native pipe reads. No reader thread or output file is created. [Python subprocess documentation](https://docs.python.org/3/library/subprocess.html), [Microsoft SetNamedPipeHandleState](https://learn.microsoft.com/en-us/windows/win32/api/namedpipeapi/nf-namedpipeapi-setnamedpipehandlestate), [Microsoft pipe wait modes](https://learn.microsoft.com/en-us/windows/win32/ipc/named-pipe-type-read-and-wait-modes)

These readings are not general GPU discovery. AMD, Intel, Apple unified memory, GPU reservations, device permissions, vGPU policy, server GPU selection, model placement, and multi-GPU scheduling are not verified. A single observed NVIDIA device still does not establish that the inference server uses it.

## Pure budget evaluator

```python
from datetime import datetime, timezone
from tools.local_resources import observe_local_resources, evaluate_resource_budget

snapshot = observe_local_resources(include_gpu=False)
decision = evaluate_resource_budget(
    {"ram_mib": 2048, "vram_mib": 0},
    snapshot,
    now_utc=datetime.now(timezone.utc).isoformat(),
    ram_reserve_mib=512,
    vram_reserve_mib=256,
    max_age_seconds=10,
)
```

The evaluator performs no I/O, reads no current clock, invokes no observer, and does not mutate its inputs. `requirements` must contain exactly `ram_mib` and `vram_mib`, both strict integers from 0 through 10,000,000. Reserves use the same integer range. `max_age_seconds` is a strict integer from 0 through 3600. Invalid caller arguments raise `ValueError`.

`now_utc` must be an aware ISO string with seconds and at most six fractional digits; `Z` and explicit numeric offsets are accepted and normalized to UTC. The observation timestamp must itself be UTC (`Z` or `+00:00`). Naive timestamps are rejected. An observation older than `max_age_seconds`, or more than one second in the future, yields unknown. The exact age limit and exactly one second of future skew are accepted.

Validation covers the entire observation, including GPU fields when VRAM is not required. Extra or missing fields, booleans used as integers, contradictory status/amount fields, duplicate GPU indices, and out-of-range values are invalid. Source, scope, and reason labels use bounded ASCII codes; they are descriptive evidence, not authentication. A caller can fabricate an observation, so passing validation does not establish its provenance.

The result has `schema_version`, `status`, `reasons`, `ram`, `vram`, `requirement_source`, `resources_reserved`, and `fit_verified`. Each resource detail contains `status`, `required_mib`, `reserve_mib`, `needed_mib`, and `available_mib`.

RAM always requires a valid available amount covering `required_mib + reserve_mib`. A zero VRAM requirement uses `not_required`, sets `needed_mib` to zero, and skips GPU availability checks. A positive VRAM requirement needs exactly one valid observed GPU and checks the full requirement plus its reserve. Multiple devices are not summed or implicitly selected.

| Result or reason | Meaning |
| --- | --- |
| `sufficient`, empty reasons | Every required resource meets its declared budget plus reserve |
| `ram_insufficient`, `vram_insufficient` | Observed headroom falls below the requirement plus reserve |
| `ram_unknown` | No valid RAM availability measurement |
| `gpu_not_requested`, `gpu_unknown` | Required GPU availability was not observed |
| `gpu_not_single_device` | More than one device was observed, with no established selection |
| `invalid_observation` | The complete observation schema is invalid |
| `stale_observation` | Observation age exceeds the configured maximum |
| `future_observation` | Timestamp is more than one second ahead of the explicit current time |

An explicit insufficiency makes the overall decision `insufficient` even if another resource is unknown; all reasons remain visible. Otherwise incomplete evidence makes it `unknown`. Neither result authorizes generation, chooses a smaller model, reduces the requested context, assumes offloading, or requests a model download.

Requirements remain caller estimates. A model already resident in memory can make this full-budget comparison intentionally conservative. Other processes can consume memory after a successful check. The model's actual runtime allocation pattern is not measured, and reserves are arithmetic margins rather than allocated memory.

## Verification and dependency choice

The focused suite is `python -m unittest tests.test_local_resources -v`. It covers Linux parent limits, pressure boundaries, hidden/incomplete hierarchies, changing membership/limits, native Windows ABI/job behavior through synthetic functions, invalid data, freshness boundaries, multi-GPU refusal, full reserves, input immutability, sanitized failures, and explicit GPU opt-in. Actual synthetic subprocesses exercise output caps, stderr discard, timeout, and an inherited-pipe regression. Those subprocesses are test programs, not NVIDIA hardware tests.

The native-shape test invokes the real RAM observer on the executing platform and accepts either an honest measured value or an explicit unknown. It does not turn a simulated Windows API, a synthetic GPU row, a Linux container sample, or a passing test count into evidence about another computer. Real Windows/GPU coverage must be recorded separately in [verification](verification.md).

[psutil](https://psutil.io/) was considered as an established cross-platform alternative. This adapter keeps the project's standard-library-only core and intentionally narrower platform/scope coverage. No psutil code is copied and no psutil installation is required.
