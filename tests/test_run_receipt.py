import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from tools import run_receipt as rr


PROMPT = 'Синтетический приватный запрос 😀'
RESPONSE = 'Synthetic provider output — never persist this text.'


def job():
    return {'prompt': PROMPT, 'models': [], 'request': {'max_output_tokens': 16},
            'bindings': [], 'context_tokens': 512}


def result(mode='execute'):
    if mode == 'preview':
        return {'status': 'ready', 'network_used': False}
    if mode == 'inspect':
        return {'status': 'inspected', 'network_used': True}
    return {'status': 'completed', 'network_used': True,
            'server_reported_completion': True, 'response': RESPONSE,
            'prompt_eval_count': 17, 'eval_count': 8}


class RunReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.path = self.root / 'run.jsonl'

    def complete(self, mode='execute', payload=None):
        with rr.RunReceipt(self.path, mode=mode, job=job()) as receipt:
            receipt.start()
            receipt.finish(result(mode) if payload is None else payload)
        return rr.summarize_run_receipt(self.path)

    def records(self):
        return [json.loads(line) for line in self.path.read_text().splitlines()]

    def rewrite(self, records):
        self.path.write_text(''.join(json.dumps(item) + '\n' for item in records))

    def test_complete_run_is_redacted_and_structurally_verified_only(self):
        payload = dict(result(), prompt=PROMPT, provider_body=RESPONSE,
                       error={'private': RESPONSE}, model_name=PROMPT,
                       resource_guard={'status': 'sufficient', 'details': RESPONSE})
        summary = self.complete(payload=payload)
        raw = self.path.read_bytes()
        for secret in (PROMPT.encode(), RESPONSE.encode(), b'provider_body', b'model_name'):
            self.assertNotIn(secret, raw)
        records = self.records()
        self.assertEqual([x['seq'] for x in records], [0, 1, 2])
        self.assertEqual([x['event'] for x in records], ['prepared', 'started', 'finished'])
        self.assertEqual(summary['state'], 'completed')
        self.assertEqual(summary['transition_count'], 3)
        self.assertTrue(summary['generation_may_have_started'])
        self.assertFalse(summary['truncated_tail'])
        self.assertEqual(summary['result']['response_sha256'],
                         hashlib.sha256(RESPONSE.encode()).hexdigest())
        self.assertEqual(summary['result']['response_bytes'], len(RESPONSE.encode()))
        self.assertEqual(summary['result']['resource_status'], 'sufficient')
        self.assertEqual(summary['result']['prompt_eval_count'], 17)
        self.assertEqual(summary['result']['eval_count'], 8)
        self.assertEqual(summary['prompt_bytes'], len(PROMPT.encode()))
        self.assertEqual(summary['prompt_sha256'], hashlib.sha256(PROMPT.encode()).hexdigest())
        expected_job = json.dumps(job(), ensure_ascii=False, sort_keys=True,
                                  separators=(',', ':'), allow_nan=False).encode()
        self.assertEqual(summary['job_sha256'], hashlib.sha256(expected_job).hexdigest())
        self.assertEqual(summary['integrity_scope'], 'structural_only')
        for key in ('publisher_verified', 'model_execution_verified', 'resources_reserved'):
            self.assertIs(summary[key], False)

    def test_preview_and_inspection_completion_never_claim_generation(self):
        for mode, status in (('preview', 'ready'), ('inspect', 'inspected')):
            with self.subTest(mode=mode):
                self.path = self.root / (mode + '.receipt')
                summary = self.complete(mode)
                self.assertEqual(summary['state'], 'completed')
                self.assertEqual(summary['result']['status'], status)
                self.assertIs(summary['generation_may_have_started'], False)
                self.assertIsNone(summary['result']['response_sha256'])

    def test_blocked_execute_can_have_metadata_network_without_generation(self):
        summary = self.complete(payload={'status': 'blocked', 'network_used': True,
                                         'resource_guard': {'status': 'insufficient'}})
        self.assertEqual(summary['state'], 'blocked')
        self.assertTrue(summary['result']['network_used'])
        self.assertFalse(summary['generation_may_have_started'])
        self.assertEqual(summary['result']['resource_status'], 'insufficient')

    def test_each_transition_calls_fsync_before_returning(self):
        real_sync = os.fsync
        with patch.object(rr.os, 'fsync', wraps=real_sync) as sync:
            with rr.RunReceipt(self.path, mode='preview', job=job()) as receipt:
                self.assertEqual(sync.call_count, 1)
                self.assertEqual(rr.summarize_run_receipt(self.path)['transition_count'], 1)
                receipt.start()
                self.assertEqual(sync.call_count, 2)
                receipt.finish(result('preview'))
                self.assertEqual(sync.call_count, 3)

    def test_fsync_failure_poisons_writer_and_is_not_retried(self):
        with rr.RunReceipt(self.path, mode='execute', job=job()) as receipt:
            with patch.object(rr.os, 'fsync', side_effect=OSError('synthetic disk failure')) as sync:
                with self.assertRaises(OSError):
                    receipt.start()
                self.assertEqual(sync.call_count, 1)
            with self.assertRaises(ValueError):
                receipt.finish(result())
            with self.assertRaises(ValueError):
                receipt.start()
        summary = rr.summarize_run_receipt(self.path)
        self.assertEqual(summary['state'], 'incomplete')
        self.assertTrue(summary['generation_may_have_started'])

    def test_partial_write_error_leaves_an_incomplete_prefix_and_poisons_writer(self):
        with rr.RunReceipt(self.path, mode='execute', job=job()) as receipt:
            write = receipt._file.write
            writes = [0]

            def partial_then_fail(raw):
                writes[0] += 1
                if writes[0] == 1:
                    return write(raw[:13])
                raise OSError('synthetic write failure')

            with patch.object(receipt._file, 'write', side_effect=partial_then_fail):
                with self.assertRaises(OSError):
                    receipt.start()
            with self.assertRaises(ValueError):
                receipt.start()
        summary = rr.summarize_run_receipt(self.path)
        self.assertEqual(summary['state'], 'incomplete')
        self.assertEqual(summary['transition_count'], 1)
        self.assertTrue(summary['truncated_tail'])
        self.assertTrue(summary['generation_may_have_started'])

    def test_constructor_and_finish_sync_errors_surface(self):
        with patch.object(rr.os, 'fsync', side_effect=OSError('synthetic failure')):
            with self.assertRaises(OSError):
                rr.RunReceipt(self.path, mode='preview', job=job())
        # A failed creation still reserves the path; nothing silently overwrites it.
        with self.assertRaises(FileExistsError):
            rr.RunReceipt(self.path, mode='preview', job=job())
        self.path = self.root / 'finish.jsonl'
        with rr.RunReceipt(self.path, mode='execute', job=job()) as receipt:
            receipt.start()
            with patch.object(rr.os, 'fsync', side_effect=OSError('synthetic failure')):
                with self.assertRaises(OSError):
                    receipt.finish(result())
            with self.assertRaises(ValueError):
                receipt.fail({'stage': 'receipt', 'generation_may_have_started': True})
        # Readable bytes cannot prove that fsync succeeded; no execution/durability
        # guarantee is inferred from this deliberately failed writer operation.
        summary = rr.summarize_run_receipt(self.path)
        self.assertEqual(summary['integrity_scope'], 'structural_only')
        self.assertFalse(summary['model_execution_verified'])

    def test_failed_generation_does_not_mean_model_was_not_executed(self):
        with rr.RunReceipt(self.path, mode='execute', job=job()) as receipt:
            receipt.start()
            receipt.fail({'stage': 'generation', 'generation_may_have_started': True,
                          'retry_performed': False, 'error': RESPONSE,
                          'provider': {'prompt': PROMPT}})
        summary = rr.summarize_run_receipt(self.path)
        self.assertEqual(summary['state'], 'failed')
        self.assertTrue(summary['generation_may_have_started'])
        self.assertFalse(summary['result']['retry_performed'])
        self.assertEqual(summary['result']['stage'], 'generation')
        self.assertNotIn(RESPONSE.encode(), self.path.read_bytes())
        self.assertNotIn(PROMPT.encode(), self.path.read_bytes())

    def test_preflight_resource_and_inspection_failures_are_distinguished(self):
        for stage, mode in (('preflight', 'execute'), ('resources', 'execute'),
                            ('inspection', 'inspect'), ('unknown', 'preview'),
                            ('receipt', 'execute')):
            with self.subTest(stage=stage):
                path = self.root / (stage + '.jsonl')
                with rr.RunReceipt(path, mode=mode, job=job()) as receipt:
                    receipt.start()
                    receipt.fail({'stage': stage, 'generation_may_have_started': False})
                summary = rr.summarize_run_receipt(path)
                self.assertEqual(summary['state'], 'failed')
                self.assertFalse(summary['generation_may_have_started'])

    def test_unhandled_exception_leaves_started_run_incomplete(self):
        with self.assertRaises(RuntimeError):
            with rr.RunReceipt(self.path, mode='execute', job=job()) as receipt:
                receipt.start()
                raise RuntimeError('synthetic exception')
        summary = rr.summarize_run_receipt(self.path)
        self.assertEqual(summary['state'], 'incomplete')
        self.assertEqual(summary['transition_count'], 2)
        self.assertTrue(summary['generation_may_have_started'])

    def test_empty_prepared_and_started_receipts_classify_uncertainty(self):
        self.path.write_bytes(b'')
        empty = rr.summarize_run_receipt(self.path)
        self.assertEqual(empty['state'], 'incomplete')
        self.assertIsNone(empty['mode'])
        self.assertIsNone(empty['generation_may_have_started'])
        for mode in rr.MODES:
            path = self.root / (mode + '.jsonl')
            with rr.RunReceipt(path, mode=mode, job=job()) as receipt:
                prepared = rr.summarize_run_receipt(path)
                self.assertFalse(prepared['generation_may_have_started'])
                receipt.start()
                started = rr.summarize_run_receipt(path)
                self.assertEqual(started['state'], 'incomplete')
                self.assertIs(started['generation_may_have_started'], mode == 'execute')

    def test_only_ordered_three_transitions_allowed(self):
        with rr.RunReceipt(self.path, mode='preview', job=job()) as receipt:
            for operation in (lambda: receipt.finish(result('preview')), lambda: receipt.fail({})):
                with self.assertRaises(ValueError):
                    operation()
            receipt.start()
            with self.assertRaises(ValueError):
                receipt.start()
            receipt.finish(result('preview'))
            for operation in (receipt.start, lambda: receipt.finish(result('preview')),
                              lambda: receipt.fail({})):
                with self.assertRaises(ValueError):
                    operation()
        with self.assertRaises(ValueError):
            receipt.start()
        self.assertEqual(len(self.records()), 3)

    def test_existing_paths_are_never_overwritten(self):
        self.path.write_bytes(b'existing content')
        with self.assertRaises(FileExistsError):
            rr.RunReceipt(self.path, mode='preview', job=job())
        self.assertEqual(self.path.read_bytes(), b'existing content')
        with self.assertRaises(OSError):
            rr.RunReceipt(self.root, mode='preview', job=job())
        with self.assertRaises(OSError):
            rr.RunReceipt(self.root / 'missing' / 'run', mode='preview', job=job())

    def test_final_symlinks_and_fifos_are_rejected(self):
        target = self.root / 'real.jsonl'
        target.write_bytes(b'existing target content')
        try:
            self.path.symlink_to(target)
        except (NotImplementedError, OSError):
            self.skipTest('symlinks unavailable')
        with patch.object(rr.os, 'open', wraps=os.open) as opening:
            with self.assertRaises(FileExistsError):
                rr.RunReceipt(self.path, mode='preview', job=job())
            opening.assert_not_called()
        self.assertEqual(target.read_bytes(), b'existing target content')
        self.assertTrue(self.path.is_symlink())
        with self.assertRaises(ValueError):
            rr.summarize_run_receipt(self.path)
        self.path.unlink()
        missing_target = self.root / 'does-not-exist'
        self.path.symlink_to(missing_target)
        with patch.object(rr.os, 'open', wraps=os.open) as opening:
            with self.assertRaises(FileExistsError):
                rr.RunReceipt(self.path, mode='preview', job=job())
            opening.assert_not_called()
        self.assertFalse(missing_target.exists())
        self.assertTrue(self.path.is_symlink())
        with self.assertRaises(ValueError):
            rr.summarize_run_receipt(self.path)
        self.path.unlink()
        if hasattr(os, 'mkfifo'):
            os.mkfifo(self.path)
            with self.assertRaises(OSError):
                rr.RunReceipt(self.path, mode='preview', job=job())
            with self.assertRaises(ValueError):
                rr.summarize_run_receipt(self.path)

    def test_creation_still_exclusive_when_regular_file_appears_after_precheck(self):
        real_open = os.open

        def create_then_open(path, flags, mode):
            Path(path).write_bytes(b'created by another writer')
            return real_open(path, flags, mode)

        with patch.object(rr.os, 'open', side_effect=create_then_open):
            with self.assertRaises(FileExistsError):
                rr.RunReceipt(self.path, mode='preview', job=job())
        self.assertEqual(self.path.read_bytes(), b'created by another writer')

    def test_precheck_access_error_does_not_attempt_creation(self):
        with patch.object(rr.os, 'lstat', side_effect=PermissionError('synthetic denial')):
            with patch.object(rr.os, 'open') as opening:
                with self.assertRaises(PermissionError):
                    rr.RunReceipt(self.path, mode='preview', job=job())
                opening.assert_not_called()

    def test_post_open_identity_change_closes_descriptor_without_writing_or_unlinking(self):
        real_open = os.open
        opened_path = self.root / 'original-open-file'
        descriptors = []

        def changed_entry(path, flags, mode):
            # Inject the state of an opened inode whose pathname now identifies
            # another file. No platform-specific live rename race is assumed.
            fd = real_open(opened_path, flags, mode)
            descriptors.append(fd)
            Path(path).write_bytes(b'another writer owns this path')
            return fd

        with patch.object(rr.os, 'open', side_effect=changed_entry):
            with self.assertRaises(OSError):
                rr.RunReceipt(self.path, mode='preview', job=job())
        self.assertEqual(opened_path.read_bytes(), b'')
        self.assertEqual(self.path.read_bytes(), b'another writer owns this path')
        with self.assertRaises(OSError):
            os.fstat(descriptors[0])

    def test_post_open_dangling_link_follow_is_detected_before_receipt_bytes(self):
        target = self.root / 'missing-target'
        permission_probe = self.root / 'symlink-probe'
        try:
            permission_probe.symlink_to(target)
        except (NotImplementedError, OSError):
            self.skipTest('symlinks unavailable')
        permission_probe.unlink()
        real_open = os.open
        descriptors = []

        def emulate_windows_link_race(path, flags, mode):
            # Emulate a dangling link inserted between lstat and a Windows CRT
            # open that follows it. The pre-existing-link case above is real.
            Path(path).symlink_to(target)
            fd = real_open(target, flags, mode)
            descriptors.append(fd)
            return fd

        with patch.object(rr.os, 'open', side_effect=emulate_windows_link_race):
            with self.assertRaises(OSError):
                rr.RunReceipt(self.path, mode='preview', job=job())
        self.assertTrue(self.path.is_symlink())
        self.assertEqual(target.read_bytes(), b'')
        with self.assertRaises(OSError):
            os.fstat(descriptors[0])

    @unittest.skipIf(os.name == 'nt', 'POSIX permission bits')
    def test_new_file_is_private(self):
        with rr.RunReceipt(self.path, mode='preview', job=job()):
            self.assertEqual(stat.S_IMODE(self.path.stat().st_mode) & 0o077, 0)

    def test_invalid_inputs_are_rejected_before_path_creation(self):
        cases = [None, [], {'prompt': ''}, dict(job(), prompt='😀' * 16_001),
                 dict(job(), other=float('nan')), dict(job(), other=1.5),
                 dict(job(), other=10**14), dict(job(), other=object()),
                 dict(job(), other={1: 'bad'}), dict(job(), prompt='\ud800'),
                 dict(job(), other=['x'] * 10_001),
                 dict(job(), other=['x' * 500_001, 'y' * 500_001])]
        recursive = job()
        recursive['cycle'] = recursive
        cases.append(recursive)
        for value in cases:
            with self.subTest(type=type(value).__name__), self.assertRaises(ValueError):
                rr.RunReceipt(self.path, mode='preview', job=value)
            self.assertFalse(self.path.exists())
        for mode in ('bad', [], True, None):
            with self.assertRaises(ValueError):
                rr.RunReceipt(self.path, mode=mode, job=job())
            self.assertFalse(self.path.exists())

    def test_job_fingerprint_is_canonical_and_frozen(self):
        original = job()
        with rr.RunReceipt(self.path, mode='preview', job=original) as receipt:
            original['prompt'] = 'changed after reservation'
            receipt.start()
            receipt.finish(result('preview'))
        first = rr.summarize_run_receipt(self.path)
        path = self.root / 'reordered.jsonl'
        reordered = dict(reversed(list(job().items())))
        with rr.RunReceipt(path, mode='preview', job=reordered):
            second = rr.summarize_run_receipt(path)
        self.assertEqual(first['job_sha256'], second['job_sha256'])
        self.assertEqual(first['prompt_sha256'], second['prompt_sha256'])

    def test_bad_result_and_failure_flags_do_not_append_terminal(self):
        with rr.RunReceipt(self.path, mode='execute', job=job()) as receipt:
            receipt.start()
            bad_results = [None, [], result('preview'), dict(result(), network_used=1),
                           dict(result(), server_reported_completion=False),
                           dict(result(), generation_may_have_started=False),
                           dict(result(), generation_may_have_started=1),
                           dict(result(), response=[]), dict(result(), response='x' * (rr.MAX_RESPONSE_BYTES + 1)),
                           dict(result(), eval_count=True), dict(result(), prompt_eval_count=-1),
                           dict(result(), resource_guard=[]),
                           dict(result(), resource_guard={'status': 'probably'}),
                           dict(result(), resource_guard={'status': 'insufficient'}),
                           dict(result(), resource_guard={'status': 'unknown'})]
            for payload in bad_results:
                with self.subTest(payload_type=type(payload).__name__), self.assertRaises(ValueError):
                    receipt.finish(payload)
            for payload in (None, [], {'stage': []}, {'stage': 'secret error message'},
                            {'stage': 'generation', 'generation_may_have_started': False},
                            {'stage': 'preflight', 'generation_may_have_started': True},
                            {'retry_performed': True}, {'generation_may_have_started': 1}):
                with self.assertRaises(ValueError):
                    receipt.fail(payload)
            self.assertEqual(len(self.records()), 2)
            receipt.fail({'stage': 'unknown'})
        self.assertTrue(rr.summarize_run_receipt(self.path)['generation_may_have_started'])

    def test_blocked_result_cannot_erase_acknowledged_generation_uncertainty(self):
        with rr.RunReceipt(self.path, mode='execute', job=job()) as receipt:
            receipt.start()
            for value in (True, 1, None):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    receipt.finish({'status': 'blocked', 'network_used': True,
                                    'generation_may_have_started': value})
            summary = rr.summarize_run_receipt(self.path)
            self.assertEqual(summary['state'], 'incomplete')
            self.assertTrue(summary['generation_may_have_started'])
            receipt.finish({'status': 'blocked', 'network_used': True,
                            'generation_may_have_started': False})
        self.assertEqual(rr.summarize_run_receipt(self.path)['state'], 'blocked')

    def test_unterminated_terminal_never_means_complete(self):
        self.complete()
        full = self.path.read_bytes()
        for raw in (full[:-1], full[:-23], full + b'{"partial":',
                    full.splitlines(keepends=True)[0] + b'\xff'):
            with self.subTest(length=len(raw)):
                self.path.write_bytes(raw)
                summary = rr.summarize_run_receipt(self.path)
                self.assertEqual(summary['state'], 'incomplete')
                self.assertTrue(summary['truncated_tail'])
                self.assertTrue(summary['generation_may_have_started'])
                self.assertIsNone(summary['result'])

    def test_partial_preview_and_inspect_never_claim_generation(self):
        for mode in ('preview', 'inspect'):
            self.path = self.root / (mode + '.jsonl')
            self.complete(mode)
            self.path.write_bytes(self.path.read_bytes()[:-1])
            self.assertFalse(rr.summarize_run_receipt(self.path)['generation_may_have_started'])

    def test_malformed_terminated_record_is_rejected_at_any_position(self):
        self.complete()
        original = self.path.read_bytes().splitlines(keepends=True)
        malformed = [b'{"bad":\n', b'{"seq":0,"seq":0}\n', b'{"value":NaN}\n',
                     b'{"value":Infinity}\n', b'{"value":1.0}\n',
                     b'{"value":100000000000000}\n', b'\xff\n', b'[]\n', b'\n']
        for index in range(3):
            for invalid in malformed:
                with self.subTest(index=index, invalid=invalid):
                    lines = list(original)
                    lines[index] = invalid
                    self.path.write_bytes(b''.join(lines))
                    with self.assertRaises(ValueError):
                        rr.summarize_run_receipt(self.path)

    def test_schema_identity_order_and_type_corruption_rejected(self):
        self.complete()
        original = self.records()
        mutations = [lambda x: x[0].update(extra='not allowed'),
                     lambda x: x[0].update(schema_version=True),
                     lambda x: x[0].update(schema_version=2),
                     lambda x: x[0].update(seq=False),
                     lambda x: x[1].update(seq=2),
                     lambda x: x[1].update(event='finished'),
                     lambda x: x[1].update(run_id='0' * 32),
                     lambda x: x[1].update(job_sha256='b' * 64),
                     lambda x: x[1].update(prompt_bytes=x[1]['prompt_bytes'] + 1),
                     lambda x: x[1].update(prompt_sha256='c' * 64),
                     lambda x: x[1].update(mode='inspect'),
                     lambda x: x[0].update(recorded_at='2026-02-31T12:00:00.000Z'),
                     lambda x: x[0].update(recorded_at='2026-12-20T12:00:00+00:00'),
                     lambda x: x[0].update(prompt_bytes=True),
                     lambda x: x[0]['details'].update(generation_may_have_started=0),
                     lambda x: x[1]['details'].update(generation_may_have_started=False),
                     lambda x: x[2]['details'].update(response=RESPONSE),
                     lambda x: x[2]['details'].update(network_used=1),
                     lambda x: x[2]['details'].update(server_reported_completion=False),
                     lambda x: x[2]['details'].update(generation_may_have_started=False),
                     lambda x: x[2]['details'].update(response_sha256=None),
                     lambda x: x[2]['details'].update(response_bytes=True),
                     lambda x: x[2]['details'].update(eval_count=10_000_001),
                     lambda x: x[2]['details'].update(resource_status='maybe'),
                     lambda x: x[2]['details'].update(resource_status='insufficient'),
                     lambda x: x[2]['details'].update(resource_status='unknown')]
        for index, mutate in enumerate(mutations):
            records = json.loads(json.dumps(original))
            mutate(records)
            self.rewrite(records)
            with self.subTest(index=index), self.assertRaises(ValueError):
                rr.summarize_run_receipt(self.path)
        for records in (original + [original[-1]], original[1:], [original[0], original[2]]):
            self.rewrite(records)
            with self.assertRaises(ValueError):
                rr.summarize_run_receipt(self.path)

    def test_bounds_and_nonregular_reader(self):
        for raw in (b'x' * (rr.MAX_RECEIPT_BYTES + 1),
                    b'x' * rr.MAX_RECORD_BYTES + b'\n',
                    b'x' * rr.MAX_RECORD_BYTES):
            self.path.write_bytes(raw)
            with self.assertRaises(ValueError):
                rr.summarize_run_receipt(self.path)
        with self.assertRaises(ValueError):
            rr.summarize_run_receipt(self.root)
        with self.assertRaises(OSError):
            rr.summarize_run_receipt(self.root / 'missing')

    def test_cli_exit_codes_and_sanitized_errors(self):
        self.complete('preview')
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(rr.main([str(self.path)]), 0)
        self.assertEqual(json.loads(output.getvalue())['state'], 'completed')
        self.path.write_bytes(b'')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(rr.main([str(self.path)]), 1)
        self.path.write_text(PROMPT + '\n', encoding='utf-8')
        error = io.StringIO()
        with contextlib.redirect_stderr(error):
            self.assertEqual(rr.main([str(self.path)]), 2)
        self.assertNotIn(PROMPT, error.getvalue())
        self.assertNotIn(str(self.path), error.getvalue())
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as stopped:
            rr.main(['--help'])
        self.assertEqual(stopped.exception.code, 0)


if __name__ == '__main__':
    unittest.main()
