"""Bounded local observations and a pure comparison of caller-declared budgets.

No allocation, model execution, network access, service changes, or GPU discovery
occurs by default. A sufficient budget is not proof that a model fits or that a
separate inference server shares this process's resource limits.
"""
import argparse
import ctypes
from datetime import datetime, timedelta, timezone
import json
import ntpath
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import time

MAX_MEMORY_MIB = 10_000_000
_MIB = 1024 * 1024
_MAX_NATIVE_BYTES = (1 << 64) - 1
_MAX_GPU_OUTPUT = 65_536
_GPU_TIMEOUT = 3.0
_CGROUP_ROOT = Path('/sys/fs/cgroup')
_CODE = re.compile(r'[a-z][a-z0-9_]{0,63}\Z', re.ASCII)
_TIMESTAMP = re.compile(
    r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})\Z',
    re.ASCII,
)
_GPU_ARGS = (
    '--query-gpu=index,memory.total,memory.free,mig.mode.current',
    '--format=csv,noheader,nounits',
)


class _Unavailable(Exception):
    """An internal fixed reason code; never wrap native exception text."""


def _read_text(path, max_bytes=131_072):
    # All callers construct paths from fixed OS interfaces, never public input.
    with open(path, 'rb') as stream:
        value = stream.read(max_bytes + 1)
    if len(value) > max_bytes:
        raise _Unavailable('native_output_too_large')
    try:
        return value.decode('ascii')
    except UnicodeError:
        raise _Unavailable('native_output_invalid') from None


def _uint_text(value, maximum=_MAX_NATIVE_BYTES):
    if not isinstance(value, str) or re.fullmatch(r'[0-9]{1,20}', value, re.ASCII) is None:
        raise _Unavailable('native_output_invalid')
    number = int(value)
    if number > maximum:
        raise _Unavailable('native_output_invalid')
    return number


def _memory_pair(total, available):
    if type(total) is not int or type(available) is not int or not 0 <= available <= total:
        raise _Unavailable('native_memory_invalid')
    total_mib, available_mib = total // _MIB, available // _MIB
    if total_mib > MAX_MEMORY_MIB:
        raise _Unavailable('native_memory_invalid')
    return total_mib, available_mib


def _parse_meminfo(text):
    values = {}
    for line in text.splitlines():
        if line.startswith(('MemTotal:', 'MemAvailable:')):
            match = re.fullmatch(r'(MemTotal|MemAvailable):[ \t]+([0-9]{1,20})[ \t]+kB[ \t]*', line, re.ASCII)
            if match is None or match[1] in values:
                raise _Unavailable('linux_meminfo_invalid')
            values[match[1]] = _uint_text(match[2]) * 1024
    if set(values) != {'MemTotal', 'MemAvailable'}:
        raise _Unavailable('linux_memavailable_unavailable')
    _memory_pair(values['MemTotal'], values['MemAvailable'])
    return values['MemTotal'], values['MemAvailable']


def _mount_path(value):
    # mountinfo uses these octal escapes; reject all other escape spellings.
    escapes = {'040': ' ', '011': '\t', '012': '\n', '134': '\\'}
    if re.search(r'\\(?!040|011|012|134)', value):
        raise _Unavailable('linux_cgroup_layout_unknown')
    return re.sub(r'\\(040|011|012|134)', lambda match: escapes[match[1]], value)


