"""Read-only inspection contracts against a synthetic loopback HTTP provider.

No Ollama installation, model execution or hardware measurement is exercised.
"""
import copy
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from tools import local_inference as li
from tools import sdk

ROOT = Path(__file__).resolve().parents[1]
NAME = 'inspect-demo:latest'
DIGEST = 'd' * 64


def local_job():
    return {
        'models': [{'id': 'inspection-model', 'location': 'local', 'availability': 'available',
            'capabilities': ['text'], 'context_tokens': 8192, 'max_output_tokens': 1024,
            'ram_mib': 2048, 'vram_mib': 0, 'input_microusd_per_million': 0,
            'output_microusd_per_million': 0, 'priority': 0}],
        'request': {'capabilities': ['text'], 'input_tokens': 256, 'max_output_tokens': 32,
            'available_ram_mib': 4096, 'available_vram_mib': 0, 'max_cost_microusd': 0,
            'allow_remote': False, 'allow_paid': False, 'policy': 'local_first'},
        'bindings': [{'id': 'inspection-model', 'name': NAME, 'digest': DIGEST}],
        'prompt': 'Приватный тестовый запрос: inspect-only.',
        'context_tokens': 1024,
    }


def loaded_model(**changes):
    value = {'name': NAME, 'model': NAME, 'digest': DIGEST,
             'context_length': 1024, 'size': 8192, 'size_vram': 0}
    value.update(changes)
    return value


class MetadataServer:
    """Fixed local fake provider; requests are retained for independent assertions."""
    def __init__(self):
        self.calls = []
        self.responses = {
            '/api/tags': {'models': [{'name': NAME, 'model': NAME, 'digest': DIGEST, 'size': 4096}]},
            '/api/show': {'details': {'format': 'gguf'}, 'capabilities': ['completion'],
                'model_info': {'general.architecture': 'demo', 'demo.context_length': 8192}},
            '/api/ps': {'models': [loaded_model()]},
        }
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def dispatch(self):
                raw = self.rfile.read(int(self.headers.get('Content-Length', '0')))
                owner.calls.append((self.command, self.path, json.loads(raw) if raw else None))
                response = owner.responses.get(self.path, {'error': 'unexpected endpoint'})
                encoded = json.dumps(response, ensure_ascii=False).encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(encoded)))
                self.end_headers()
                try:
                    self.wfile.write(encoded)
                except OSError:
                    pass

            do_GET = do_POST = dispatch

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever,
            kwargs={'poll_interval': 0.01}, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(2)

    def inspect(self, value=None):
        return li.inspect_local(local_job() if value is None else value,
            confirm_local_only=True, port=self.server.server_port, timeout=3)


