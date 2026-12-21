import json
from pathlib import Path
import shutil
import tempfile
import unittest

from tools import receipt_audit as ra
from tools.run_receipt import RunReceipt


class ReceiptAuditIntegrationTests(unittest.TestCase):
    def test_existing_receipts_and_duplicate_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            job = {'prompt': 'Synthetic input'}
            good = root / 'good.jsonl'
            with RunReceipt(good, mode='execute', job=job) as receipt:
                receipt.start()
                receipt.finish({'status': 'completed', 'network_used': True,
                                'server_reported_completion': True,
                                'response': 'Synthetic output',
                                'prompt_eval_count': 11, 'eval_count': 3})
            incomplete = root / 'incomplete.jsonl'
            with RunReceipt(incomplete, mode='execute', job=job) as receipt:
                receipt.start()
            empty = root / 'empty.jsonl'
            empty.touch()
            report = ra.audit_receipts([good, incomplete, empty])
            self.assertEqual(report['identified_runs'], 2)
            self.assertEqual(report['unidentified_files'], 1)
            self.assertEqual(report['server_reported_completions'], 1)
            self.assertEqual(report['noncompleted_files'], 2)
            self.assertEqual(report['identified_execute_failures_or_incomplete_maybe_started'], 1)
            self.assertNotIn('Synthetic', json.dumps(report))
            copy = root / 'copy.jsonl'
            shutil.copyfile(good, copy)
            with self.assertRaises(ValueError):
                ra.audit_receipts([good, copy])
            corrupt = root / 'corrupt.jsonl'
            corrupt.write_bytes(b'bad\n')
            with self.assertRaises(ValueError):
                ra.audit_receipts([good, corrupt])