def _cgroup_components(membership, mountinfo):
    records = membership.splitlines()
    if len(records) != 1 or not records[0].startswith('0::/'):
        raise _Unavailable('linux_cgroup_version_unknown')
    group = records[0][3:]
    if len(group) > 4096 or not group.startswith('/'):
        raise _Unavailable('linux_cgroup_layout_unknown')
    components = () if group == '/' else tuple(group[1:].split('/'))
    if len(components) > 64 or any(
        item in ('.', '..') or re.fullmatch(r'[A-Za-z0-9_.:@-]{1,255}', item, re.ASCII) is None
        for item in components
    ):
        raise _Unavailable('linux_cgroup_layout_unknown')
    mounts = []
    for line in mountinfo.splitlines():
        parts = line.split(' - ')
        if len(parts) != 2 or len(parts[0].split()) < 6 or len(parts[1].split()) < 3:
            raise _Unavailable('linux_cgroup_layout_unknown')
        before, after = parts[0].split(), parts[1].split()
        if after[0] == 'cgroup':
            raise _Unavailable('linux_cgroup_version_unknown')
        if after[0] == 'cgroup2':
            mounts.append((_mount_path(before[3]), _mount_path(before[4])))
    if len(mounts) != 1 or mounts[0][1] != str(_CGROUP_ROOT):
        raise _Unavailable('linux_cgroup_mount_unknown')
    if mounts[0][0] != '/':
        raise _Unavailable('linux_cgroup_ancestry_hidden')
    return components


def _limit_value(text):
    value = text.strip()
    return None if value == 'max' else _uint_text(value)


def _linux_memory():
    total, available = _parse_meminfo(_read_text('/proc/meminfo'))
    membership = _read_text('/proc/self/cgroup', 16_384)
    mountinfo = _read_text('/proc/self/mountinfo', 1_048_576)
    components = _cgroup_components(membership, mountinfo)
    # memory.max exists only on non-root cgroups. At the mounted root it
    # establishes that some ancestors are hidden by a namespace/bind mount.
    try:
        _read_text(_CGROUP_ROOT / 'memory.max', 128)
    except FileNotFoundError:
        pass
    else:
        raise _Unavailable('linux_cgroup_ancestry_hidden')
    controllers = _read_text(_CGROUP_ROOT / 'cgroup.controllers', 4096).split()
    if 'memory' not in controllers:
        raise _Unavailable('linux_cgroup_controller_unknown')
    directory = _CGROUP_ROOT
    for component in components:
        directory = directory / component
        # A cgroup hierarchy cannot contain symlinks. Do not follow an
        # unexpected filesystem object if this is not the expected mount.
        if directory.is_symlink():
            raise _Unavailable('linux_cgroup_layout_unknown')
        maximum_text = _read_text(directory / 'memory.max', 128)
        high_text = _read_text(directory / 'memory.high', 128)
        current = _uint_text(_read_text(directory / 'memory.current', 128).strip())
        maximum, high = _limit_value(maximum_text), _limit_value(high_text)
        # memory.high is a throttle boundary, not a hard allocation limit.
        # This conservative budget stays below both visible boundaries.
        for limit in (maximum, high):
            if limit is not None:
                total = min(total, limit)
                available = min(available, max(0, limit - current))
        if (maximum_text != _read_text(directory / 'memory.max', 128)
                or high_text != _read_text(directory / 'memory.high', 128)):
            raise _Unavailable('linux_cgroup_changed')
    if (membership != _read_text('/proc/self/cgroup', 16_384)
            or mountinfo != _read_text('/proc/self/mountinfo', 1_048_576)):
        raise _Unavailable('linux_cgroup_changed')
    return _memory_pair(total, available)


class _MemoryStatusEx(ctypes.Structure):
    _fields_ = [('dwLength', ctypes.c_uint32), ('dwMemoryLoad', ctypes.c_uint32)] + [
        (name, ctypes.c_uint64) for name in (
            'ullTotalPhys', 'ullAvailPhys', 'ullTotalPageFile', 'ullAvailPageFile',
            'ullTotalVirtual', 'ullAvailVirtual', 'ullAvailExtendedVirtual',
        )
    ]


def _kernel32():
    # Restrict DLL loading to the system directory, including dependencies.
    return ctypes.WinDLL('kernel32.dll', use_last_error=True, winmode=0x00000800)


