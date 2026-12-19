"""Independent contract cases for routing through SDK, MCP, CLI and workflows.

All model descriptions and prices in this file are synthetic. These tests do
not establish model quality, installed-model availability or client support.
"""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import sdk
from tools.mcp_local import Server
from tools import workflow_runner


ROOT = Path(__file__).resolve().parents[1]


def model(**changes):
    value = {
        'id': 'demo-local',
        'location': 'local',
        'availability': 'available',
        'capabilities': ['text', 'tools'],
        'context_tokens': 1000,
        'max_output_tokens': 200,
        'ram_mib': 100,
        'vram_mib': 0,
        'input_microusd_per_million': 0,
        'output_microusd_per_million': 0,
        'priority': 5,
    }
    value.update(changes)
    return value


def request(**changes):
    value = {
        'capabilities': ['text'],
        'input_tokens': 700,
        'max_output_tokens': 200,
        'available_ram_mib': 100,
        'available_vram_mib': 0,
        'max_cost_microusd': 0,
        'allow_remote': False,
        'allow_paid': False,
        'policy': 'local_first',
    }
    value.update(changes)
    return value


def job(identifier, operation, arguments, dependencies=()):
    return {
        'id': identifier,
        'title': identifier,
        'operation': operation,
        'arguments': arguments,
        'depends_on': list(dependencies),
    }


def ready_server():
    server = Server()
    server.handle({
        'jsonrpc': '2.0', 'id': 1, 'method': 'initialize',
        'params': {
            'protocolVersion': '2025-11-25',
            'clientInfo': {'name': 'synthetic-integration', 'version': '1'},
            'capabilities': {},
        },
    })
    server.handle({'jsonrpc': '2.0', 'method': 'notifications/initialized'})
    return server


def call(server, arguments):
    return server.handle({
        'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call',
        'params': {'name': 'route_model', 'arguments': arguments},
    })


