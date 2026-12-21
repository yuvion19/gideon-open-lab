"""Dependency-free checks for discoverable MCP contracts and real tool calls.

This is not a JSON Schema validator. A separate recorded interoperability check
uses the preinstalled external validator; core tests retain only stdlib imports.
"""
from copy import deepcopy
import json
import re
import unittest

from tools import model_router
from tools.mcp_local import Server
from tools.mcp_schemas import TOOLS


def examples():
    """Independent, valid JSON arguments covering all six public tools."""
    model = {
        'id': 'demo-local', 'location': 'local', 'availability': 'available',
        'capabilities': ['text'], 'context_tokens': 1024,
        'max_output_tokens': 256, 'ram_mib': 1024, 'vram_mib': 0,
        'input_microusd_per_million': 0,
        'output_microusd_per_million': 0, 'priority': 1,
    }
    request = {
        'capabilities': ['text'], 'input_tokens': 16, 'max_output_tokens': 16,
        'available_ram_mib': 2048, 'available_vram_mib': 0,
        'max_cost_microusd': 0, 'allow_remote': False, 'allow_paid': False,
        'policy': 'local_first',
    }
    return {
        'suggest_skills': {'query': 'browser compatibility'},
        'plan_tasks': {'tasks': [
            {'id': 'draft', 'title': 'Prepare', 'status': 'done', 'evidence': 'test:receipt'},
            {'id': 'check', 'title': 'Check', 'depends_on': ['draft']},
            {'id': 'publish', 'title': 'Publish', 'depends_on': ['check'], 'approval_required': True},
        ]},
        'optimize_context': {'blocks': [
            {'id': 'a', 'text': 'Alpha', 'priority': 2},
            {'id': 'b', 'text': 'Бета', 'required': True},
            {'id': 'c', 'text': 'Alpha'},
        ], 'budget': 11},
        'compare_answers': {'cases': [
            {'id': 'one', 'expected': '', 'baseline': 'wrong', 'candidate': ''},
        ]},
        'retrieve_context': {
            'documents': [{'id': 'guide', 'text': 'Local workflow.\nПривет, мир.'}],
            'query': 'ПРИВЕТ', 'limit': 5, 'budget': 16000,
        },
        'route_model': {'models': [model], 'request': request},
    }


def ready_server():
    server = Server()
    response = server.handle({
        'jsonrpc': '2.0', 'id': 1, 'method': 'initialize',
        'params': {
            'protocolVersion': '2025-11-25', 'capabilities': {},
            'clientInfo': {'name': 'schema-regression', 'version': '1'},
        },
    })
    if 'error' in response:
        raise AssertionError(response)
    server.handle({'jsonrpc': '2.0', 'method': 'notifications/initialized'})
    return server


def call(server, name, arguments):
    return server.handle({
        'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call',
        'params': {'name': name, 'arguments': arguments},
    })