def _windows_memory():
    kernel = _kernel32()
    kernel.GetCurrentProcess.argtypes = []
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    kernel.IsProcessInJob.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
    kernel.IsProcessInJob.restype = ctypes.c_int
    in_job = ctypes.c_int()
    if not kernel.IsProcessInJob(kernel.GetCurrentProcess(), None, ctypes.byref(in_job)):
        raise _Unavailable('windows_job_scope_unknown')
    if in_job.value:
        raise _Unavailable('windows_job_limits_unknown')
    kernel.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(_MemoryStatusEx)]
    kernel.GlobalMemoryStatusEx.restype = ctypes.c_int
    status = _MemoryStatusEx()
    status.dwLength = ctypes.sizeof(status)
    if not kernel.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise _Unavailable('windows_memory_unavailable')
    return _memory_pair(status.ullTotalPhys, status.ullAvailPhys)


def _ram_observation():
    source, scope = 'unsupported', 'unknown'
    try:
        if sys.platform.startswith('linux'):
            source = 'linux_proc_meminfo_cgroup_v2'
            scope = 'host_physical_and_visible_client_cgroup_v2'
            total, available = _linux_memory()
        elif sys.platform == 'win32':
            source = 'windows_global_memory_status_ex'
            scope = 'host_physical_client_not_in_job'
            total, available = _windows_memory()
        else:
            raise _Unavailable('platform_unsupported')
    except Exception as error:
        reason = str(error) if isinstance(error, _Unavailable) else 'native_observation_unavailable'
        return {'status': 'unknown', 'total_mib': None, 'available_mib': None,
                'source': source, 'scope': 'unknown', 'reason': reason}
    return {'status': 'ok', 'total_mib': total, 'available_mib': available,
            'source': source, 'scope': scope, 'reason': None}


def _windows_system_directory():
    kernel = _kernel32()
    kernel.GetSystemDirectoryW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32]
    kernel.GetSystemDirectoryW.restype = ctypes.c_uint32
    buffer = ctypes.create_unicode_buffer(32768)
    length = kernel.GetSystemDirectoryW(buffer, len(buffer))
    if not 0 < length < len(buffer):
        raise _Unavailable('gpu_tool_unavailable')
    return buffer.value


def _nvidia_path():
    if sys.platform.startswith('linux'):
        path = Path('/usr/bin/nvidia-smi')
        # A fixed OS-owned executable and non-writable ancestor directories;
        # no PATH lookup, symlink target, user installation, or shell command.
        for candidate in (path, *path.parents):
            info = candidate.lstat()
            if stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
                raise _Unavailable('gpu_tool_untrusted')
        if not stat.S_ISREG(path.lstat().st_mode):
            raise _Unavailable('gpu_tool_untrusted')
        return str(path)
    if sys.platform == 'win32':
        path = ntpath.join(_windows_system_directory(), 'nvidia-smi.exe')
        info = os.stat(path, follow_symlinks=False)
        if not stat.S_ISREG(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise _Unavailable('gpu_tool_untrusted')
        return path
    raise _Unavailable('gpu_platform_unsupported')


def _pipe_reader(stream):
    """Return a nonblocking, bounded read; None means no bytes yet."""
    descriptor = stream.fileno()
    if sys.platform == 'win32':
        import msvcrt
        handle = msvcrt.get_osfhandle(descriptor)
        kernel = _kernel32()
        kernel.SetNamedPipeHandleState.argtypes = [
            ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32), ctypes.c_void_p, ctypes.c_void_p,
        ]
        kernel.SetNamedPipeHandleState.restype = ctypes.c_int
        mode = ctypes.c_uint32(1)  # PIPE_NOWAIT | PIPE_READMODE_BYTE
        if not kernel.SetNamedPipeHandleState(handle, ctypes.byref(mode), None, None):
            raise _Unavailable('gpu_pipe_unavailable')
        kernel.ReadFile.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32,
            ctypes.POINTER(ctypes.c_uint32), ctypes.c_void_p,
        ]
        kernel.ReadFile.restype = ctypes.c_int

        def read(size):
            buffer, count = ctypes.create_string_buffer(size), ctypes.c_uint32()
            if not kernel.ReadFile(handle, buffer, size, ctypes.byref(count), None):
                error = ctypes.get_last_error()
                if error == 232:  # ERROR_NO_DATA: nonblocking pipe is empty.
                    return None
                if error == 109:  # ERROR_BROKEN_PIPE: all writers closed.
                    return b''
                raise _Unavailable('gpu_query_failed')
            if count.value > size:
                raise _Unavailable('gpu_query_failed')
            return buffer.raw[:count.value]
        return read
    os.set_blocking(descriptor, False)

    def read(size):
        try:
            return os.read(descriptor, size)
        except BlockingIOError:
            return None
    return read


