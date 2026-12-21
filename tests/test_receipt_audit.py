import contextlib
import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import receipt_audit as ra


def record(run_id='run-a', mode='execute', state='completed', maybe=True,
           inp=11, out=3):
    return {'run_id': run_id, 'mode': mode, 'state': state,
            'generation_may_have_started': maybe,
            'result': {'server_reported_completion': True,
                       'prompt_eval_count': inp, 'eval_count': out}
            if mode == 'execute' and state == 'completed' else None}


class ReceiptAuditTests(unittest.TestCase):
    def audit(self, *records):
        return ra.audit_receipts(list(range(len(records))), reader=records.__getitem__)

    def test_separate_modes_and_known_tokens(self):
        report = self.audit(record(), record('b', inp=None, out=5),
                            record('c', 'preview', maybe=False),
                            record('d', 'inspect', maybe=False))
        self.assertEqual(report['files'], 4)
        self.assertEqual(report['identified_runs'], 4)
        self.assertEqual(report['outcomes']['execute']['completed'], 2)
        self.assertEqual(report['server_reported_completions'], 2)
        self.assertEqual(report['server_reported_token_counts'], {
            'prompt_eval_count': {'known_runs': 1, 'sum': 11},
            'eval_count': {'known_runs': 2, 'sum': 8}})
        self.assertFalse(report['model_execution_verified'])
        self.assertFalse(report['network_used'])

    def test_failed_blocked_and_unknown(self):
        report = self.audit(record('a', state='failed'),
                            record('b', state='incomplete'),
                            record('c', state='blocked', maybe=False),
                            record('d', state='failed', maybe=False),
                            record(None, None, 'incomplete', None))
        self.assertEqual(report['noncompleted_files'], 5)
        self.assertEqual(report['unidentified_files'], 1)
        self.assertEqual(report['outcomes']['unknown']['incomplete'], 1)
        self.assertEqual(report['identified_execute_failures_or_incomplete_maybe_started'], 2)
        self.assertEqual(report['server_reported_completions'], 0)

    def test_duplicate_rejected(self):
        for second in (record(), record(state='failed')):
            with self.subTest(second=second), self.assertRaises(ValueError):
                self.audit(record(), second)

    def test_bounds_checked_before_read(self):
        for paths in ([], [Path('x')]*65, 'not a path list'):
            with self.subTest(paths=type(paths)), self.assertRaises(ValueError):
                ra.audit_receipts(paths, reader=lambda _: self.fail('unexpected read'))

    def test_reader_failure_propagates(self):
        def fail(_):
            raise ValueError('private detail')
        with self.assertRaises(ValueError):
            ra.audit_receipts(['private path'], reader=fail)

    def test_no_private_details(self):
        r = record('private-id')
        r['result']['response'] = 'private-output'
        r['prompt_sha256'] = 'private-hash'
        report = ra.audit_receipts(['private-path'], reader=lambda _: r)
        self.assertNotIn('private-', json.dumps(report))

    def test_cli_statuses_and_sanitized_errors(self):
        for count, expected in ((0, 0), (1, 1)):
            with patch.object(ra, 'audit_receipts', return_value={'noncompleted_files': count}):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(ra.main(['x']), expected)
                self.assertEqual(json.loads(out.getvalue())['noncompleted_files'], count)
        with patch.object(ra, 'audit_receipts', side_effect=ValueError('private')):
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(ra.main(['private-path']), 2)
            self.assertNotIn('private', err.getvalue())


if __name__ == '__main__':
    unittest.main()