class MCPSchemaTests(unittest.TestCase):
    def setUp(self):
        self.schemas = {tool['name']: tool['inputSchema'] for tool in TOOLS}
        self.server = ready_server()

    def result(self, name, arguments):
        response = call(self.server, name, arguments)
        self.assertNotIn('error', response)
        result = response['result']
        self.assertIs(result['isError'], False)
        return json.loads(result['content'][0]['text'])

    def test_discovery_contains_the_complete_nested_contracts(self):
        discovered = self.server.handle({'jsonrpc': '2.0', 'id': 3, 'method': 'tools/list'})
        self.assertEqual(discovered['result']['tools'], TOOLS)
        self.assertEqual(set(self.schemas), set(examples()))
        for tool in TOOLS:
            with self.subTest(tool=tool['name']):
                schema = tool['inputSchema']
                self.assertEqual(schema['type'], 'object')
                self.assertIs(schema['additionalProperties'], False)
                self.assertEqual(set(schema['required']), set(examples()[tool['name']]))
                self.assertIs(tool['annotations']['readOnlyHint'], True)
                self.assertIs(tool['annotations']['destructiveHint'], False)
                self.assertIs(tool['annotations']['idempotentHint'], True)
                self.assertIs(tool['annotations']['openWorldHint'], False)
        json.dumps(TOOLS, allow_nan=False).encode('utf-8')

    def test_record_schemas_expose_required_fields_and_reject_unknown_fields(self):
        required = {
            ('plan_tasks', 'tasks'): {'id', 'title'},
            ('optimize_context', 'blocks'): {'id', 'text'},
            ('compare_answers', 'cases'): {'id', 'expected', 'baseline', 'candidate'},
            ('retrieve_context', 'documents'): {'id', 'text'},
        }
        for (name, field), fields in required.items():
            with self.subTest(tool=name):
                record = self.schemas[name]['properties'][field]['items']
                self.assertEqual(record['type'], 'object')
                self.assertEqual(set(record['required']), fields)
                self.assertIs(record['additionalProperties'], False)
                self.assertTrue(fields <= set(record['properties']))
                for missing in fields:
                    args = examples()[name]
                    del args[field][0][missing]
                    self.assertIs(call(self.server, name, args)['result']['isError'], True)
                args = examples()[name]
                args[field][0]['unexpected'] = 'data'
                self.assertIs(call(self.server, name, args)['result']['isError'], True)

    def test_task_defaults_dependencies_and_approval_remain_executable(self):
        record = self.schemas['plan_tasks']['properties']['tasks']['items']
        self.assertEqual(record['properties']['status']['default'], 'pending')
        self.assertEqual(set(record['properties']['status']['enum']), {'pending', 'running', 'done', 'failed'})
        self.assertIs(record['properties']['depends_on']['uniqueItems'], True)
        result = self.result('plan_tasks', examples()['plan_tasks'])
        self.assertEqual(result['ready'], ['check'])
        self.assertEqual(result['done'], ['draft'])
        self.assertEqual(result['blocked']['publish'], {'dependencies': ['check'], 'approval_required': True})
        self.assertIs(result['executes_tasks'], False)
        self.assertIs(result['evidence_verified'], False)

    def test_context_schema_preserves_required_priority_and_character_limits(self):
        props = self.schemas['optimize_context']['properties']
        block = props['blocks']['items']['properties']
        self.assertEqual((block['priority']['minimum'], block['priority']['maximum']), (-1000, 1000))
        self.assertEqual(block['id']['maxLength'], 128)
        self.assertEqual(block['text']['maxLength'], 100000)
        self.assertEqual((props['budget']['minimum'], props['budget']['maximum']), (1, 100000))
        result = self.result('optimize_context', examples()['optimize_context'])
        self.assertEqual(result['text'], 'Бета\n\nAlpha')
        self.assertEqual(result['characters'], 11)
        self.assertEqual(result['selected'], ['b', 'a'])
        self.assertEqual(result['excluded'], [{'id': 'c', 'reason': 'exact_duplicate', 'canonical': 'a'}])
        self.assertIsNone(result['model_tokens'])

    def test_exact_answer_contract_allows_empty_answers_and_whitespace_ids(self):
        props = self.schemas['compare_answers']['properties']['cases']['items']['properties']
        self.assertEqual(props['id']['minLength'], 1)
        self.assertEqual({props[name]['maxLength'] for name in props}, {20000})
        self.assertEqual({props[name]['minLength'] for name in ('expected', 'baseline', 'candidate')}, {0})
        args = examples()['compare_answers']
        args['cases'][0]['id'] = ' '
        result = self.result('compare_answers', args)
        self.assertEqual((result['n'], result['wins'], result['losses'], result['ties']), (1, 1, 0, 0))
        self.assertEqual(result['rows'][0]['id'], ' ')
        self.assertIs(result['model_executed'], False)

    def test_retrieval_contract_preserves_source_fields_and_unicode(self):
        props = self.schemas['retrieve_context']['properties']
        self.assertEqual((props['limit']['minimum'], props['limit']['maximum']), (1, 20))
        self.assertEqual((props['budget']['minimum'], props['budget']['maximum']), (2, 100000))
        self.assertEqual(props['documents']['items']['properties']['text']['maxLength'], 100000)
        result = self.result('retrieve_context', examples()['retrieve_context'])
        self.assertEqual(result['hits'][0]['source_id'], 'guide')
        self.assertEqual(result['hits'][0]['matched_terms'], ['привет'])
        self.assertEqual(result['hits'][0]['text'], 'Local workflow.\nПривет, мир.')
        self.assertIs(result['network_used'], False)
        self.assertIs(result['source_verified'], False)

    def test_routing_schema_matches_full_metadata_and_unknown_measurements(self):
        props = self.schemas['route_model']['properties']
        model = props['models']['items']
        request = props['request']
        self.assertEqual(set(model['required']), model_router.MODEL_FIELDS)
        self.assertEqual(set(model['properties']), model_router.MODEL_FIELDS)
        self.assertEqual(set(request['required']), model_router.REQUEST_FIELDS)
        self.assertEqual(set(request['properties']), model_router.REQUEST_FIELDS)
        self.assertIs(model['additionalProperties'], False)
        self.assertIs(request['additionalProperties'], False)
        for name in ('context_tokens', 'max_output_tokens', 'ram_mib', 'vram_mib',
                     'input_microusd_per_million', 'output_microusd_per_million'):
            self.assertEqual(set(model['properties'][name]['type']), {'integer', 'null'})
        for name in ('available_ram_mib', 'available_vram_mib'):
            self.assertEqual(set(request['properties'][name]['type']), {'integer', 'null'})
        self.assertEqual(request['properties']['allow_remote']['type'], 'boolean')
        self.assertEqual(request['properties']['allow_paid']['type'], 'boolean')
        valid = examples()['route_model']
        self.assertEqual(self.result('route_model', valid)['selected'], 'demo-local')
        valid['models'][0]['ram_mib'] = None
        result = self.result('route_model', valid)
        self.assertEqual(result['status'], 'no_eligible_model')
        self.assertEqual(result['rejected'][0]['reasons'], ['ram_requirement_unknown'])
        self.assertIs(result['model_executed'], False)

    def test_empty_registry_and_empty_skill_query_are_valid_arguments(self):
        self.assertEqual(self.schemas['route_model']['properties']['models']['minItems'], 0)
        args = examples()['route_model']
        args['models'] = []
        self.assertEqual(self.result('route_model', args)['status'], 'no_eligible_model')
        self.assertEqual(self.schemas['suggest_skills']['properties']['query']['minLength'], 0)
        self.assertEqual(self.result('suggest_skills', {'query': ''})['status'], 'no-match')

    def test_identifier_patterns_reject_final_newlines_and_non_ascii(self):
        schema_patterns = [
            (self.schemas['plan_tasks']['properties']['tasks']['items']['properties']['id']['pattern'],
             ['a', 'A-_.0', 'a' * 64], ['', '-a', 'a\n', 'a\r\n', 'a\x00', 'а', 'a' * 65]),
            (self.schemas['route_model']['properties']['models']['items']['properties']['id']['pattern'],
             ['a', 'a-_.0', 'a' * 64], ['', 'A', '-a', 'a\n', 'a\r\n', 'a\x00', 'а', 'a' * 65]),
            (self.schemas['route_model']['properties']['request']['properties']['capabilities']['items']['pattern'],
             ['a', 'a-_0', 'a' * 32], ['', '0a', 'A', 'a.', 'a\n', 'a\x00', 'а', 'a' * 33]),
        ]
        for pattern, accepted, rejected in schema_patterns:
            for value in accepted:
                with self.subTest(pattern=pattern, accepted=value):
                    self.assertIsNotNone(re.search(pattern, value))
            for value in rejected:
                with self.subTest(pattern=pattern, rejected=value):
                    self.assertIsNone(re.search(pattern, value))

    def test_semantic_constraints_and_strict_integer_types_still_run(self):
        invalid = []
        args = examples()['plan_tasks']; args['tasks'][0]['evidence'] = ''
        invalid.append(('plan_tasks', args))
        args = examples()['plan_tasks']; args['tasks'][0]['depends_on'] = ['check']
        invalid.append(('plan_tasks', args))
        args = examples()['optimize_context']; args['blocks'][0]['text'] = ' '
        invalid.append(('optimize_context', args))
        args = examples()['optimize_context']; args['budget'] = 1.0
        invalid.append(('optimize_context', args))
        args = examples()['retrieve_context']; args['query'] = '...'
        invalid.append(('retrieve_context', args))
        args = examples()['retrieve_context']; args['documents'][0]['text'] = 'x' * 2401
        invalid.append(('retrieve_context', args))
        args = examples()['route_model']; args['models'].append(deepcopy(args['models'][0]))
        invalid.append(('route_model', args))
        args = examples()['route_model']; args['request']['input_tokens'] = 16.0
        invalid.append(('route_model', args))
        for name, args in invalid:
            with self.subTest(tool=name, arguments=args):
                response = call(self.server, name, args)
                self.assertNotIn('error', response)
                self.assertIs(response['result']['isError'], True)


if __name__ == '__main__':
    unittest.main()
