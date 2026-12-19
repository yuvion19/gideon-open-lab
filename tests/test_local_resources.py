import copy
import ctypes
from datetime import datetime, timezone
import io
import json
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from tools import local_resources as lr


NOW = '2026-12-20T12:00:00Z'
MIB = 1024 * 1024
MEMINFO = 'MemTotal: 8388608 kB\nMemFree: 1 kB\nMemAvailable: 6291456 kB\n'
MOUNTINFO = '21 20 0:27 / /sys/fs/cgroup ro,nosuid,nodev - cgroup2 cgroup rw\n'


def observation(ram=4096, gpu=None):
    return {
        'schema_version': 1, 'observed_at': NOW,
        'ram': {'status': 'ok', 'total_mib': 8192, 'available_mib': ram,
                'source': 'test_fixture', 'scope': 'client_process_environment', 'reason': None},
        'gpu': ({'status': 'not_requested', 'devices': [], 'source': 'not_requested', 'reason': None}
                if gpu is None else
                {'status': 'ok', 'devices': gpu, 'source': 'test_fixture', 'reason': None}),
        'network_used': False, 'resources_reserved': False,
    }


def linux_files(group='/work.slice/client.scope'):
    files = {
        '/proc/meminfo': MEMINFO,
        '/proc/self/cgroup': '0::' + group + '\n',
        '/proc/self/mountinfo': MOUNTINFO,
        '/sys/fs/cgroup/cgroup.controllers': 'cpu memory pids\n',
    }
    current = '/sys/fs/cgroup'
    for component in group.strip('/').split('/') if group != '/' else ():
        current += '/' + component
        files.update({current + '/memory.max': 'max\n', current + '/memory.high': 'max\n',
                      current + '/memory.current': str(512 * MIB) + '\n'})
    return files


def reader(files):
    def read(path, max_bytes=131_072):
        value = files.get(str(path))
        if value is None:
            raise FileNotFoundError('private fixture path must not be emitted')
        if isinstance(value, Exception):
            raise value
        return value
    return read