class ModelRoutingIntegrationTests(unittest.TestCase):
    def test_exact_zero_budget_and_memory_through_sdk(self):
        models, task = [model()], request()
        original = copy.deepcopy((models, task))
        result = sdk.route_model(models, task)
        self.assertEqual(result['status'], 'selected')
        self.assertEqual(result['selected'], 'demo-local')
        self.assertEqual(result['estimated_cost_microusd'], 0)
        for flag in ('model_executed', 'network_used', 'metadata_verified', 'budget_enforced'):
            self.assertIs(result[flag], False)
        self.assertEqual((models, task), original)

    def test_cloud_and_paid_permissions_are_independent(self):
        cloud = model(id='demo-cloud', location='remote', ram_mib=None, vram_mib=None)
        paid = model(input_microusd_per_million=1000)
        self.assertEqual(sdk.route_model([cloud], request(allow_paid=True))['status'], 'no_eligible_model')
        self.assertEqual(sdk.route_model([cloud], request(allow_remote=True))['status'], 'selected')
        self.assertEqual(sdk.route_model([paid], request(allow_remote=True, max_cost_microusd=1))['status'], 'no_eligible_model')
        result = sdk.route_model([paid], request(allow_paid=True, max_cost_microusd=1))
        self.assertEqual(result['status'], 'selected')
        self.assertEqual(result['estimated_cost_microusd'], 1)

    def test_no_candidate_blocks_descendants_but_runs_independent_work(self):
        jobs = [
            job('choose', 'route_model', {'models': [model(availability='unavailable')], 'request': request()}),
            job('dependent', 'retrieve_context', {'documents': [{'id': 'demo', 'text': 'test'}], 'query': 'test', 'limit': 1, 'budget': 1000}, ['choose']),
            job('descendant', 'diagnose_python', {'source': 'x=1'}, ['dependent']),
            job('independent', 'diagnose_python', {'source': 'x=1'}),
        ]
        result = sdk.run_workflow(jobs)
        self.assertFalse(result['all_passed'])
        self.assertEqual(result['jobs']['choose']['status'], 'failed')
        self.assertEqual(result['jobs']['choose']['result']['status'], 'no_eligible_model')
        self.assertEqual(result['jobs']['dependent']['status'], 'blocked')
        self.assertEqual(result['jobs']['descendant']['status'], 'blocked')
        self.assertEqual(result['jobs']['independent']['status'], 'passed')
        self.assertNotIn('result', result['jobs']['dependent'])
        self.assertFalse(result['external_actions'])

    def test_selected_model_allows_explicit_retrieval_step(self):
        jobs = [
            job('choose', 'route_model', {'models': [model()], 'request': request()}),
            job('retrieve', 'retrieve_context', {'documents': [{'id': 'demo', 'text': 'Bounded source text.'}], 'query': 'source', 'limit': 1, 'budget': 1000}, ['choose']),
        ]
        result = sdk.run_workflow(jobs)
        self.assertTrue(result['all_passed'])
        retrieval = result['jobs']['retrieve']['result']
        self.assertEqual(retrieval['hits'][0]['source_id'], 'demo')
        self.assertFalse(retrieval['model_executed'])

    def test_malformed_model_is_failed_data_not_a_command(self):
        invalid = model(command="raise RuntimeError('not permitted')")
        jobs = [
            job('choose', 'route_model', {'models': [invalid], 'request': request()}),
            job('independent', 'diagnose_python', {'source': 'x=1'}),
        ]
        with patch('subprocess.run', side_effect=AssertionError('unexpected process execution')):
            result = sdk.run_workflow(jobs)
        self.assertEqual(result['jobs']['choose']['status'], 'failed')
        self.assertEqual(result['jobs']['independent']['status'], 'passed')
        self.assertNotIn('not permitted', json.dumps(result))

    def test_unsupported_operation_rejects_entire_workflow_before_calls(self):
        invoked = []

        def unexpected(**arguments):
            invoked.append(arguments)
            return {'status': 'selected'}

        jobs = [
            job('first', 'route_model', {'models': [model()], 'request': request()}),
            job('second', 'execute_model', {'command': 'not permitted'}),
        ]
        with patch.dict(workflow_runner.OPERATIONS, {'route_model': (unexpected, {'models', 'request'})}):
            with self.assertRaises(ValueError):
                sdk.run_workflow(jobs)
        self.assertEqual(invoked, [])

    def test_mcp_returns_same_decision_and_distinguishes_invalid_input(self):
        arguments = {'models': [model()], 'request': request()}
        server = ready_server()
        response = call(server, arguments)
        self.assertFalse(response['result']['isError'])
        self.assertEqual(json.loads(response['result']['content'][0]['text']), sdk.route_model(**arguments))

        unavailable = {'models': [model(availability='unavailable')], 'request': request()}
        decision = call(server, unavailable)
        self.assertFalse(decision['result']['isError'])
        self.assertEqual(json.loads(decision['result']['content'][0]['text'])['status'], 'no_eligible_model')

        malformed = copy.deepcopy(arguments)
        malformed['request']['allow_remote'] = 'true'
        self.assertTrue(call(server, malformed)['result']['isError'])
        unknown = dict(arguments, command='not permitted')
        self.assertEqual(call(server, unknown)['error']['code'], -32602)
        self.assertFalse(call(server, arguments)['result']['isError'])

    def test_actual_mcp_subprocess_routes_and_does_not_execute(self):
        messages = [
            {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2025-11-25', 'clientInfo': {'name': 'synthetic-subprocess', 'version': '1'}, 'capabilities': {}}},
            {'jsonrpc': '2.0', 'method': 'notifications/initialized'},
            {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call', 'params': {'name': 'route_model', 'arguments': {'models': [model()], 'request': request()}}},
        ]
        process = subprocess.run(
            [sys.executable, str(ROOT / 'tools/mcp_local.py')],
            input=('\n'.join(map(json.dumps, messages)) + '\n').encode('utf-8'),
            capture_output=True, timeout=15,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        responses = list(map(json.loads, process.stdout.splitlines()))
        self.assertEqual(len(responses), 2)
        self.assertFalse(responses[1]['result']['isError'])
        decision = json.loads(responses[1]['result']['content'][0]['text'])
        self.assertEqual(decision['selected'], 'demo-local')
        self.assertFalse(decision['model_executed'])

    def test_cli_decision_exit_codes_and_rejection_of_unknown_fields(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'routing.json'
            for entrypoint in ('lab.py', 'sdk.py'):
                for payload, expected in (
                    ({'models': [model()], 'request': request()}, 0),
                    ({'models': [model(availability='unknown')], 'request': request()}, 1),
                    ({'models': [model()], 'request': request(), 'command': 'not permitted'}, 2),
                ):
                    with self.subTest(entrypoint=entrypoint, expected=expected):
                        path.write_text(json.dumps(payload), encoding='utf-8')
                        process = subprocess.run(
                            [sys.executable, str(ROOT / 'tools' / entrypoint), 'model-route', str(path)],
                            capture_output=True, timeout=15,
                        )
                        self.assertEqual(process.returncode, expected, process.stderr)
                        self.assertNotIn(b'Traceback', process.stderr)
                        if expected != 2:
                            decision = json.loads(process.stdout)
                            self.assertEqual(decision['status'], 'selected' if expected == 0 else 'no_eligible_model')


if __name__ == '__main__':
    unittest.main()
