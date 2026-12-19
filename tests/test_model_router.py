"""Synthetic constraint and integer-arithmetic tests; no model quality claims."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools.model_router import load_input, route_model

ROOT = Path(__file__).resolve().parents[1]


def model(**changes):
    value = {
        'id': 'demo-local', 'location': 'local', 'availability': 'available',
        'capabilities': ['text', 'tools'], 'context_tokens': 8192,
        'max_output_tokens': 2048, 'ram_mib': 4096, 'vram_mib': 0,
        'input_microusd_per_million': 0, 'output_microusd_per_million': 0,
        'priority': 10,
    }
    value.update(changes)
    return value


def request(**changes):
    value = {
        'capabilities': ['text'], 'input_tokens': 1000, 'max_output_tokens': 1000,
        'available_ram_mib': 8192, 'available_vram_mib': 0,
        'max_cost_microusd': 0, 'allow_remote': False, 'allow_paid': False,
        'policy': 'local_first',
    }
    value.update(changes)
    return value


class ModelRouterTests(unittest.TestCase):
    def test_selects_without_effects_or_mutating_input(self):
        models = [model()]
        wanted = request()
        before = deepcopy((models, wanted))
        with patch('builtins.open', side_effect=AssertionError('unexpected file access')), \
             patch('os.open', side_effect=AssertionError('unexpected file access')), \
             patch('socket.socket', side_effect=AssertionError('unexpected network access')):
            result = route_model(models, wanted)
        self.assertEqual((models, wanted), before)
        self.assertEqual(result['status'], 'selected')
        self.assertEqual(result['selected'], 'demo-local')
        self.assertEqual(result['estimated_cost_microusd'], 0)
        self.assertEqual(result['rejected'], [])
        for key in ('model_executed', 'network_used', 'metadata_verified', 'budget_enforced'):
            self.assertIs(result[key], False)

    def test_empty_registry_is_a_no_candidate_result(self):
        result = route_model([], request())
        self.assertEqual(result['status'], 'no_eligible_model')
        self.assertIsNone(result['selected'])
        self.assertIsNone(result['estimated_cost_microusd'])
        self.assertEqual(result['ranked'], [])
        self.assertEqual(result['rejected'], [])

    def test_unavailable_unknown_and_missing_capability(self):
        models = [model(id='demo-off', availability='unavailable'),
                  model(id='demo-unknown', availability='unknown'),
                  model(id='demo-text', capabilities=['text'])]
        result = route_model(models, request(capabilities=['text', 'tools']))
        self.assertEqual(result['rejected'], [
            {'id': 'demo-off', 'reasons': ['availability_unavailable']},
            {'id': 'demo-text', 'reasons': ['capabilities_missing']},
            {'id': 'demo-unknown', 'reasons': ['availability_unknown']},
        ])

    def test_remote_and_paid_are_separate_gates(self):
        remote = model(location='remote', ram_mib=None, vram_mib=None)
        self.assertEqual(route_model([remote], request())['rejected'][0]['reasons'], ['remote_disallowed'])
        self.assertEqual(route_model([remote], request(allow_remote=True))['status'], 'selected')
        paid = model(input_microusd_per_million=1_000_000, output_microusd_per_million=1_000_000)
        self.assertEqual(route_model([paid], request(max_cost_microusd=2000))['rejected'][0]['reasons'], ['paid_disallowed'])
        self.assertEqual(route_model([paid], request(allow_paid=True, max_cost_microusd=2000))['selected'], paid['id'])
        remote.update(input_microusd_per_million=1_000_000, output_microusd_per_million=1_000_000)
        blocked = route_model([remote], request(max_cost_microusd=2000))
        self.assertEqual(blocked['rejected'][0]['reasons'], ['remote_disallowed', 'paid_disallowed'])

    def test_positive_tariff_requires_permission_even_if_estimate_zero(self):
        paid = model(input_microusd_per_million=1)
        result = route_model([paid], request(input_tokens=0))
        self.assertEqual(result['rejected'][0]['reasons'], ['paid_disallowed'])

    def test_exact_cost_ceiling_and_budget_boundaries(self):
        paid = model(context_tokens=2_000_000, max_output_tokens=1_000_000,
                     input_microusd_per_million=1, output_microusd_per_million=1)
        for input_tokens, output_tokens, expected in (
            (0, 1, 1), (500_000, 500_000, 1), (500_001, 500_000, 2),
            (999_999, 1, 1), (1_000_000, 1, 2),
        ):
            with self.subTest(input_tokens=input_tokens, output_tokens=output_tokens):
                wanted = request(input_tokens=input_tokens, max_output_tokens=output_tokens,
                                 max_cost_microusd=expected, allow_paid=True)
                self.assertEqual(route_model([paid], wanted)['estimated_cost_microusd'], expected)
                wanted['max_cost_microusd'] = expected - 1
                self.assertEqual(route_model([paid], wanted)['rejected'][0]['reasons'], ['budget_exceeded'])

    def test_large_costs_remain_exact_integers(self):
        paid = model(context_tokens=10_000_000, max_output_tokens=1,
                     input_microusd_per_million=100_000_000_000, output_microusd_per_million=100_000_000_001)
        result = route_model([paid], request(input_tokens=9_999_999, max_output_tokens=1,
                                            max_cost_microusd=1_000_000_000_000, allow_paid=True))
        self.assertEqual(result['rejected'][0]['reasons'], ['budget_exceeded'])
        paid['output_microusd_per_million'] = 100_000_000_000
        result = route_model([paid], request(input_tokens=9_999_999, max_output_tokens=1,
                                            max_cost_microusd=1_000_000_000_000, allow_paid=True))
        self.assertIs(type(result['estimated_cost_microusd']), int)
        self.assertEqual(result['estimated_cost_microusd'], 1_000_000_000_000)

    def test_context_and_output_equality_and_overflow(self):
        item = model(context_tokens=2000, max_output_tokens=1000)
        self.assertEqual(route_model([item], request())['status'], 'selected')
        self.assertEqual(route_model([item], request(input_tokens=1001))['rejected'][0]['reasons'], ['context_exceeded'])
        self.assertEqual(route_model([item], request(input_tokens=999, max_output_tokens=1001))['rejected'][0]['reasons'], ['output_limit_exceeded'])
        self.assertEqual(route_model([item], request(max_output_tokens=1001))['rejected'][0]['reasons'], ['context_exceeded', 'output_limit_exceeded'])

    def test_unknown_limits_and_prices_fail_closed(self):
        reasons = {
            'context_tokens': 'context_unknown', 'max_output_tokens': 'output_limit_unknown',
            'input_microusd_per_million': 'pricing_unknown',
            'output_microusd_per_million': 'pricing_unknown',
        }
        for key, reason in reasons.items():
            with self.subTest(key=key):
                result = route_model([model(**{key: None})], request())
                self.assertEqual(result['status'], 'no_eligible_model')
                self.assertEqual(result['rejected'][0]['reasons'], [reason])

    def test_local_memory_fit_and_unknowns(self):
        item = model(ram_mib=8192, vram_mib=2048)
        self.assertEqual(route_model([item], request(available_vram_mib=2048))['status'], 'selected')
        failed = route_model([item], request(available_ram_mib=8191, available_vram_mib=2047))
        self.assertEqual(failed['rejected'][0]['reasons'], ['insufficient_ram', 'insufficient_vram'])
        item.update(ram_mib=None, vram_mib=None)
        failed = route_model([item], request(available_ram_mib=None, available_vram_mib=None))
        self.assertEqual(failed['rejected'][0]['reasons'], [
            'ram_requirement_unknown', 'available_ram_unknown',
            'vram_requirement_unknown', 'available_vram_unknown',
        ])
        item.update(location='remote')
        self.assertEqual(route_model([item], request(allow_remote=True, available_ram_mib=None,
                                                    available_vram_mib=None))['status'], 'selected')

    def test_local_first_and_lowest_cost_policies(self):
        models = [model(id='demo-local-paid', input_microusd_per_million=1000),
                  model(id='demo-remote-free', location='remote')]
        wanted = request(allow_remote=True, allow_paid=True, max_cost_microusd=1)
        result = route_model(models, wanted)
        self.assertEqual(result['selected'], 'demo-local-paid')
        wanted['policy'] = 'lowest_cost'
        result = route_model(models, wanted)
        self.assertEqual(result['selected'], 'demo-remote-free')
        self.assertEqual([x['estimated_cost_microusd'] for x in result['ranked']], [0, 1])

    def test_order_independent_ties_and_all_reasons(self):
        models = [model(id='demo-z', priority=9), model(id='demo-b', priority=20),
                  model(id='demo-a', priority=20), model(id='demo-no-z', availability='unknown'),
                  model(id='demo-no-a', availability='unavailable')]
        before = route_model(models, request(capabilities=['text', 'tools']))
        models.reverse()
        for value in models:
            value['capabilities'].reverse()
        after = route_model(models, request(capabilities=['tools', 'text']))
        self.assertEqual(before, after)
        self.assertEqual([x['id'] for x in before['ranked']], ['demo-a', 'demo-b', 'demo-z'])
        self.assertEqual([x['id'] for x in before['rejected']], ['demo-no-a', 'demo-no-z'])

    def test_entire_registry_validated_before_selection(self):
        malformed = model(id='demo-other')
        malformed['unused'] = 'must reject even after an eligible model'
        with self.assertRaises(ValueError):
            route_model([model(), malformed], request())
        with self.assertRaises(ValueError):
            route_model([model(), model()], request())

    def test_malformed_model_fields(self):
        changes = [
            ('id', '../escape'), ('id', 'UPPER'), ('id', 'id\n'), ('id', 'id\x00'),
            ('id', 'модель'), ('id', '\ud800'), ('id', 'x' * 65), ('id', None),
            ('location', 'localhost'), ('availability', True), ('priority', True),
            ('priority', -1), ('priority', 101), ('ram_mib', -1), ('vram_mib', 10_000_001),
            ('context_tokens', 0), ('max_output_tokens', 1.0),
            ('input_microusd_per_million', float('nan')),
            ('output_microusd_per_million', 1_000_000_000_001),
            ('capabilities', ['text', 'text']), ('capabilities', ['Text']),
            ('capabilities', ['x' * 33]), ('capabilities', ['text\n']),
            ('capabilities', []), ('capabilities', ['x' + str(i) for i in range(17)]),
            ('capabilities', (['text'],)),
        ]
        for key, value in changes:
            with self.subTest(key=key, value=repr(value)), self.assertRaises(ValueError):
                route_model([model(**{key: value})], request())
        item = model()
        del item['priority']
        with self.assertRaises(ValueError):
            route_model([item], request())
        with self.assertRaises(ValueError):
            route_model([model(id='demo-' + str(i)) for i in range(101)], request())

    def test_malformed_request_fields(self):
        changes = [
            ('input_tokens', True), ('input_tokens', -1), ('input_tokens', 10_000_001),
            ('max_output_tokens', 0), ('max_output_tokens', None),
            ('available_ram_mib', float('inf')), ('available_vram_mib', False),
            ('max_cost_microusd', -1), ('max_cost_microusd', 1_000_000_000_001),
            ('allow_remote', 1), ('allow_paid', 'false'), ('policy', 'fastest'),
            ('capabilities', ['text', 'text']), ('capabilities', None),
        ]
        for key, value in changes:
            with self.subTest(key=key, value=repr(value)), self.assertRaises(ValueError):
                route_model([model()], request(**{key: value}))
        with self.assertRaises(ValueError):
            route_model([model()], request(extra='forbidden'))
        with self.assertRaises(ValueError):
            route_model({}, request())


class ModelRoutingInputTests(unittest.TestCase):
    def test_load_exact_input(self):
        value = {'models': [model()], 'request': request()}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'request.json'
            path.write_text(json.dumps(value), encoding='utf-8')
            self.assertEqual(load_input(path), value)

    def test_load_rejects_bad_json_and_excess_bytes(self):
        valid = json.dumps({'models': [model()], 'request': request()})
        samples = [
            b'x' * 1_000_001, b'\xff', b'{', b'[]', b'{}',
            b'{"models":[],"models":[],"request":{}}',
            b'{"models":[],"request":{},"extra":1}',
            valid.replace('"input_tokens": 1000', '"input_tokens": NaN').encode(),
            valid.replace('"input_tokens": 1000', '"input_tokens": 1000.0').encode(),
            valid.replace('"input_tokens": 1000', '"input_tokens": ' + '1' * 5000).encode(),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'request.json'
            for number, content in enumerate(samples):
                with self.subTest(number=number):
                    path.write_bytes(content)
                    with self.assertRaises((ValueError, UnicodeError)):
                        load_input(path)

    def test_load_rejects_symlink_and_nonregular(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            with self.assertRaises(ValueError):
                load_input(folder)
            target = folder / 'target.json'
            target.write_text('{"models":[],"request":{}}', encoding='utf-8')
            link = folder / 'link.json'
            try:
                link.symlink_to(target)
            except OSError:
                pass  # Some Windows runners do not grant symlink creation.
            else:
                with self.assertRaises(ValueError):
                    load_input(link)
            if hasattr(os, 'mkfifo'):
                fifo = folder / 'pipe'
                os.mkfifo(fifo)
                with self.assertRaises(ValueError):
                    load_input(fifo)

    def test_cli_selected_blocked_invalid_exit_codes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'input.json'
            for data, code, status in (
                ({'models': [model()], 'request': request()}, 0, 'selected'),
                ({'models': [], 'request': request()}, 1, 'no_eligible_model'),
                ({'models': [], 'request': request(allow_remote=1)}, 2, None),
            ):
                with self.subTest(code=code):
                    path.write_text(json.dumps(data), encoding='utf-8')
                    result = subprocess.run([sys.executable, str(ROOT / 'tools/model_router.py'), str(path)],
                                            capture_output=True, timeout=15)
                    self.assertEqual(result.returncode, code, result.stderr)
                    self.assertNotIn(b'Traceback', result.stderr)
                    if status:
                        self.assertEqual(json.loads(result.stdout)['status'], status)
                        self.assertEqual(result.stderr, b'')
                    else:
                        self.assertEqual(result.stdout, b'')
                        self.assertIn(b'Error:', result.stderr)

    def test_supplied_synthetic_examples(self):
        selected = route_model(**load_input(ROOT / 'examples/model-routing.json'))
        blocked = route_model(**load_input(ROOT / 'examples/model-routing-blocked.json'))
        self.assertEqual(selected['selected'], 'demo-local-text')
        self.assertEqual(blocked['status'], 'no_eligible_model')


if __name__ == '__main__':
    unittest.main()
