"""Resource admission and durable reporting across the real HTTP adapter boundary.

HTTP responses and resource measurements are fixtures, not a real model trial.
"""
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import local_inference as li
from tools import run_receipt
from tests.test_local_inference import Server, job

ROOT = Path(__file__).resolve().parents[1]


def observation(available=2048, *, gpu=None):
    return {'schema_version': 1,
        'observed_at': datetime.now(timezone.utc).isoformat(),
        'ram': {'status': 'ok', 'total_mib': 8192, 'available_mib': available,
                'source': 'test_fixture', 'scope': 'client_process_environment', 'reason': None},
        'gpu': {'status': 'not_requested' if gpu is None else 'ok',
                'devices': [] if gpu is None else gpu, 'source': 'test_fixture', 'reason': None},
        'network_used': False, 'resources_reserved': False}


class ExecutionResourceTests(unittest.TestCase):
    def test_default_does_not_probe_and_guard_type_is_strict(self):
        with Server() as server, patch.object(li, 'observe_local_resources', side_effect=AssertionError('probe')):
            server.run()
            for value in (None, 0, 1, 'true', [], {}):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    li.generate_local(job(), confirm_local_only=True,
                                      port=server.server.server_port, require_resources=value)
            self.assertEqual(len(server.calls), 3)

    def test_preflight_failure_and_policy_block_do_not_probe(self):
        with Server() as server, patch.object(li, 'observe_local_resources', side_effect=AssertionError('probe')):
            server.status['/api/tags'] = 503
            with self.assertRaises(li.LocalInferenceError):
                li.generate_local(job(), confirm_local_only=True,
                                  port=server.server.server_port, require_resources=True)
            blocked = job(); blocked['bindings'] = []
            result = li.generate_local(blocked, confirm_local_only=True,
                                       port=server.server.server_port, require_resources=True)
            self.assertEqual(result['status'], 'blocked')
            self.assertEqual(len(server.calls), 1)

    def test_fresh_guard_runs_after_metadata_before_prompt(self):
        with Server() as server:
            def probe(*, include_gpu):
                self.assertFalse(include_gpu)
                self.assertEqual([path for _, path, _ in server.calls], ['/api/tags', '/api/show'])
                return observation()
            with patch.object(li, 'observe_local_resources', side_effect=probe):
                result = li.generate_local(job(), confirm_local_only=True,
                                          port=server.server.server_port, require_resources=True)
        self.assertEqual(result['status'], 'completed')
        self.assertEqual(result['resource_guard']['status'], 'sufficient')
        self.assertFalse(result['resource_guard']['fit_verified'])
        self.assertFalse(result['memory_verified'])
        self.assertEqual([path for _, path, _ in server.calls], ['/api/tags', '/api/show', '/api/generate'])

    def test_insufficient_or_unknown_observation_never_sends_prompt(self):
        samples = [observation(700), dict(observation(), observed_at='2000-01-01T00:00:00Z'), {}]
        for sample in samples:
            with self.subTest(sample=sample), Server() as server, patch.object(li, 'observe_local_resources', return_value=sample):
                result = li.generate_local(job(), confirm_local_only=True,
                                          port=server.server.server_port, require_resources=True)
                self.assertEqual(result['status'], 'blocked')
                self.assertTrue(result['network_used'])
                self.assertFalse(result['model_executed'])
                self.assertFalse(result['generation_may_have_started'])
                self.assertEqual([path for _, path, _ in server.calls], ['/api/tags', '/api/show'])
                self.assertNotIn(job()['prompt'], json.dumps(server.calls, ensure_ascii=False))

    def test_positive_vram_uses_one_device_and_never_aggregates(self):
        payload = job(); payload['models'][0]['vram_mib'] = 512
        payload['request']['available_vram_mib'] = 2048
        cases = [(None, 'blocked'), ([{'index': 0, 'total_mib': 4096, 'available_mib': 2048}], 'completed'),
                 ([{'index': 0, 'total_mib': 4096, 'available_mib': 500}], 'blocked'),
                 ([{'index': i, 'total_mib': 4096, 'available_mib': 2048} for i in (0, 1)], 'blocked')]
        for devices, expected in cases:
            with self.subTest(devices=devices), Server() as server, patch.object(li, 'observe_local_resources', return_value=observation(gpu=devices)) as probe:
                result = li.generate_local(payload, confirm_local_only=True,
                                          port=server.server.server_port, require_resources=True)
                self.assertEqual(result['status'], expected)
                probe.assert_called_once_with(include_gpu=True)
                self.assertEqual(sum(path == '/api/generate' for _, path, _ in server.calls), int(expected == 'completed'))

    def test_guard_requirements_use_private_snapshot(self):
        original = job()
        with Server() as server:
            replies = copy.deepcopy(server.responses)
        paths = []
        def transport(port, path, body, timeout):
            paths.append(path)
            if path == '/api/tags':
                original['models'][0]['ram_mib'] = 0
            return replies[path]
        with patch.object(li, '_json_request', side_effect=transport), patch.object(li, 'observe_local_resources', return_value=observation(700)):
            result = li.generate_local(original, confirm_local_only=True, require_resources=True)
        self.assertEqual(result['status'], 'blocked')
        self.assertEqual(result['resource_guard']['ram']['required_mib'], 512)
        self.assertNotIn('/api/generate', paths)

    def test_guarded_inspection_retains_metadata_without_generation(self):
        with Server() as server, patch.object(li, 'observe_local_resources', return_value=observation(700)):
            server.responses['/api/ps'] = {'models': []}
            result = li.inspect_local(job(), confirm_local_only=True,
                                     port=server.server.server_port, require_resources=True)
        self.assertEqual(result['status'], 'blocked')
        self.assertFalse(result['observation']['loaded'])
        self.assertEqual(len(server.calls), 3)
        self.assertFalse(any(path == '/api/generate' for _, path, _ in server.calls))

    def test_collector_failure_is_before_generation(self):
        with Server() as server, patch.object(li, 'observe_local_resources', side_effect=OSError('private path')):
            with self.assertRaises(li.LocalInferenceError) as caught:
                li.generate_local(job(), confirm_local_only=True,
                                  port=server.server.server_port, require_resources=True)
        self.assertEqual(caught.exception.stage, 'resources')
        self.assertFalse(caught.exception.generation_may_have_started)
        self.assertNotIn('private path', str(caught.exception))
        self.assertEqual(len(server.calls), 2)