def _stop_query(process):
    # POSIX probes own a new process session. Kill only that probe's group;
    # an inherited pipe cannot keep a reader thread alive (there is no thread).
    try:
        if sys.platform.startswith('linux'):
            os.killpg(process.pid, signal.SIGKILL)
        else:
            process.kill()
    except OSError:
        pass
    try:
        process.wait(timeout=1)
    except subprocess.TimeoutExpired:
        pass


def _run_nvidia_query(path):
    env = {'LC_ALL': 'C', 'LANG': 'C'}
    options = {}
    if sys.platform == 'win32':
        system_root = ntpath.dirname(_windows_system_directory())
        env.update(SystemRoot=system_root, WINDIR=system_root)
        options['creationflags'] = subprocess.CREATE_NO_WINDOW
    else:
        options['start_new_session'] = True
    process = subprocess.Popen(
        [path, *_GPU_ARGS], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, shell=False, env=env, **options,
    )
    output, deadline = bytearray(), time.monotonic() + _GPU_TIMEOUT
    try:
        read = _pipe_reader(process.stdout)
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise _Unavailable('gpu_query_timeout')
            block = read(min(4096, _MAX_GPU_OUTPUT + 1 - len(output)))
            if block is None:
                time.sleep(min(0.01, remaining))
                continue
            if not block:
                process.wait(timeout=remaining)
                break
            output.extend(block)
            if len(output) > _MAX_GPU_OUTPUT:
                raise _Unavailable('gpu_output_too_large')
    except subprocess.TimeoutExpired:
        _stop_query(process)
        raise _Unavailable('gpu_query_timeout') from None
    except BaseException:
        _stop_query(process)
        raise
    finally:
        process.stdout.close()
    if process.returncode != 0:
        raise _Unavailable('gpu_query_failed')
    return bytes(output)


def _parse_gpu_csv(raw):
    if type(raw) is not bytes or len(raw) > _MAX_GPU_OUTPUT:
        raise _Unavailable('gpu_output_invalid')
    try:
        text = raw.decode('ascii').replace('\r\n', '\n')
    except UnicodeError:
        raise _Unavailable('gpu_output_invalid') from None
    if re.search(r'[\x00-\x08\x0b-\x1f\x7f]', text):
        raise _Unavailable('gpu_output_invalid')
    lines = text.split('\n')
    if lines and lines[-1] == '':
        lines.pop()
    if not 1 <= len(lines) <= 1024:
        raise _Unavailable('gpu_output_invalid')
    devices, seen = [], set()
    for line in lines:
        match = re.fullmatch(
            r'([0-9]{1,4}),[ \t]*([0-9]{1,8}),[ \t]*([0-9]{1,8}),[ \t]*(Disabled|Enabled|N/A|\[N/A\])',
            line, re.ASCII,
        )
        if match is None:
            raise _Unavailable('gpu_output_invalid')
        index, total, available = (int(match[i]) for i in (1, 2, 3))
        if index > 1023 or not 0 <= available <= total <= MAX_MEMORY_MIB or index in seen:
            raise _Unavailable('gpu_output_invalid')
        if match[4] == 'Enabled':
            raise _Unavailable('gpu_partition_scope_unknown')
        seen.add(index)
        devices.append({'index': index, 'total_mib': total, 'available_mib': available})
    return sorted(devices, key=lambda item: item['index'])


