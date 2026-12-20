"""MCP boundary regressions, independent of optional external client packages."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import mcp_local


def request(identifier, method, params=None):
    message = {'jsonrpc': '2.0', 'id': identifier, 'method': method}
    if params is not None:
        message['params'] = params
    return message


def initialize(version='2025-11-25'):
    return request(1, 'initialize', {
        'protocolVersion': version, 'capabilities': {},
        'clientInfo': {'name': 'boundary-tests', 'version': '1'},
    })


def ready():
    server = mcp_local.Server()
    server.handle(initialize())
    server.handle({'jsonrpc': '2.0', 'method': 'notifications/initialized'})
    return server


def call(name, arguments):
    return request(2, 'tools/call', {'name': name, 'arguments': arguments})


def fixture_calls():
    return {
        'suggest_skills': {'query': 'code-review'},
        'plan_tasks': {'tasks': [{'id': 'a', 'title': 'Review'}]},
        'optimize_context': {'blocks': [{'id': 'a', 'text': 'Small context'}], 'budget': 100},
        'compare_answers': {'cases': [{'id': 'a', 'expected': 'yes', 'baseline': 'no', 'candidate': 'yes'}]},
        'retrieve_context': {'documents': [{'id': 'demo', 'text': 'An offline library.'}],
                             'query': 'offline', 'limit': 1, 'budget': 1000},
        'route_model': {'models': [], 'request': {
            'capabilities': ['text'], 'input_tokens': 10, 'max_output_tokens': 10,
            'available_ram_mib': None, 'available_vram_mib': None,
            'max_cost_microusd': 0, 'allow_remote': False, 'allow_paid': False,
            'policy': 'local_first',
        }},
    }


def wire(raw):
    return subprocess.run([sys.executable, str(ROOT / 'tools/mcp_local.py')],
                          input=raw, capture_output=True, timeout=15)


def packet(message, newline=b'\n'):
    return json.dumps(message, ensure_ascii=False).encode('utf-8') + newline


class MCPProtocolTests(unittest.TestCase):
    def test_negotiates_supported_versions_and_explicit_fallback(self):
        for requested, expected in [('2025-06-18', '2025-06-18'),
                                    ('2025-11-25', '2025-11-25'),
                                    ('2099-01-01', '2025-11-25')]:
            with self.subTest(version=requested):
                result = mcp_local.Server().handle(initialize(requested))['result']
                self.assertEqual(result['protocolVersion'], expected)
                self.assertEqual(result['capabilities'], {'tools': {'listChanged': False}})
                self.assertEqual(result['serverInfo']['version'],
                                 (ROOT / 'VERSION').read_text(encoding='utf-8').strip())

    def test_operations_require_initialized_notification_and_ping_does_not(self):
        server = mcp_local.Server()
        self.assertEqual(server.handle(request(0, 'ping'))['result'], {})
        self.assertEqual(server.handle(request(2, 'tools/list'))['error']['code'], -32002)
        server.handle(initialize())
        self.assertEqual(server.handle(request(2, 'tools/list'))['error']['code'], -32002)
        server.handle({'jsonrpc': '2.0', 'method': 'notifications/initialized', 'params': []})
        self.assertEqual(server.state, 'initialized')
        server.handle({'jsonrpc': '2.0', 'method': 'notifications/initialized'})
        self.assertEqual(len(server.handle(request(2, 'tools/list'))['result']['tools']), 6)
        self.assertEqual(server.handle(initialize())['error']['code'], -32602)
        self.assertEqual(server.state, 'ready')

    def test_invalid_initialization_keeps_new_state(self):
        invalid = [{}, {'name': 'test'}, {'version': '1'},
                   {'name': None, 'version': '1'}, {'name': 'test', 'version': False},
                   {'name': ' ', 'version': '1'}]
        for client in invalid:
            with self.subTest(client=client):
                server = mcp_local.Server()
                message = initialize()
                message['params']['clientInfo'] = client
                self.assertEqual(server.handle(message)['error']['code'], -32602)
                self.assertEqual(server.state, 'new')
                self.assertIn('result', server.handle(initialize()))
        for key, value in [('capabilities', []), ('protocolVersion', ''),
                           ('protocolVersion', 2025)]:
            server = mcp_local.Server()
            message = initialize()
            message['params'][key] = value
            self.assertEqual(server.handle(message)['error']['code'], -32602)
            self.assertEqual(server.state, 'new')

    def test_failed_version_read_does_not_advance_handshake(self):
        server = mcp_local.Server()
        with patch.object(Path, 'read_text', side_effect=OSError('PRIVATE_MARKER')):
            result = server.handle(initialize())
        self.assertEqual(result['error'], {'code': -32603, 'message': 'Internal server error'})
        self.assertEqual(server.state, 'new')
        self.assertIn('result', server.handle(initialize()))

    def test_extensible_metadata_and_progress_tokens_are_accepted(self):
        server = ready()
        for token in ['progress', 0, 0.5]:
            result = server.handle(request(2, 'tools/list', {
                '_meta': {'progressToken': token, 'vendor.example/flag': {'ratio': 0.25}},
            }))
            self.assertEqual(len(result['result']['tools']), 6)

    def test_malformed_metadata_is_protocol_error_and_recoverable(self):
        server = ready()
        for meta in [None, [], False, {'progressToken': []}, {'progressToken': None},
                     {'progressToken': False}]:
            with self.subTest(meta=meta):
                result = server.handle(request(2, 'tools/list', {'_meta': meta}))
                self.assertEqual(result['error']['code'], -32602)
        self.assertIn('result', server.handle(request(3, 'tools/list')))

    def test_all_six_successes_include_equivalent_structured_and_text_results(self):
        server = ready()
        results = {}
        for name, arguments in fixture_calls().items():
            with self.subTest(tool=name):
                result = server.handle(call(name, arguments))['result']
                self.assertFalse(result['isError'])
                self.assertIsInstance(result['structuredContent'], dict)
                self.assertEqual(result['structuredContent'], json.loads(result['content'][0]['text']))
                results[name] = result['structuredContent']
        self.assertEqual(results['plan_tasks']['ready'], ['a'])
        self.assertFalse(results['plan_tasks']['executes_tasks'])
        self.assertEqual(results['compare_answers']['wins'], 1)
        self.assertEqual(results['retrieve_context']['hits'][0]['source_id'], 'demo')
        self.assertEqual(results['route_model']['status'], 'no_eligible_model')
        self.assertFalse(results['route_model']['network_used'])

    def test_known_tool_input_errors_are_tool_results_without_input_echo(self):
        server = ready()
        cases = [call('plan_tasks', {}),
                 call('plan_tasks', {'tasks': [], 'PRIVATE_MARKER': 'private'}),
                 call('plan_tasks', {'tasks': 'PRIVATE_MARKER'}),
                 call('plan_tasks', {'tasks': [{'id': 'a', 'title': 'x', 'status': []}]}),
                 call('optimize_context', {'blocks': [{'id': 'a', 'text': 'x'}], 'budget': 0}),
                 call('suggest_skills', {'query': 12})]
        for message in cases:
            with self.subTest(message=message):
                result = server.handle(message)['result']
                self.assertTrue(result['isError'])
                self.assertNotIn('structuredContent', result)
                self.assertIn('inputSchema', result['content'][0]['text'])
                self.assertNotIn('PRIVATE_MARKER', json.dumps(result))
        self.assertFalse(server.handle(call('plan_tasks', fixture_calls()['plan_tasks']))['result']['isError'])

    def test_unknown_tool_and_malformed_call_are_protocol_errors(self):
        server = ready()
        cases = [{'name': 'PRIVATE_MARKER', 'arguments': {}}, {},
                 {'name': False}, {'name': 'plan_tasks', 'arguments': []},
                 {'name': 'plan_tasks', 'arguments': None}]
        for params in cases:
            result = server.handle(request(2, 'tools/call', params))
            self.assertEqual(result['error']['code'], -32602)
            self.assertNotIn('PRIVATE_MARKER', json.dumps(result))
        self.assertEqual(server.handle(request(3, 'unsupported/method'))['error']['code'], -32601)

    def test_task_augmentation_is_not_acknowledged_or_executed(self):
        server = ready()
        for task in [None, {}, {'ttl': 5000}]:
            message = call('plan_tasks', fixture_calls()['plan_tasks'])
            message['params']['task'] = task
            with patch.object(mcp_local, 'plan') as mocked:
                self.assertEqual(server.handle(message)['error']['code'], -32602)
                mocked.assert_not_called()

    def test_all_unsolicited_cursors_including_false_values_are_invalid(self):
        server = ready()
        for cursor in [None, False, 0, '', [], {}, 'unissued-cursor']:
            with self.subTest(cursor=cursor):
                self.assertEqual(server.handle(request(2, 'tools/list', {'cursor': cursor}))['error']['code'], -32602)
        self.assertNotIn('nextCursor', server.handle(request(3, 'tools/list'))['result'])

    def test_tool_discovery_returns_detached_definitions(self):
        server = ready()
        first = server.handle(request(2, 'tools/list'))['result']['tools']
        expected = first[0]['inputSchema']['properties']['query']['maxLength']
        first[0]['inputSchema']['properties']['query']['maxLength'] = 1
        first.pop()
        second = server.handle(request(3, 'tools/list'))['result']['tools']
        self.assertEqual(len(second), 6)
        self.assertEqual(second[0]['inputSchema']['properties']['query']['maxLength'], expected)

    def test_notifications_never_return_results_or_execute_calls(self):
        server = ready()
        for method in ['tools/call', 'ping', 'notifications/cancelled', 'unknown']:
            with patch.object(mcp_local, 'plan') as mocked:
                message = {'jsonrpc': '2.0', 'method': method,
                           'params': {'name': 'plan_tasks', 'arguments': fixture_calls()['plan_tasks']}}
                self.assertIsNone(server.handle(message))
                mocked.assert_not_called()

    def test_invalid_ids_are_not_reflected_in_error_messages(self):
        server = ready()
        for identifier in [None, True, 1.5, [], {'PRIVATE_MARKER': 1}, float('inf')]:
            result = server.handle(request(identifier, 'ping'))
            self.assertEqual(result['error']['code'], -32600)
            self.assertNotIn('id', result)
            self.assertNotIn('PRIVATE_MARKER', json.dumps(result, allow_nan=False))
        for identifier in [0, -1, '', 'request-1']:
            self.assertEqual(server.handle(request(identifier, 'ping'))['id'], identifier)

    def test_unexpected_internal_errors_are_sanitized_and_recoverable(self):
        server = ready()
        for fault in [RuntimeError('PRIVATE_MARKER'), OSError('PRIVATE_MARKER')]:
            with patch.object(mcp_local, 'plan', side_effect=fault):
                result = server.handle(call('plan_tasks', fixture_calls()['plan_tasks']))
            self.assertEqual(result['error'], {'code': -32603, 'message': 'Internal server error'})
        self.assertFalse(server.handle(call('plan_tasks', fixture_calls()['plan_tasks']))['result']['isError'])

    def test_non_object_and_nonfinite_internal_results_are_not_sent(self):
        server = ready()
        for bad in [None, [], {'score': float('nan')}, {'score': float('inf')}]:
            with patch.object(mcp_local, 'plan', return_value=bad):
                result = server.handle(call('plan_tasks', fixture_calls()['plan_tasks']))
            self.assertEqual(result['error']['code'], -32603)
            json.dumps(result, allow_nan=False)

    def test_bundled_catalog_failure_is_internal_not_user_input_error(self):
        server = ready()
        for fault in [OSError('PRIVATE_MARKER'), json.JSONDecodeError('bad catalog', 'x', 0)]:
            with patch.object(Path, 'read_text', side_effect=fault):
                result = server.handle(call('suggest_skills', {'query': 'code-review'}))
            self.assertEqual(result['error']['code'], -32603)
            self.assertNotIn('PRIVATE_MARKER', json.dumps(result))


class MCPWireTests(unittest.TestCase):
    def assert_parse_error_then_recovery(self, malformed):
        process = wire(malformed + b'\n' + packet(request(99, 'ping')))
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(process.stderr, b'')
        responses = [json.loads(line) for line in process.stdout.splitlines()]
        self.assertEqual(len(responses), 2)
        self.assertEqual(responses[0], {'jsonrpc': '2.0', 'error': {'code': -32700, 'message': 'Parse error'}})
        self.assertEqual(responses[1], {'jsonrpc': '2.0', 'id': 99, 'result': {}})

    def test_nonstandard_numbers_and_duplicate_keys_are_rejected(self):
        malformed = [b'{"jsonrpc":"2.0","method":"ping","id":NaN}',
                     b'{"jsonrpc":"2.0","method":"ping","id":Infinity}',
                     b'{"jsonrpc":"2.0","method":"ping","id":-Infinity}',
                     b'{"jsonrpc":"2.0","method":"ping","id":1e9999}',
                     b'{"jsonrpc":"2.0","method":"ping","id":1,"id":2}',
                     b'{"jsonrpc":"2.0","method":"ping","id":1,"params":{"_meta":{"x":1,"x":2}}}',
                     b'{"jsonrpc":"2.0","method":"ping","id":' + b'1' * 129 + b'}']
        for raw in malformed:
            with self.subTest(raw=raw):
                self.assert_parse_error_then_recovery(raw)

    def test_invalid_utf8_and_escaped_surrogates_are_rejected(self):
        malformed = [b'{"jsonrpc":"2.0","method":"ping","id":"\xff"}',
                     b'{"jsonrpc":"2.0","method":"ping","id":"\\ud800"}',
                     b'{"jsonrpc":"2.0","method":"ping","id":1,"params":{"\\udfff":0}}']
        for raw in malformed:
            with self.subTest(raw=raw):
                self.assert_parse_error_then_recovery(raw)

    def test_malformed_initialization_does_not_change_session_state(self):
        bad = (b'{"jsonrpc":"2.0","id":1,"method":"initialize","params":'
               b'{"protocolVersion":"2025-11-25","capabilities":{},'
               b'"clientInfo":{"name":"x","version":"1","version":"2"}}}\n')
        data = (bad + packet({'jsonrpc': '2.0', 'method': 'notifications/initialized'})
                + packet(request(2, 'tools/list')) + packet(initialize())
                + packet({'jsonrpc': '2.0', 'method': 'notifications/initialized'})
                + packet(request(3, 'tools/list')))
        process = wire(data)
        self.assertEqual(process.returncode, 0, process.stderr)
        responses = [json.loads(line) for line in process.stdout.splitlines()]
        self.assertEqual(len(responses), 4)
        self.assertEqual(responses[0]['error']['code'], -32700)
        self.assertEqual(responses[1]['error']['code'], -32002)
        self.assertEqual(len(responses[3]['result']['tools']), 6)

    def test_unterminated_frame_stops_without_dispatch(self):
        process = wire(packet(request(1, 'ping')) + packet(request(2, 'ping'))[:-1])
        self.assertEqual(process.returncode, 2)
        self.assertEqual(process.stderr, b'')
        self.assertEqual([json.loads(line) for line in process.stdout.splitlines()],
                         [{'jsonrpc': '2.0', 'id': 1, 'result': {}}])

    def test_frame_limit_includes_newline(self):
        message = packet(request(1, 'ping'))[:-1]
        raw = message + b' ' * (mcp_local.MAX_LINE - len(message) - 1) + b'\n'
        process = wire(raw)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(json.loads(process.stdout)['result'], {})
        process = wire(raw[:-1] + b' \n')
        self.assertEqual(process.returncode, 2)
        self.assertEqual(process.stdout, b'')

    def test_valid_unicode_crlf_and_finite_metadata_survive_transport(self):
        data = packet(initialize(), b'\r\n')
        data += packet({'jsonrpc': '2.0', 'method': 'notifications/initialized'}, b'\r\n')
        message = call('plan_tasks', {'tasks': [{'id': 'a', 'title': 'Проверка 🧪'}]})
        message['id'] = 'запрос-🧪'
        message['params']['_meta'] = {'progressToken': 1.5}
        data += packet(message, b'\r\n')
        process = wire(data)
        self.assertEqual(process.returncode, 0, process.stderr)
        responses = [json.loads(line) for line in process.stdout.splitlines()]
        self.assertEqual(len(responses), 2)
        self.assertEqual(responses[1]['id'], 'запрос-🧪')
        self.assertEqual(responses[1]['result']['structuredContent']['ready'], ['a'])

    def test_deep_json_and_invalid_top_level_do_not_crash_transport(self):
        self.assert_parse_error_then_recovery(b'[' * 2000 + b'0' + b']' * 2000)
        process = wire(b'[]\nnull\n42\n' + packet(request(99, 'ping')))
        self.assertEqual(process.returncode, 0, process.stderr)
        responses = [json.loads(line) for line in process.stdout.splitlines()]
        self.assertEqual([item['error']['code'] for item in responses[:3]], [-32600] * 3)
        self.assertEqual(responses[3]['result'], {})


if __name__ == '__main__':
    unittest.main()