class LocalInspectionTests(unittest.TestCase):
    def test_exact_metadata_transport_never_sends_prompt(self):
        original = local_job()
        before = copy.deepcopy(original)
        with MetadataServer() as server:
            result = server.inspect(original)
            self.assertEqual(server.calls, [
                ('GET', '/api/tags', None),
                ('POST', '/api/show', {'model': NAME, 'verbose': False}),
                ('GET', '/api/ps', None),
            ])
            self.assertNotIn(original['prompt'], json.dumps(server.calls, ensure_ascii=False))
        self.assertEqual(original, before)
        self.assertEqual(result['status'], 'inspected')
        self.assertEqual(result['observation'], {
            'installed_size_bytes': 4096, 'architecture_context_tokens': 8192,
            'loaded': True, 'loaded_context_tokens': 1024,
            'loaded_size_bytes': 8192, 'loaded_vram_bytes': 0,
        })
        self.assertNotIn(original['prompt'], json.dumps(result, ensure_ascii=False))
        self.assertIs(result['network_used'], True)
        self.assertIs(result['model_executed'], False)
        self.assertIs(result['memory_verified'], False)
        self.assertIs(result['server_local_only_verified'], False)
        self.assertIs(result['server_local_only_attested'], True)
        self.assertIsNotNone(datetime.fromisoformat(result['observed_at'].replace('Z', '+00:00')).tzinfo)

    def test_unloaded_model_is_an_observation_not_generation(self):
        with MetadataServer() as server:
            server.responses['/api/ps']['models'] = [loaded_model(name='other:latest', model='other:latest')]
            result = server.inspect()
            self.assertEqual(len(server.calls), 3)
        observation = result['observation']
        self.assertIs(observation['loaded'], False)
        for field in ('loaded_context_tokens', 'loaded_size_bytes', 'loaded_vram_bytes'):
            self.assertIsNone(observation[field])
        self.assertEqual(result['status'], 'inspected')

    def test_missing_measurements_are_unknown_not_zero(self):
        with MetadataServer() as server:
            server.responses['/api/ps']['models'] = [{'name': NAME, 'model': NAME, 'digest': DIGEST}]
            result = server.inspect()
        self.assertIs(result['observation']['loaded'], True)
        for field in ('loaded_context_tokens', 'loaded_size_bytes', 'loaded_vram_bytes'):
            self.assertIsNone(result['observation'][field])

    def test_reported_zero_and_smaller_loaded_context_are_preserved(self):
        with MetadataServer() as server:
            server.responses['/api/ps']['models'] = [loaded_model(context_length=256, size=0, size_vram=0)]
            result = server.inspect()
        self.assertEqual(result['status'], 'inspected')
        self.assertEqual(result['observation']['loaded_context_tokens'], 256)
        self.assertEqual(result['observation']['loaded_size_bytes'], 0)
        self.assertEqual(result['observation']['loaded_vram_bytes'], 0)
        self.assertIs(result['memory_verified'], False)

    def test_invalid_loaded_measurements_fail_without_generate(self):
        for field, values in (
            ('size', (None, True, -1, 1.5, '100', 2**63)),
            ('size_vram', (None, False, -1, 1.5, '0', 2**63)),
            ('context_length', (None, True, 0, -1, 1.5, '1024', 10_000_001)),
        ):
            for value in values:
                with self.subTest(field=field, value=value), MetadataServer() as server:
                    server.responses['/api/ps']['models'] = [loaded_model(**{field: value})]
                    with self.assertRaises(li.LocalInferenceError):
                        server.inspect()
                    self.assertEqual([path for _, path, _ in server.calls], ['/api/tags', '/api/show', '/api/ps'])

    def test_mismatched_duplicate_or_remote_loaded_model_is_rejected(self):
        cases = [
            [loaded_model(), loaded_model()],
            [loaded_model(digest='e' * 64)],
            [loaded_model(model='different:latest')],
            [loaded_model(remote_host='untrusted.invalid')],
            [loaded_model(remote_model='cloud-model')],
            [loaded_model(cloud=True)],
            [loaded_model(remote=True)],
        ]
        for models in cases:
            with self.subTest(models=models), MetadataServer() as server:
                server.responses['/api/ps']['models'] = models
                with self.assertRaises(li.LocalInferenceError):
                    server.inspect()
                self.assertEqual(len(server.calls), 3)

    def test_invalid_or_oversized_process_list_is_rejected(self):
        for models in (None, {}, 'invalid', [loaded_model()] * 1001):
            with self.subTest(kind=type(models).__name__), MetadataServer() as server:
                server.responses['/api/ps']['models'] = models
                with self.assertRaises(li.LocalInferenceError):
                    server.inspect()
                self.assertEqual(len(server.calls), 3)

    def test_unsupported_extra_metadata_is_not_echoed_or_executed(self):
        marker = 'untrusted-provider-payload'
        with MetadataServer() as server:
            server.responses['/api/ps']['provider_note'] = marker
            server.responses['/api/ps']['models'][0]['unrecognized_instruction'] = marker
            server.responses['/api/show']['template'] = marker
            result = server.inspect()
        self.assertNotIn(marker, json.dumps(result))
        self.assertNotIn('server_reported_completion', result)
        self.assertIs(result['model_executed'], False)

    def test_confirmation_and_parameters_fail_before_network(self):
        cases = ({}, {'confirm_local_only': 1}, {'confirm_local_only': True, 'port': True},
            {'confirm_local_only': True, 'port': 0}, {'confirm_local_only': True, 'port': 65536},
            {'confirm_local_only': True, 'timeout': 0}, {'confirm_local_only': True, 'timeout': 121})
        with patch.object(li, '_json_request', side_effect=AssertionError('unexpected network')):
            for parameters in cases:
                with self.subTest(parameters=parameters), self.assertRaises(ValueError):
                    li.inspect_local(local_job(), **parameters)

    def test_blocked_policy_never_contacts_server(self):
        value = local_job()
        value['request']['available_ram_mib'] = 1
        with patch.object(li, '_json_request', side_effect=AssertionError('unexpected network')):
            result = sdk.inspect_local(value, confirm_local_only=True)
        self.assertEqual(result['status'], 'blocked')
        self.assertIs(result['network_used'], False)
        self.assertIs(result['model_executed'], False)

    def test_preflight_failure_stops_before_process_observation(self):
        for endpoint, mutation in (
            ('/api/tags', {'models': [loaded_model(digest='b' * 64)]}),
            ('/api/show', {'details': {'format': 'remote'}}),
        ):
            with self.subTest(endpoint=endpoint), MetadataServer() as server:
                server.responses[endpoint].update(mutation)
                with self.assertRaises(li.LocalInferenceError):
                    server.inspect()
                self.assertNotIn('/api/ps', [path for _, path, _ in server.calls])

    def test_cli_inspection_and_mutually_exclusive_modes(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'local-job.json'
            source.write_text(json.dumps(local_job()), encoding='utf-8')
            command = [sys.executable, str(ROOT / 'tools/local_inference.py'), str(source)]
            with MetadataServer() as server:
                transport = ['--port', str(server.server.server_port)]
                for flags in (['--inspect'], ['--confirm-local-only'], ['--inspect', '--execute', '--confirm-local-only']):
                    completed = subprocess.run(command + transport + flags, capture_output=True, timeout=10)
                    self.assertEqual(completed.returncode, 2, completed.stdout)
                self.assertEqual(server.calls, [])
                completed = subprocess.run(command + transport + ['--inspect', '--confirm-local-only'],
                    capture_output=True, check=True, timeout=10)
                result = json.loads(completed.stdout)
                self.assertEqual(result['status'], 'inspected')
                self.assertEqual(len(server.calls), 3)
                self.assertNotIn('/api/generate', [path for _, path, _ in server.calls])


if __name__ == '__main__':
    unittest.main()