class LinuxResourceTests(unittest.TestCase):
    def setUp(self):
        # Changing sys.platform does not change pathlib's host path flavor.
        # Synthetic cgroups always use POSIX paths and a mocked symlink probe,
        # so these Linux branches run on Windows without touching its disk.
        root_patch = patch.object(lr, '_CGROUP_ROOT', PurePosixPath('/sys/fs/cgroup'))
        symlink_patch = patch.object(PurePosixPath, 'is_symlink', return_value=False, create=True)
        root_patch.start()
        self.addCleanup(root_patch.stop)
        symlink_patch.start()
        self.addCleanup(symlink_patch.stop)

    def collect(self, files):
        with patch.object(lr.sys, 'platform', 'linux'), patch.object(lr, '_read_text', side_effect=reader(files)):
            return lr.observe_local_resources()['ram']

    def test_parent_headroom_and_high_boundary_limit_leaf(self):
        files = linux_files()
        parent = '/sys/fs/cgroup/work.slice/'
        leaf = parent + 'client.scope/'
        files.update({parent + 'memory.max': str(4096 * MIB), parent + 'memory.current': str(3584 * MIB),
                      leaf + 'memory.max': str(3072 * MIB), leaf + 'memory.high': str(2048 * MIB),
                      leaf + 'memory.current': str(1024 * MIB)})
        ram = self.collect(files)
        self.assertEqual((ram['status'], ram['total_mib'], ram['available_mib']), ('ok', 2048, 512))
        self.assertIn('client_cgroup_v2', ram['scope'])

    def test_host_root_with_visible_unlimited_hierarchy_uses_memavailable(self):
        ram = self.collect(linux_files('/'))
        self.assertEqual((ram['total_mib'], ram['available_mib']), (8192, 6144))

    def test_memory_above_parent_boundary_is_zero_headroom(self):
        files = linux_files()
        files['/sys/fs/cgroup/work.slice/memory.max'] = str(128 * MIB)
        ram = self.collect(files)
        self.assertEqual((ram['status'], ram['available_mib']), ('ok', 0))

    def test_byte_headroom_is_rounded_down(self):
        files = linux_files()
        files['/sys/fs/cgroup/work.slice/memory.max'] = str(514 * MIB - 1)
        ram = self.collect(files)
        self.assertEqual((ram['total_mib'], ram['available_mib']), (513, 1))

    def test_hidden_and_unsupported_layouts_are_unknown(self):
        cases = [
            ('v1', '/proc/self/cgroup', '4:memory:/work\n'),
            ('hybrid', '/proc/self/cgroup', '0::/work\n4:cpu:/work\n'),
            ('missing_mount', '/proc/self/mountinfo', ''),
            ('nonstandard_mount', '/proc/self/mountinfo', MOUNTINFO.replace('/sys/fs/cgroup', '/other')),
            ('hidden_mount', '/proc/self/mountinfo', MOUNTINFO.replace('0:27 / ', '0:27 /hidden ')),
            ('duplicate_mount', '/proc/self/mountinfo', MOUNTINFO * 2),
            ('hidden_root', '/sys/fs/cgroup/memory.max', 'max\n'),
            ('missing_controller', '/sys/fs/cgroup/cgroup.controllers', 'cpu pids\n'),
            ('missing_leaf', '/sys/fs/cgroup/work.slice/client.scope/memory.current', None),
            ('invalid_current', '/sys/fs/cgroup/work.slice/memory.current', '-1\n'),
            ('invalid_limit', '/sys/fs/cgroup/work.slice/memory.max', 'infinity\n'),
            ('unreadable_limit', '/sys/fs/cgroup/work.slice/memory.max', PermissionError('PRIVATE_HOST_PATH')),
            ('traversal', '/proc/self/cgroup', '0::/../private\n'),
            ('control_character', '/proc/self/cgroup', '0::/private\x00name\n'),
        ]
        for label, key, value in cases:
            with self.subTest(case=label):
                files = linux_files()
                files[key] = value
                ram = self.collect(files)
                self.assertEqual(ram['status'], 'unknown')
                self.assertIsNone(ram['available_mib'])
                self.assertIsNone(ram['total_mib'])
                self.assertNotIn('PRIVATE_HOST_PATH', json.dumps(ram))
                self.assertNotIn('/sys/', json.dumps(ram))

    def test_changed_membership_or_limit_is_not_accepted(self):
        for changed in ('/proc/self/cgroup', '/sys/fs/cgroup/work.slice/memory.max'):
            files, calls = linux_files(), {}
            base = reader(files)
            def read(path, max_bytes=131_072):
                key = str(path)
                calls[key] = calls.get(key, 0) + 1
                if key == changed and calls[key] > 1:
                    return '0::/other\n' if key.startswith('/proc/') else str(1024 * MIB)
                return base(path, max_bytes)
            with self.subTest(changed=changed), patch.object(lr.sys, 'platform', 'linux'), patch.object(lr, '_read_text', side_effect=read):
                self.assertEqual(lr.observe_local_resources()['ram']['reason'], 'linux_cgroup_changed')

    def test_no_memfree_fallback_and_invalid_meminfo(self):
        for text in (
            'MemTotal: 1024 kB\nMemFree: 1024 kB\n',
            'MemTotal: 1024 kB\nMemAvailable: 1025 kB\n',
            'MemTotal: 1024 kB\nMemAvailable: -1 kB\n',
            MEMINFO + 'MemAvailable: 100 kB\n',
            MEMINFO.replace('kB', 'MB'),
            'MemTotal: 99999999999999999999 kB\nMemAvailable: 0 kB\n',
        ):
            with self.subTest(text=text[:40]), self.assertRaises(lr._Unavailable):
                lr._parse_meminfo(text)

    def test_native_reads_are_bounded_and_ascii_only(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'fixture'
            path.write_bytes(b'a' * 33)
            with self.assertRaisesRegex(lr._Unavailable, 'native_output_too_large'):
                lr._read_text(path, 32)
            path.write_bytes(b'\xff')
            with self.assertRaisesRegex(lr._Unavailable, 'native_output_invalid'):
                lr._read_text(path)


class NativeResourceTests(unittest.TestCase):
    def test_real_native_observation_schema_without_gpu_request(self):
        with patch.object(lr, '_gpu_observation', side_effect=AssertionError('GPU request was not authorized')):
            result = lr.observe_local_resources()
        lr._validate_observation(result)
        self.assertFalse(result['network_used'])
        self.assertFalse(result['resources_reserved'])
        self.assertEqual(result['gpu']['status'], 'not_requested')
        # Native RAM may be unknown in an uninspectable container or Job
        # Object. A schema test does not turn it into a measured fit claim.
        self.assertIn(result['ram']['status'], ('ok', 'unknown'))

    def test_unsupported_platform_is_unknown_and_errors_are_sanitized(self):
        with patch.object(lr.sys, 'platform', 'darwin'):
            self.assertEqual(lr.observe_local_resources()['ram']['reason'], 'platform_unsupported')
        with patch.object(lr.sys, 'platform', 'linux'), patch.object(lr, '_linux_memory', side_effect=OSError('PRIVATE_PATH_AND_HOST')):
            value = lr.observe_local_resources()
            self.assertEqual(value['ram']['status'], 'unknown')
            self.assertNotIn('PRIVATE_PATH_AND_HOST', json.dumps(value))

    def test_include_gpu_requires_a_real_boolean(self):
        for value in (0, 1, None, 'true', [], {}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                lr.observe_local_resources(include_gpu=value)

    def test_windows_abi_and_job_checks_with_synthetic_native_functions(self):
        class Function:
            def __init__(self, callback):
                self.callback = callback
            def __call__(self, *args):
                return self.callback(*args)
        class Kernel:
            pass
        for in_job, check_ok, memory_ok in ((False, True, True), (True, True, True),
                                            (False, False, True), (False, True, False)):
            with self.subTest(in_job=in_job, check_ok=check_ok, memory_ok=memory_ok):
                kernel, calls = Kernel(), []
                def job_check(handle, job_handle, result):
                    self.assertIsNone(job_handle)
                    self.assertEqual(handle, 42)
                    result._obj.value = int(in_job)
                    return int(check_ok)
                def memory(status):
                    calls.append('memory')
                    self.assertEqual(status._obj.dwLength, 64)
                    status._obj.ullTotalPhys = 8192 * MIB
                    status._obj.ullAvailPhys = 3072 * MIB + 123
                    return int(memory_ok)
                kernel.GetCurrentProcess = Function(lambda: 42)
                kernel.IsProcessInJob = Function(job_check)
                kernel.GlobalMemoryStatusEx = Function(memory)
                self.assertEqual(ctypes.sizeof(lr._MemoryStatusEx), 64)
                with patch.object(lr, '_kernel32', return_value=kernel), patch.object(lr.sys, 'platform', 'win32'):
                    result = lr.observe_local_resources()['ram']
                if not in_job and check_ok and memory_ok:
                    self.assertEqual((result['status'], result['available_mib']), ('ok', 3072))
                    self.assertEqual(result['scope'], 'host_physical_client_not_in_job')
                else:
                    self.assertEqual(result['status'], 'unknown')
                    self.assertIsNone(result['available_mib'])
                if in_job or not check_ok:
                    self.assertEqual(calls, [])


class GpuResourceTests(unittest.TestCase):
    def test_strict_numeric_csv_and_mig_filter(self):
        self.assertEqual(lr._parse_gpu_csv(b'1, 8192, 1024, [N/A]\r\n0, 4096, 4096, Disabled\r\n'), [
            {'index': 0, 'total_mib': 4096, 'available_mib': 4096},
            {'index': 1, 'total_mib': 8192, 'available_mib': 1024},
        ])
        with self.assertRaisesRegex(lr._Unavailable, 'gpu_partition_scope_unknown'):
            lr._parse_gpu_csv(b'0, 4096, 4096, Enabled\n')
        for raw in (
            b'', b'\n', b'0, 4096, 1\n', b'GPU-PRIVATE, 4096, 1, Disabled\n',
            b'0, 4096 MiB, 1, Disabled\n', b'0, 4096, N/A, Disabled\n',
            b'0, 1, 2, Disabled\n', b'1024, 4096, 1, Disabled\n',
            b'0, 10000001, 1, Disabled\n', b'-1, 4096, 1, Disabled\n',
            b'0, 4096, 1, Disabled\n0, 4096, 1, Disabled\n',
            b'0, 4096, 1, Disabled\n\n', b'0, 4096, 1, Disabled\v',
            b'0, 4096, 1, Disabled\r', b'0, 4096, 1, Disabled\xff',
            b'x' * (lr._MAX_GPU_OUTPUT + 1),
        ):
            with self.subTest(raw=raw[:45]), self.assertRaises(lr._Unavailable):
                lr._parse_gpu_csv(raw)

    def test_visibility_overrides_fail_closed_without_executing(self):
        for name in ('CUDA_VISIBLE_DEVICES', 'NVIDIA_VISIBLE_DEVICES', 'CUDA_MPS_PIPE_DIRECTORY', 'NVML_MPS_DEVICE_ENUMERATION'):
            with self.subTest(name=name), patch.dict(lr.os.environ, {name: '0'}, clear=True), patch.object(lr, '_run_nvidia_query') as run:
                result = lr.observe_local_resources(include_gpu=True)['gpu']
                self.assertEqual(result['reason'], 'gpu_visibility_scope_unknown')
                run.assert_not_called()

    def test_tool_failures_cannot_expose_native_stderr_or_paths(self):
        with patch.dict(lr.os.environ, {}, clear=True), patch.object(lr, '_nvidia_path', side_effect=OSError('PRIVATE_TOOL_LOCATION')):
            gpu = lr.observe_local_resources(include_gpu=True)['gpu']
        self.assertEqual(gpu, {'status': 'unknown', 'devices': [], 'source': 'nvidia_smi', 'reason': 'gpu_tool_unavailable'})

    def test_gpu_probe_remains_explicit_and_public_data_is_numeric(self):
        with patch.dict(lr.os.environ, {}, clear=True), patch.object(lr, '_nvidia_path', return_value='/usr/bin/nvidia-smi'), patch.object(lr, '_run_nvidia_query', return_value=b'0, 8192, 4096, Disabled\n') as run:
            value = lr.observe_local_resources(include_gpu=True)
        lr._validate_observation(value)
        self.assertEqual(value['gpu']['devices'], [{'index': 0, 'total_mib': 8192, 'available_mib': 4096}])
        run.assert_called_once_with('/usr/bin/nvidia-smi')

    def test_linux_lookup_rejects_untrusted_file_and_never_uses_path(self):
        info = type('Info', (), {'st_mode': stat.S_IFREG | 0o777, 'st_uid': 0})()
        with patch.object(lr.sys, 'platform', 'linux'), patch.object(lr.Path, 'lstat', return_value=info), self.assertRaisesRegex(lr._Unavailable, 'gpu_tool_untrusted'):
            lr._nvidia_path()

    def test_real_subprocess_reader_enforces_output_bound(self):
        # This is a fixed synthetic Python child, not an actual NVIDIA probe.
        with patch.object(lr, '_GPU_ARGS', ('-I', '-c', 'import sys; sys.stdout.buffer.write(b"x" * 1000000); sys.stdout.flush()')):
            with self.assertRaisesRegex(lr._Unavailable, 'gpu_output_too_large'):
                lr._run_nvidia_query(sys.executable)

    def test_real_subprocess_timeout_and_stderr_discard(self):
        with patch.object(lr, '_GPU_ARGS', ('-I', '-c', 'import time; time.sleep(20)')), patch.object(lr, '_GPU_TIMEOUT', 0.05):
            with self.assertRaisesRegex(lr._Unavailable, 'gpu_query_timeout'):
                lr._run_nvidia_query(sys.executable)
        with patch.object(lr, '_GPU_ARGS', ('-I', '-c', 'import sys; print("PRIVATE", file=sys.stderr); sys.exit(7)')):
            with self.assertRaisesRegex(lr._Unavailable, '^gpu_query_failed$'):
                lr._run_nvidia_query(sys.executable)

    def test_fixed_subprocess_arguments_and_minimal_environment(self):
        process = type('Process', (), {'stdout': io.BytesIO(b'0, 1, 0, Disabled\n'), 'returncode': 0,
                                      'wait': lambda *args, **kwargs: 0})()
        with patch.object(lr.sys, 'platform', 'linux'), patch.object(lr, '_pipe_reader', return_value=process.stdout.read), patch.object(lr.subprocess, 'Popen', return_value=process) as popen:
            self.assertEqual(lr._run_nvidia_query('/usr/bin/nvidia-smi'), b'0, 1, 0, Disabled\n')
        args, options = popen.call_args
        self.assertEqual(args[0], ['/usr/bin/nvidia-smi', '--query-gpu=index,memory.total,memory.free,mig.mode.current', '--format=csv,noheader,nounits'])
        self.assertIs(options['shell'], False)
        self.assertEqual(options['stderr'], subprocess.DEVNULL)
        self.assertEqual(options['env'], {'LC_ALL': 'C', 'LANG': 'C'})
        self.assertIs(options['start_new_session'], True)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'POSIX inherited pipe regression')
    def test_inherited_pipe_has_no_reader_thread_or_open_descriptor_leak(self):
        # A synthetic grandchild inherits stdout while its parent exits. The
        # probe timeout owns and kills this test process group, not a service.
        program = ('import os,time; pid=os.fork(); '
                   'time.sleep(20) if pid == 0 else os._exit(0)')
        before_threads = {thread.ident for thread in threading.enumerate()}
        before_fds = len(list(Path('/proc/self/fd').iterdir()))
        with patch.object(lr, '_GPU_ARGS', ('-I', '-c', program)), patch.object(lr, '_GPU_TIMEOUT', 0.1):
            with self.assertRaisesRegex(lr._Unavailable, 'gpu_query_timeout'):
                lr._run_nvidia_query(sys.executable)
        self.assertEqual({thread.ident for thread in threading.enumerate()}, before_threads)
        self.assertEqual(len(list(Path('/proc/self/fd').iterdir())), before_fds)

    def test_windows_nonblocking_pipe_statuses_with_synthetic_native_functions(self):
        class Function:
            def __init__(self, callback):
                self.callback = callback
            def __call__(self, *args):
                return self.callback(*args)
        kernel = type('Kernel', (), {})()
        outcomes = iter(('data', 'empty', 'closed', 'invalid'))
        def set_mode(handle, mode, count, timeout):
            self.assertEqual((handle, mode._obj.value, count, timeout), (42, 1, None, None))
            return 1
        def read(handle, buffer, size, count, overlapped):
            self.assertEqual(handle, 42)
            self.assertIsNone(overlapped)
            outcome = next(outcomes)
            if outcome == 'data':
                buffer[0] = b'x'
                count._obj.value = 1
                return 1
            return 0
        kernel.SetNamedPipeHandleState = Function(set_mode)
        kernel.ReadFile = Function(read)
        stream = type('Stream', (), {'fileno': lambda self: 7})()
        runtime = type('Runtime', (), {'get_osfhandle': lambda fd: 42})
        with patch.object(lr.sys, 'platform', 'win32'), patch.dict(sys.modules, {'msvcrt': runtime}), patch.object(lr, '_kernel32', return_value=kernel), patch.object(lr.ctypes, 'get_last_error', side_effect=(232, 109, 5), create=True):
            read = lr._pipe_reader(stream)
            self.assertEqual(read(16), b'x')
            self.assertIsNone(read(16))
            self.assertEqual(read(16), b'')
            with self.assertRaisesRegex(lr._Unavailable, 'gpu_query_failed'):
                read(16)


class ResourceBudgetTests(unittest.TestCase):
    def evaluate(self, value=None, ram=1024, vram=0, **kwargs):
        return lr.evaluate_resource_budget({'ram_mib': ram, 'vram_mib': vram}, observation() if value is None else value,
                                           now_utc=kwargs.pop('now_utc', NOW), **kwargs)

    def test_full_requirement_plus_reserve_boundary(self):
        for available, expected in ((1535, 'insufficient'), (1536, 'sufficient'), (1537, 'sufficient')):
            with self.subTest(available=available):
                result = self.evaluate(observation(ram=available))
                self.assertEqual(result['status'], expected)
                self.assertEqual(result['ram']['needed_mib'], 1536)
                self.assertEqual(result['vram']['status'], 'not_required')
                self.assertFalse(result['resources_reserved'])
                self.assertFalse(result['fit_verified'])
                self.assertEqual(result['requirement_source'], 'caller_declared')

    def test_positive_gpu_needs_exactly_one_device_and_full_reserve(self):
        for free, status in ((1279, 'insufficient'), (1280, 'sufficient')):
            result = self.evaluate(observation(gpu=[{'index': 0, 'total_mib': 8192, 'available_mib': free}]), vram=1024)
            self.assertEqual(result['status'], status)
        two = [{'index': i, 'total_mib': 8192, 'available_mib': 8192} for i in (0, 1)]
        result = self.evaluate(observation(gpu=two), vram=1024)
        self.assertEqual((result['status'], result['reasons']), ('unknown', ['gpu_not_single_device']))
        self.assertIsNone(result['vram']['available_mib'])

    def test_gpu_zero_requirement_ignores_unknown_but_validates_schema(self):
        value = observation()
        value['gpu'] = {'status': 'unknown', 'devices': [], 'source': 'nvidia_smi', 'reason': 'gpu_tool_unavailable'}
        self.assertEqual(self.evaluate(value)['status'], 'sufficient')
        value['gpu']['devices'] = [{'uuid': 'PRIVATE'}]
        self.assertEqual(self.evaluate(value)['reasons'], ['invalid_observation'])

    def test_unknown_ram_and_gpu_never_become_zero(self):
        value = observation()
        value['ram'].update(status='unknown', total_mib=None, available_mib=None, reason='platform_unsupported')
        result = self.evaluate(value, vram=1)
        self.assertEqual(result['status'], 'unknown')
        self.assertEqual(result['reasons'], ['ram_unknown', 'gpu_not_requested'])
        self.assertIsNone(result['ram']['available_mib'])

    def test_known_insufficiency_denies_even_with_other_resource_unknown(self):
        result = self.evaluate(observation(ram=1), vram=1)
        self.assertEqual(result['status'], 'insufficient')
        self.assertEqual(result['reasons'], ['ram_insufficient', 'gpu_not_requested'])

    def test_stale_and_future_boundaries(self):
        for stamp, expected in (
            ('2026-12-20T11:59:50Z', 'sufficient'),
            ('2026-12-20T11:59:49.999999Z', 'stale_observation'),
            ('2026-12-20T12:00:01Z', 'sufficient'),
            ('2026-12-20T12:00:01.000001Z', 'future_observation'),
        ):
            with self.subTest(stamp=stamp):
                value = observation()
                value['observed_at'] = stamp
                result = self.evaluate(value)
                if expected == 'sufficient':
                    self.assertEqual(result['status'], expected)
                else:
                    self.assertEqual((result['status'], result['reasons']), ('unknown', [expected]))
                    self.assertIsNone(result['ram']['available_mib'])
        self.assertEqual(self.evaluate(now_utc='2026-12-20T15:00:00+03:00')['status'], 'sufficient')

    def test_full_observation_schema_is_validated(self):
        mutations = [
            lambda x: x.update(schema_version=True),
            lambda x: x.update(network_used=0),
            lambda x: x.update(resources_reserved=True),
            lambda x: x.update(extra='PRIVATE'),
            lambda x: x.update(observed_at='2026-12-20T12:00:00'),
            lambda x: x.update(observed_at='2026-12-20T15:00:00+03:00'),
            lambda x: x.update(observed_at='2026-12-20T12:00:00+00:60'),
            lambda x: x['ram'].update(available_mib=True),
            lambda x: x['ram'].update(available_mib=8193),
            lambda x: x['ram'].update(total_mib=10_000_001),
            lambda x: x['ram'].update(available_mib=1.5),
            lambda x: x['ram'].update(reason='unexpected'),
            lambda x: x['ram'].update(source='/private/path'),
            lambda x: x['ram'].update(scope='x' * 65),
            lambda x: x['ram'].update(status='unknown', reason='missing'),
            lambda x: x['gpu'].update(status='ok'),
            lambda x: x['gpu'].update(reason='unexpected'),
            lambda x: x['gpu'].update(devices=[{'index': 0, 'total_mib': 8192, 'available_mib': 1024}]),
            lambda x: x.pop('ram'),
        ]
        for index, mutate in enumerate(mutations):
            with self.subTest(case=index):
                value = observation()
                mutate(value)
                result = self.evaluate(value)
                self.assertEqual((result['status'], result['reasons']), ('unknown', ['invalid_observation']))
        for device in ({'index': True, 'total_mib': 1, 'available_mib': 0},
                       {'index': 1024, 'total_mib': 1, 'available_mib': 0},
                       {'index': 0, 'total_mib': 1, 'available_mib': 2},
                       {'index': 0, 'total_mib': 1, 'available_mib': 0, 'uuid': 'PRIVATE'}):
            self.assertEqual(self.evaluate(observation(gpu=[device]))['reasons'], ['invalid_observation'])
        duplicate = {'index': 0, 'total_mib': 1, 'available_mib': 0}
        self.assertEqual(self.evaluate(observation(gpu=[duplicate, duplicate]))['reasons'], ['invalid_observation'])

    def test_invalid_caller_arguments_raise_without_any_io(self):
        with patch.object(lr, 'observe_local_resources', side_effect=AssertionError('not pure')):
            for value in (True, -1, 10_000_001, 1.0, None, '1'):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    self.evaluate(ram=value)
            for fields in ({}, {'ram_mib': 0}, {'ram_mib': 0, 'vram_mib': 0, 'extra': 1}):
                with self.assertRaises(ValueError):
                    lr.evaluate_resource_budget(fields, observation(), now_utc=NOW)
            for kwargs in ({'ram_reserve_mib': True}, {'vram_reserve_mib': -1}, {'max_age_seconds': True},
                           {'max_age_seconds': 3601}, {'now_utc': '2026-12-20T12:00:00'},
                           {'now_utc': datetime.now(timezone.utc)}, {'now_utc': '2026-12-20T12:00:00+00:60'}):
                with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                    self.evaluate(**kwargs)

    def test_no_input_mutation_or_observer_call(self):
        value, requirements = observation(), {'ram_mib': 1024, 'vram_mib': 0}
        before = copy.deepcopy((value, requirements))
        with patch.object(lr, 'observe_local_resources', side_effect=AssertionError('not pure')):
            first = lr.evaluate_resource_budget(requirements, value, now_utc=NOW)
            second = lr.evaluate_resource_budget(requirements, value, now_utc=NOW)
        self.assertEqual(first, second)
        self.assertEqual((value, requirements), before)

    def test_integer_maximum_and_sum_do_not_overflow_or_skip_reserves(self):
        value = observation(ram=10_000_000)
        value['ram']['total_mib'] = 10_000_000
        self.assertEqual(self.evaluate(value, ram=10_000_000, ram_reserve_mib=0)['status'], 'sufficient')
        result = self.evaluate(value, ram=10_000_000, ram_reserve_mib=10_000_000)
        self.assertEqual(result['ram']['needed_mib'], 20_000_000)
        self.assertEqual(result['status'], 'insufficient')


class ResourceCliTests(unittest.TestCase):
    def test_cli_default_and_gpu_flag(self):
        for args, gpu in (([], False), (['--gpu'], True)):
            with patch.object(lr, 'observe_local_resources', return_value=observation()) as collect, patch('sys.stdout', new_callable=io.StringIO) as stdout:
                self.assertEqual(lr.main(args), 0)
                self.assertEqual(json.loads(stdout.getvalue()), observation())
                collect.assert_called_once_with(include_gpu=gpu)


if __name__ == '__main__':
    unittest.main()
