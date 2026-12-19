"""Bounded, redacted local-run receipts; structural evidence, never execution proof."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import uuid

MAX_RECEIPT_BYTES = 1_000_000
MAX_RECORD_BYTES = 16_384
MAX_JOB_BYTES = 1_000_000
MAX_PROMPT_BYTES = 64_000
MAX_RESPONSE_BYTES = 2_000_000
MODES = ('preview', 'inspect', 'execute')
STAGES = ('preflight', 'inspection', 'resources', 'generation', 'postflight',
          'receipt', 'unknown')
HASH = re.compile(r'[0-9a-f]{64}\Z', re.ASCII)
RUN_ID = re.compile(r'[0-9a-f]{32}\Z', re.ASCII)
TIMESTAMP = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z\Z', re.ASCII)
COMMON = ('schema_version', 'run_id', 'seq', 'mode', 'event', 'recorded_at',
          'job_sha256', 'prompt_sha256', 'prompt_bytes', 'details')
FINISHED = ('status', 'network_used', 'server_reported_completion',
            'generation_may_have_started', 'response_bytes', 'response_sha256',
            'prompt_eval_count', 'eval_count', 'resource_status')


def _keys(value, keys):
    if type(value) is not dict or set(value) != set(keys):
        raise ValueError('receipt object has unexpected or missing fields')


def _member(value, values):
    if type(value) is not str or value not in values:
        raise ValueError('unsupported receipt value')
    return value


def _integer(value, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError('receipt integer outside supported range')
    return value


def _boolean(value):
    if type(value) is not bool:
        raise ValueError('receipt boolean required')
    return value


def _hash(value):
    if type(value) is not str or HASH.fullmatch(value) is None:
        raise ValueError('invalid receipt fingerprint')


def _regular_without_reparse(info):
    # Windows reparse points include more than POSIX-style symbolic links.
    reparse = getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0)
    return (stat.S_ISREG(info.st_mode)
            and not getattr(info, 'st_file_attributes', 0) & reparse)


def _job_fingerprints(job):
    # Validate built-in JSON values before serialization: no user-defined hooks,
    # cycles, floating-point values, or unbounded nesting/strings/containers.
    remaining = [10_000]
    text_bytes = [0]

    def visit(value, depth=0):
        remaining[0] -= 1
        if remaining[0] < 0 or depth > 12:
            raise ValueError('job exceeds receipt fingerprint limits')
        if value is None or type(value) is bool:
            return
        if type(value) is int:
            _integer(value, -(10**14 - 1), 10**14 - 1)
        elif type(value) is str:
            if len(value) > MAX_JOB_BYTES:
                raise ValueError('job text exceeds receipt fingerprint limit')
            text_bytes[0] += len(value.encode('utf-8', errors='strict'))
            if text_bytes[0] > MAX_JOB_BYTES:
                raise ValueError('job text exceeds receipt fingerprint limit')
        elif type(value) is list:
            if len(value) > 10_000:
                raise ValueError('job list exceeds receipt fingerprint limit')
            for item in value:
                visit(item, depth + 1)
        elif type(value) is dict:
            if len(value) > 10_000:
                raise ValueError('job object exceeds receipt fingerprint limit')
            for key, item in value.items():
                if type(key) is not str:
                    raise ValueError('job keys must be strings')
                visit(key, depth + 1)
                visit(item, depth + 1)
        else:
            raise ValueError('job requires ordinary JSON values')

    if type(job) is not dict:
        raise ValueError('job must be an object')
    visit(job)
    prompt = job.get('prompt')
    if type(prompt) is not str or not prompt.strip() or len(prompt) > MAX_PROMPT_BYTES:
        raise ValueError('job requires a nonempty bounded prompt')
    raw_prompt = prompt.encode('utf-8', errors='strict')
    if len(raw_prompt) > MAX_PROMPT_BYTES:
        raise ValueError('prompt exceeds UTF-8 byte limit')
    raw_job = json.dumps(job, ensure_ascii=False, sort_keys=True,
                         separators=(',', ':'), allow_nan=False).encode('utf-8')
    if len(raw_job) > MAX_JOB_BYTES:
        raise ValueError('job exceeds receipt fingerprint limit')
    return {'job_sha256': hashlib.sha256(raw_job).hexdigest(),
            'prompt_sha256': hashlib.sha256(raw_prompt).hexdigest(),
            'prompt_bytes': len(raw_prompt)}


def _finished_details(mode, result):
    if type(result) is not dict:
        raise ValueError('receipt result must be an object')
    status = _member(result.get('status'),
                     {'preview': ('ready', 'blocked'),
                      'inspect': ('inspected', 'blocked'),
                      'execute': ('completed', 'blocked')}[mode])
    network = _boolean(result.get('network_used'))
    reported = _boolean(result.get('server_reported_completion', False))
    possible = _boolean(result.get('generation_may_have_started', status == 'completed'))
    if ((mode == 'preview' and network)
            or (status in ('inspected', 'completed') and not network)
            or reported != (status == 'completed')
            or possible != (status == 'completed')):
        raise ValueError('inconsistent receipt result flags')
    resource_status = None
    if 'resource_guard' in result:
        guard = result['resource_guard']
        if type(guard) is not dict:
            raise ValueError('resource guard summary must be an object')
        resource_status = _member(guard.get('status'),
                                  ('sufficient', 'insufficient', 'unknown'))
        if status != 'blocked' and resource_status != 'sufficient':
            raise ValueError('inconsistent resource admission result')
    details = {'status': status, 'network_used': network,
               'server_reported_completion': reported,
               'generation_may_have_started': possible,
               'response_bytes': None, 'response_sha256': None,
               'prompt_eval_count': None, 'eval_count': None,
               'resource_status': resource_status}
    if status == 'completed':
        response = result.get('response')
        if type(response) is not str or len(response) > MAX_RESPONSE_BYTES:
            raise ValueError('completed receipt requires a bounded response')
        raw = response.encode('utf-8', errors='strict')
        if len(raw) > MAX_RESPONSE_BYTES:
            raise ValueError('response exceeds receipt byte limit')
        details.update(response_bytes=len(raw),
                       response_sha256=hashlib.sha256(raw).hexdigest())
        for key in ('prompt_eval_count', 'eval_count'):
            if key in result:
                details[key] = _integer(result[key], 0, 10_000_000)
    return details


def _failed_details(mode, error):
    if type(error) is not dict:
        raise ValueError('receipt error must be an object')
    stage = _member(error.get('stage', 'unknown'), STAGES)
    before_generation = stage in ('preflight', 'inspection', 'resources')
    possible = _boolean(error.get('generation_may_have_started',
                                  mode == 'execute' and not before_generation))
    retry = _boolean(error.get('retry_performed', False))
    if (retry or (possible and mode != 'execute') or (possible and before_generation)
            or (stage in ('generation', 'postflight')
                and (mode != 'execute' or not possible))):
        raise ValueError('inconsistent receipt failure flags')
    # Deliberately never read or copy error messages or nested provider bodies.
    return {'stage': stage, 'generation_may_have_started': possible,
            'retry_performed': False}


class RunReceipt:
    """Exclusively create a three-transition JSONL file; never resume or overwrite.

    Construction and start() must succeed before the caller performs any HTTP or
    inference. A context manager only closes: exceptions leave an incomplete log
    unless the caller explicitly records a sanitized failure with fail().
    """

    def __init__(self, path, *, mode, job):
        self._mode = _member(mode, MODES)
        fingerprints = _job_fingerprints(job)
        self._identity = dict(fingerprints, schema_version=1,
                              run_id=uuid.uuid4().hex, mode=self._mode)
        self._seq = 0
        self._size = 0
        self._state = 'new'
        self._poisoned = False
        # Windows CRT O_CREAT|O_EXCL can follow a dangling final symlink and
        # create its missing target. lstat rejects the existing directory entry,
        # independent of whether that target exists. Only ENOENT permits create.
        try:
            os.lstat(path)
        except FileNotFoundError:
            pass
        else:
            raise FileExistsError('receipt output path already exists')
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_APPEND
        flags |= getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_BINARY', 0)
        fd = os.open(path, flags, 0o600)
        try:
            opened = os.fstat(fd)
            current = os.lstat(path)
            if (not _regular_without_reparse(opened)
                    or not _regular_without_reparse(current)
                    or (opened.st_dev, opened.st_ino) != (current.st_dev, current.st_ino)):
                # Close below, but never unlink a path another process may own.
                # No receipt bytes have been written yet.
                raise OSError('receipt output changed or is not a regular file')
            self._file = os.fdopen(fd, 'ab', buffering=0)
        except BaseException:
            os.close(fd)
            raise
        try:
            self._append('prepared', {'generation_may_have_started': False})
        except BaseException:
            self.close()
            raise

    def __enter__(self):
        self._usable()
        return self

    def __exit__(self, *_args):
        self.close()

    def _usable(self):
        if self._file.closed or self._poisoned:
            raise ValueError('receipt is closed or a previous write failed')

    def _append(self, event, details):
        self._usable()
        record = dict(self._identity, seq=self._seq, event=event, details=details,
                      recorded_at=datetime.now(timezone.utc).isoformat(
                          timespec='milliseconds').replace('+00:00', 'Z'))
        raw = (json.dumps(record, sort_keys=True, separators=(',', ':'),
                          allow_nan=False) + '\n').encode('utf-8')
        if len(raw) > MAX_RECORD_BYTES or self._size + len(raw) > MAX_RECEIPT_BYTES:
            raise ValueError('receipt size limit exceeded')
        try:
            view = memoryview(raw)
            while view:
                written = self._file.write(view)
                if written is None or written <= 0:
                    raise OSError('receipt write did not progress')
                view = view[written:]
            self._file.flush()
            os.fsync(self._file.fileno())
        except BaseException:
            self._poisoned = True
            raise
        self._seq += 1
        self._size += len(raw)
        self._state = event

    def start(self):
        self._usable()
        if self._state != 'prepared':
            raise ValueError('receipt start requires prepared state')
        self._append('started', {'generation_may_have_started': self._mode == 'execute'})

    def finish(self, result):
        self._usable()
        if self._state != 'started':
            raise ValueError('receipt finish requires started state')
        self._append('finished', _finished_details(self._mode, result))

    def fail(self, error):
        self._usable()
        if self._state != 'started':
            raise ValueError('receipt failure requires started state')
        self._append('failed', _failed_details(self._mode, error))

    def close(self):
        self._file.close()


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate receipt JSON key')
        result[key] = value
    return result


def _json_integer(value):
    if len(value.lstrip('-')) > 14:
        raise ValueError('receipt JSON integer too large')
    return int(value)


def _not_integer(_value):
    raise ValueError('receipt JSON requires finite integers')


def _read(path):
    before = os.lstat(path)
    if not stat.S_ISREG(before.st_mode):
        raise ValueError('receipt input must be a regular file, not a symlink')
    if before.st_size > MAX_RECEIPT_BYTES:
        raise ValueError('receipt input exceeds byte limit')
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0)
    flags |= getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_BINARY', 0)
    fd = os.open(path, flags)
    try:
        opened = os.fstat(fd)
        if (not stat.S_ISREG(opened.st_mode)
                or (before.st_dev, before.st_ino) != (opened.st_dev, opened.st_ino)):
            raise ValueError('receipt file changed while opening')
        if opened.st_size > MAX_RECEIPT_BYTES:
            raise ValueError('receipt input exceeds byte limit')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read(MAX_RECEIPT_BYTES + 1)
        if len(raw) > MAX_RECEIPT_BYTES:
            raise ValueError('receipt input exceeds byte limit')
        return raw
    finally:
        os.close(fd)


def _validate_record(record, seq, identity):
    _keys(record, COMMON)
    _integer(record['schema_version'], 1, 1)
    _integer(record['seq'], seq, seq)
    mode = _member(record['mode'], MODES)
    run_id = record['run_id']
    if type(run_id) is not str or RUN_ID.fullmatch(run_id) is None:
        raise ValueError('invalid receipt run id')
    parsed_id = uuid.UUID(hex=run_id)
    if parsed_id.version != 4 or parsed_id.variant != uuid.RFC_4122:
        raise ValueError('receipt run id must be UUID4')
    _hash(record['job_sha256'])
    _hash(record['prompt_sha256'])
    _integer(record['prompt_bytes'], 1, MAX_PROMPT_BYTES)
    timestamp = record['recorded_at']
    if type(timestamp) is not str or TIMESTAMP.fullmatch(timestamp) is None:
        raise ValueError('invalid receipt UTC timestamp')
    datetime.strptime(timestamp, '%Y-%m-%dT%H:%M:%S.%fZ')
    common = {key: record[key] for key in ('schema_version', 'run_id', 'mode',
                                         'job_sha256', 'prompt_sha256', 'prompt_bytes')}
    if identity is not None and common != identity:
        raise ValueError('receipt identity changed between transitions')
    event = _member(record['event'],
                    ('prepared',) if seq == 0 else ('started',) if seq == 1
                    else ('finished', 'failed'))
    details = record['details']
    if event in ('prepared', 'started'):
        _keys(details, ('generation_may_have_started',))
        possible = _boolean(details['generation_may_have_started'])
        if possible != (event == 'started' and mode == 'execute'):
            raise ValueError('inconsistent receipt start flags')
    elif event == 'failed':
        _keys(details, ('stage', 'generation_may_have_started', 'retry_performed'))
        if _failed_details(mode, details) != details:
            raise ValueError('inconsistent receipt failure')
    else:
        _keys(details, FINISHED)
        status = _member(details['status'],
                         {'preview': ('ready', 'blocked'),
                          'inspect': ('inspected', 'blocked'),
                          'execute': ('completed', 'blocked')}[mode])
        network = _boolean(details['network_used'])
        reported = _boolean(details['server_reported_completion'])
        possible = _boolean(details['generation_may_have_started'])
        if (reported != (status == 'completed') or possible != reported
                or (mode == 'preview' and network)
                or (status in ('inspected', 'completed') and not network)):
            raise ValueError('inconsistent receipt completion flags')
        if details['resource_status'] is not None:
            _member(details['resource_status'], ('sufficient', 'insufficient', 'unknown'))
            if status != 'blocked' and details['resource_status'] != 'sufficient':
                raise ValueError('inconsistent resource admission result')
        if status == 'completed':
            _integer(details['response_bytes'], 0, MAX_RESPONSE_BYTES)
            _hash(details['response_sha256'])
            for key in ('prompt_eval_count', 'eval_count'):
                if details[key] is not None:
                    _integer(details[key], 0, 10_000_000)
        elif any(details[key] is not None for key in (
                'response_bytes', 'response_sha256', 'prompt_eval_count', 'eval_count')):
            raise ValueError('non-generation receipt contains response metadata')
    return common


def summarize_run_receipt(path):
    """Validate one bounded file; no resume, repair, HTTP, or model execution.

    An unterminated final line is an uncommitted tail, even when it contains valid
    JSON. Any malformed newline-terminated record is rejected, including the last.
    """
    raw = _read(path)
    chunks = raw.split(b'\n')
    tail = chunks.pop()
    if len(chunks) > 3 or any(len(chunk) + 1 > MAX_RECORD_BYTES for chunk in chunks):
        raise ValueError('receipt exceeds transition or record limit')
    if len(tail) + 1 > MAX_RECORD_BYTES:
        raise ValueError('receipt tail exceeds record limit')
    records = []
    identity = None
    for seq, chunk in enumerate(chunks):
        try:
            record = json.loads(chunk.decode('utf-8', errors='strict'),
                                object_pairs_hook=_object, parse_int=_json_integer,
                                parse_float=_not_integer, parse_constant=_not_integer)
            identity = _validate_record(record, seq, identity)
        except (ValueError, UnicodeError, RecursionError, OverflowError, TypeError):
            raise ValueError('invalid receipt record') from None
        records.append(record)
    mode = identity['mode'] if identity else None
    terminal = records[-1] if len(records) == 3 and not tail else None
    state = 'incomplete'
    result = None
    possible = None if mode is None else mode == 'execute' and (
        len(records) >= 2 or bool(tail))
    if terminal:
        result = terminal['details']
        state = ('failed' if terminal['event'] == 'failed' else
                 'blocked' if result['status'] == 'blocked' else 'completed')
        possible = result['generation_may_have_started']
    return {'schema_version': 1, 'state': state, 'mode': mode,
            'run_id': identity['run_id'] if identity else None,
            'job_sha256': identity['job_sha256'] if identity else None,
            'prompt_sha256': identity['prompt_sha256'] if identity else None,
            'prompt_bytes': identity['prompt_bytes'] if identity else None,
            'transition_count': len(records), 'truncated_tail': bool(tail),
            'generation_may_have_started': possible, 'result': result,
            'integrity_scope': 'structural_only', 'publisher_verified': False,
            'model_execution_verified': False, 'resources_reserved': False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='explicit local receipt file to summarize')
    args = parser.parse_args(argv)
    try:
        summary = summarize_run_receipt(args.input)
    except (ValueError, OSError):
        print('Invalid or unreadable run receipt; no operation was retried.', file=sys.stderr)
        return 2
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 1 if summary['state'] == 'incomplete' else 0


if __name__ == '__main__':
    raise SystemExit(main())