class ExecutionReceiptTests(unittest.TestCase):
    def command(self, source, *extra):
        return [sys.executable, str(ROOT / 'tools/local_inference.py'), str(source), *extra]

    def test_cli_preview_receipt_and_invalid_options(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'job.json'; source.write_text(json.dumps(job()), encoding='utf-8')
            report = Path(directory) / 'preview.jsonl'
            result = subprocess.run(self.command(source, '--report', str(report)), capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['status'], 'ready')
            self.assertNotIn(job()['prompt'], report.read_text(encoding='utf-8'))
            bad = Path(directory) / 'invalid.jsonl'
            for flags in (['--require-resources'], ['--execute'], ['--inspect', '--port', '0', '--confirm-local-only']):
                result = subprocess.run(self.command(source, *flags, '--report', str(bad)), capture_output=True, timeout=10)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(bad.exists())

    def test_existing_receipt_prevents_all_http(self):
        with tempfile.TemporaryDirectory() as directory, Server() as server:
            source = Path(directory) / 'job.json'; source.write_text(json.dumps(job()), encoding='utf-8')
            report = Path(directory) / 'run.jsonl'; report.write_bytes(b'preserve this')
            result = subprocess.run(self.command(source, '--execute', '--confirm-local-only',
                '--port', str(server.server.server_port), '--report', str(report)), capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(server.calls, [])
            self.assertEqual(report.read_bytes(), b'preserve this')
            self.assertFalse(json.loads(result.stderr)['generation_may_have_started'])

    def test_prepared_and_started_sync_failures_prevent_http(self):
        for fail_at in (1, 2):
            with self.subTest(fail_at=fail_at), tempfile.TemporaryDirectory() as directory, Server() as server:
                calls = []
                original = run_receipt.os.fsync
                def sync(fd):
                    calls.append(fd)
                    if len(calls) == fail_at:
                        raise OSError('synthetic disk failure')
                    return original(fd)
                with patch.object(run_receipt.os, 'fsync', side_effect=sync), self.assertRaises(li.LocalInferenceError) as caught:
                    li._recorded_operation(server.run, job(), 'execute', Path(directory) / 'run.jsonl')
                self.assertEqual(caught.exception.stage, 'receipt')
                self.assertFalse(caught.exception.generation_may_have_started)
                self.assertEqual(server.calls, [])

    def test_terminal_sync_failure_does_not_retry_or_claim_unsent(self):
        with tempfile.TemporaryDirectory() as directory, Server() as server:
            calls = []
            original = run_receipt.os.fsync
            def sync(fd):
                calls.append(fd)
                if len(calls) == 3:
                    raise OSError('synthetic disk failure')
                return original(fd)
            with patch.object(run_receipt.os, 'fsync', side_effect=sync), self.assertRaises(li.LocalInferenceError) as caught:
                li._recorded_operation(server.run, job(), 'execute', Path(directory) / 'run.jsonl')
            self.assertEqual(caught.exception.stage, 'receipt')
            self.assertTrue(caught.exception.generation_may_have_started)
            self.assertEqual(sum(path == '/api/generate' for _, path, _ in server.calls), 1)

    def test_blocked_and_failed_receipts_never_store_text(self):
        for failure in ('resources', 'preflight', 'postflight'):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as directory, Server() as server:
                report = Path(directory) / 'run.jsonl'
                if failure == 'preflight':
                    server.status['/api/tags'] = 503
                if failure == 'postflight':
                    server.responses['/api/generate']['done'] = False
                def operation():
                    return li.generate_local(job(), confirm_local_only=True,
                        port=server.server.server_port, require_resources=(failure == 'resources'))
                with patch.object(li, 'observe_local_resources', return_value=observation(700)):
                    if failure == 'resources':
                        self.assertEqual(li._recorded_operation(operation, job(), 'execute', report)['status'], 'blocked')
                    else:
                        with self.assertRaises(li.LocalInferenceError):
                            li._recorded_operation(operation, job(), 'execute', report)
                text = report.read_text(encoding='utf-8')
                self.assertNotIn(job()['prompt'], text)
                self.assertNotIn('Тест OK', text)
                summary = run_receipt.summarize_run_receipt(report)
                self.assertIs(summary['generation_may_have_started'], failure == 'postflight')

    def test_fail_record_write_preserves_known_preflight_uncertainty(self):
        with tempfile.TemporaryDirectory() as directory, Server() as server:
            server.status['/api/tags'] = 503
            with patch.object(run_receipt.RunReceipt, 'fail', side_effect=OSError('disk failure')):
                with self.assertRaises(li.LocalInferenceError) as caught:
                    li._recorded_operation(server.run, job(), 'execute', Path(directory) / 'run.jsonl')
            self.assertEqual(caught.exception.stage, 'receipt')
            self.assertFalse(caught.exception.generation_may_have_started)
            self.assertEqual(len(server.calls), 1)


if __name__ == '__main__':
    unittest.main()