def _gpu_observation():
    try:
        # Process-local visibility is not evidence of the server's device or
        # of physical-card availability; preserve the uncertainty explicitly.
        if any(name in os.environ for name in (
            'NVML_MPS_DEVICE_ENUMERATION', 'CUDA_MPS_PIPE_DIRECTORY',
            'CUDA_VISIBLE_DEVICES', 'NVIDIA_VISIBLE_DEVICES',
        )):
            raise _Unavailable('gpu_visibility_scope_unknown')
        devices = _parse_gpu_csv(_run_nvidia_query(_nvidia_path()))
    except Exception as error:
        reason = str(error) if isinstance(error, _Unavailable) else 'gpu_tool_unavailable'
        return {'status': 'unknown', 'devices': [], 'source': 'nvidia_smi', 'reason': reason}
    return {'status': 'ok', 'devices': devices, 'source': 'nvidia_smi', 'reason': None}


def observe_local_resources(*, include_gpu=False):
    """Observe a limited local scope without network access or reserving RAM.

    Unsupported or uncertain measurements are explicit unknown values. GPU
    probing executes a fixed, bounded read-only command only when requested.
    """
    if type(include_gpu) is not bool:
        raise ValueError('include_gpu must be a boolean')
    # Timestamp before collection: GPU collection time cannot make older RAM
    # appear fresher. Evaluators must apply their own explicit current time.
    observed_at = datetime.now(timezone.utc).isoformat()
    ram = _ram_observation()
    gpu = (_gpu_observation() if include_gpu else
           {'status': 'not_requested', 'devices': [], 'source': 'not_requested', 'reason': None})
    return {'schema_version': 1, 'observed_at': observed_at, 'ram': ram, 'gpu': gpu,
            'network_used': False, 'resources_reserved': False}


def _fields(value, expected):
    if type(value) is not dict or set(value) != set(expected):
        raise ValueError('invalid fields')


def _integer(value, maximum=MAX_MEMORY_MIB):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError('invalid integer')


def _code(value):
    if type(value) is not str or _CODE.fullmatch(value) is None:
        raise ValueError('invalid code')


def _timestamp(value):
    if type(value) is not str or _TIMESTAMP.fullmatch(value) is None:
        raise ValueError('timestamp must be an aware ISO string')
    if value[-1] != 'Z' and (int(value[-5:-3]) > 23 or int(value[-2:]) > 59):
        raise ValueError('timestamp must be an aware ISO string')
    try:
        return datetime.fromisoformat(value.replace('Z', '+00:00')).astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise ValueError('timestamp must be an aware ISO string') from None


def _validate_observation(observation):
    _fields(observation, ('schema_version', 'observed_at', 'ram', 'gpu', 'network_used', 'resources_reserved'))
    if (type(observation['schema_version']) is not int or observation['schema_version'] != 1
            or observation['network_used'] is not False or observation['resources_reserved'] is not False):
        raise ValueError('invalid observation metadata')
    timestamp = _timestamp(observation['observed_at'])
    if not observation['observed_at'].endswith(('Z', '+00:00')):
        raise ValueError('observed_at must be UTC')
    ram, gpu = observation['ram'], observation['gpu']
    _fields(ram, ('status', 'total_mib', 'available_mib', 'source', 'scope', 'reason'))
    _fields(gpu, ('status', 'devices', 'source', 'reason'))
    for code in (ram['source'], ram['scope'], gpu['source']):
        _code(code)
    if ram['status'] == 'ok':
        _integer(ram['total_mib'])
        _integer(ram['available_mib'])
        if ram['available_mib'] > ram['total_mib'] or ram['reason'] is not None:
            raise ValueError('invalid RAM observation')
    elif ram['status'] == 'unknown':
        if ram['total_mib'] is not None or ram['available_mib'] is not None:
            raise ValueError('unknown RAM must have null amounts')
        _code(ram['reason'])
    else:
        raise ValueError('invalid RAM status')
    if type(gpu['devices']) is not list or len(gpu['devices']) > 1024:
        raise ValueError('invalid GPU devices')
    if gpu['status'] == 'ok':
        if not gpu['devices'] or gpu['reason'] is not None:
            raise ValueError('invalid GPU observation')
        seen = set()
        for device in gpu['devices']:
            _fields(device, ('index', 'total_mib', 'available_mib'))
            _integer(device['index'], 1023)
            _integer(device['total_mib'])
            _integer(device['available_mib'])
            if device['available_mib'] > device['total_mib'] or device['index'] in seen:
                raise ValueError('invalid GPU memory or duplicate index')
            seen.add(device['index'])
    elif gpu['status'] in ('unknown', 'not_requested'):
        if gpu['devices']:
            raise ValueError('unknown GPU must have no devices')
        if gpu['status'] == 'unknown':
            _code(gpu['reason'])
        elif gpu['reason'] is not None:
            raise ValueError('unrequested GPU must have no reason')
    else:
        raise ValueError('invalid GPU status')
    return timestamp


