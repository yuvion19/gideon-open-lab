import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from tools import benchmark_suite as bs


def suite():
    return {'schema_version': 1, 'cases': [
        {'id': 'b', 'prompt': 'Привет 😀', 'expected': 'да'},
        {'id': 'a', 'prompt': '2+2', 'expected': '4'},
        {'id': 'c', 'prompt': 'Return nothing', 'expected': ''}]}


def results(manifest):
    return {'schema_version': 1, 'suite_sha256': manifest['suite_sha256'],
            'cases': [dict(id=r['id'], prompt_sha256=r['prompt_sha256'],
                           baseline='4', candidate='4') for r in manifest['cases']]}


class BenchmarkSuiteTests(unittest.TestCase):
    def setUp(self):
        self.manifest = bs.freeze(suite())
        self.pin = self.manifest['suite_sha256']
        self.supplied = results(self.manifest)

    def score(self, manifest=None, supplied=None, pin=None):
        return bs.score(self.manifest if manifest is None else manifest,
                        self.supplied if supplied is None else supplied,
                        pinned_sha256=self.pin if pin is None else pin)

    def test_freeze_is_deterministic_and_redacted(self):
        source = suite()
        source['cases'].reverse()
        self.assertEqual(bs.freeze(source), self.manifest)
        self.assertEqual([r['id'] for r in self.manifest['cases']], ['a', 'b', 'c'])
        row = self.manifest['cases'][1]
        self.assertEqual(row['expected_sha256'], hashlib.sha256('да'.encode()).hexdigest())
        self.assertNotIn('Привет', json.dumps(self.manifest, ensure_ascii=False))
        self.assertNotIn('expected', row)
        self.assertNotIn('prompt', row)

    def test_exact_paired_results(self):
        self.supplied['cases'][0]['candidate'] = '4\n'
        self.supplied['cases'][1]['candidate'] = 'да'
        self.supplied['cases'][2]['baseline'] = ''
        self.supplied['cases'][2]['candidate'] = ''
        report = self.score()
        self.assertEqual(report['baseline'], {'observed': 3, 'correct': 2, 'missing': 0})
        self.assertEqual(report['candidate'], {'observed': 3, 'correct': 2, 'missing': 0})
        self.assertEqual(report['paired'], {'n': 3, 'baseline_correct': 2,
            'candidate_correct': 2, 'wins': 1, 'losses': 1, 'ties': 1})
        self.assertTrue(report['complete'])
        self.assertFalse(report['model_execution_verified'])

    def test_missing_and_empty_answer_differ(self):
        self.supplied['cases'] = [self.supplied['cases'][2]]
        self.supplied['cases'][0].update(baseline=None, candidate='')
        report = self.score()
        self.assertEqual(report['baseline'], {'observed': 0, 'correct': 0, 'missing': 3})
        self.assertEqual(report['candidate'], {'observed': 1, 'correct': 1, 'missing': 2})
        self.assertEqual(report['paired']['n'], 0)
        self.assertFalse(report['complete'])

    def test_empty_results(self):
        self.supplied['cases'] = []
        report = self.score()
        self.assertEqual(report['baseline']['missing'], 3)
        self.assertEqual(report['candidate']['missing'], 3)
        self.assertFalse(report['complete'])

    def test_reject_modified_reference_even_with_new_digest(self):
        source = suite()
        source['cases'][0]['expected'] = 'изменено'
        modified = bs.freeze(source)
        with self.assertRaises(ValueError):
            self.score(manifest=modified, supplied=results(modified))

    def test_reject_incorrect_pin(self):
        with self.assertRaises(ValueError):
            self.score(pin='0'*64)

    def test_reject_mismatched_results(self):
        self.supplied['suite_sha256'] = '0'*64
        with self.assertRaises(ValueError):
            self.score()

    def test_reject_wrong_prompt_and_unknown_id(self):
        for field, value in (('prompt_sha256', '0'*64), ('id', 'unknown')):
            bad = copy.deepcopy(self.supplied)
            bad['cases'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.score(supplied=bad)

    def test_reject_duplicate_cases(self):
        source = suite()
        source['cases'].append(source['cases'][0])
        with self.assertRaises(ValueError):
            bs.freeze(source)
        self.supplied['cases'].append(self.supplied['cases'][0])
        with self.assertRaises(ValueError):
            self.score()

    def test_reject_manifest_reordering(self):
        self.manifest['cases'].reverse()
        with self.assertRaises(ValueError):
            self.score()

    def test_strict_schema_and_invalid_text(self):
        for field, value in (('id', '../a'), ('prompt', ' '), ('expected', False),
                             ('expected', '😀'*5001), ('expected', '\ud800')):
            source = suite()
            source['cases'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                bs.freeze(source)
        for value in (True, 1.0, '1'):
            source = suite()
            source['schema_version'] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                bs.freeze(source)
        self.supplied['cases'][0]['baseline'] = 4
        with self.assertRaises(ValueError):
            self.score()

    def test_aggregate_and_count_limits(self):
        source = {'schema_version': 1, 'cases': [
            {'id': str(i), 'prompt': 'x', 'expected': 'x'*bs.MAX_TEXT}
            for i in range(101)]}
        with self.assertRaises(ValueError):
            bs.freeze(source)
        source['cases'] *= 3
        with self.assertRaises(ValueError):
            bs.freeze(source)

    def test_report_contains_no_supplied_text_or_ids(self):
        source = {'schema_version': 1, 'cases': [
            {'id': 'private-case', 'prompt': 'private-prompt', 'expected': 'private-reference'}]}
        m = bs.freeze(source)
        r = results(m)
        r['cases'][0]['candidate'] = 'private-answer'
        report = bs.score(m, r, pinned_sha256=m['suite_sha256'])
        self.assertNotIn('private-', json.dumps(report))
        self.assertFalse(report['network_used'])
        self.assertFalse(report['suite_provenance_verified'])

    def test_cli_and_bounded_json_reader(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'data.json'
            for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":1.0}', b'\xff'):
                p.write_bytes(raw)
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    bs.load(p)
            p.write_bytes(b' '*(bs.MAX_FILE+1))
            with self.assertRaises(ValueError):
                bs.load(p)
            with self.assertRaises(ValueError):
                bs.load(Path(tmp))
            p.write_text(json.dumps(suite()), encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(bs.main(['freeze', str(p)]), 0)
            self.assertEqual(json.loads(out.getvalue()), self.manifest)
            manifest = Path(tmp) / 'manifest.json'
            manifest.write_text(json.dumps(self.manifest), encoding='utf-8')
            self.supplied['cases'].pop()
            p.write_text(json.dumps(self.supplied), encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(bs.main(['score', str(manifest), str(p), '--pin', self.pin]), 1)
            self.assertFalse(json.loads(out.getvalue())['complete'])
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(bs.main(['score', str(manifest), str(p), '--pin', 'invalid']), 2)
            self.assertNotIn(str(p), err.getvalue())


if __name__ == '__main__':
    unittest.main()