def evaluate_resource_budget(requirements, observation, *, now_utc,
                             ram_reserve_mib=512, vram_reserve_mib=256, max_age_seconds=10):
    """Pure, deterministic admission of caller estimates, never a fit guarantee.

    Invalid caller arguments raise ValueError. Invalid, stale, future, partial,
    or ambiguous observations yield unknown. No observer is called here.
    """
    _fields(requirements, ('ram_mib', 'vram_mib'))
    for value in (requirements['ram_mib'], requirements['vram_mib'], ram_reserve_mib, vram_reserve_mib):
        _integer(value)
    _integer(max_age_seconds, 3600)
    now = _timestamp(now_utc)

    def detail(required, reserve, skip=False):
        return {'status': 'not_required' if skip else 'unknown', 'required_mib': required,
                'reserve_mib': reserve, 'needed_mib': 0 if skip else required + reserve,
                'available_mib': None}

    result = {
        'schema_version': 1, 'status': 'unknown', 'reasons': [],
        'ram': detail(requirements['ram_mib'], ram_reserve_mib),
        'vram': detail(requirements['vram_mib'], vram_reserve_mib, requirements['vram_mib'] == 0),
        'requirement_source': 'caller_declared', 'resources_reserved': False, 'fit_verified': False,
    }
    try:
        observed = _validate_observation(observation)
    except (ValueError, TypeError, OverflowError, RecursionError):
        result['reasons'].append('invalid_observation')
        return result
    age = now - observed
    if age < -timedelta(seconds=1):
        result['reasons'].append('future_observation')
        return result
    if age > timedelta(seconds=max_age_seconds):
        result['reasons'].append('stale_observation')
        return result

    def compare(resource, available):
        item = result[resource]
        item['available_mib'] = available
        item['status'] = 'sufficient' if available >= item['needed_mib'] else 'insufficient'
        if item['status'] == 'insufficient':
            result['reasons'].append(resource + '_insufficient')

    if observation['ram']['status'] != 'ok':
        result['reasons'].append('ram_unknown')
    else:
        compare('ram', observation['ram']['available_mib'])
    if requirements['vram_mib'] > 0:
        gpu = observation['gpu']
        if gpu['status'] != 'ok':
            result['reasons'].append('gpu_' + gpu['status'])
        elif len(gpu['devices']) != 1:
            result['reasons'].append('gpu_not_single_device')
        else:
            compare('vram', gpu['devices'][0]['available_mib'])
    statuses = {result[key]['status'] for key in ('ram', 'vram')}
    # Explicit insufficiency is enough to deny a budget even if the other
    # resource is unknown; all unknown evidence still remains in reasons.
    if 'insufficient' in statuses:
        result['status'] = 'insufficient'
    elif 'unknown' not in statuses:
        result['status'] = 'sufficient'
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description='Observe local RAM and optionally NVIDIA memory; no network or reservation.')
    parser.add_argument('--gpu', action='store_true', help='also run a bounded query of a fixed system nvidia-smi executable')
    args = parser.parse_args(argv)
    print(json.dumps(observe_local_resources(include_gpu=args.gpu), ensure_ascii=True, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
