"""Freeze exact-answer task suites and score supplied results offline."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

if __package__:
    from .paired_benchmark import compare
else:
    from paired_benchmark import compare

MAX_FILE = 2_000_000
MAX_CASES = 256
MAX_TEXT = 20_000
ID = re.compile(r'[a-z0-9][a-z0-9._-]{0,63}\Z', re.ASCII)
SHA = re.compile(r'[0-9a-f]{64}\Z', re.ASCII)


def _fields(obj, keys):
    if type(obj) is not dict or set(obj) != set(keys):
        raise ValueError('unexpected or missing fields')


def _version(obj, keys):
    _fields(obj, keys)
    if type(obj['schema_version']) is not int or obj['schema_version'] != 1:
        raise ValueError('unsupported schema version')


def _rows(value, *, allow_empty=False):
    minimum = 0 if allow_empty else 1
    if type(value) is not list or not minimum <= len(value) <= MAX_CASES:
        raise ValueError('invalid case count')
    return value


def _id(value, seen):
    if type(value) is not str or ID.fullmatch(value) is None or value in seen:
        raise ValueError('invalid or duplicate case ID')
    seen.add(value)
    return value


def _digest(value):
    if type(value) is not str or SHA.fullmatch(value) is None:
        raise ValueError('invalid SHA-256 digest')
    return value


def _text(value, budget, *, nonempty=False):
    if type(value) is not str or len(value) > MAX_TEXT:
        raise ValueError('invalid text')
    raw = value.encode('utf-8', errors='strict')
    if len(raw) > MAX_TEXT or (nonempty and not value.strip()):
        raise ValueError('invalid text length')
    budget[0] -= len(raw)
    if budget[0] < 0:
        raise ValueError('aggregate text budget exceeded')
    return hashlib.sha256(raw).hexdigest()


def _fingerprint(cases):
    raw = json.dumps({'schema_version': 1, 'cases': cases}, sort_keys=True,
                     separators=(',', ':'), ensure_ascii=True).encode('ascii')
    return hashlib.sha256(raw).hexdigest()


def freeze(source):
    """Produce a deterministic digest-only manifest. Review/pin it independently."""
    _version(source, ('schema_version', 'cases'))
    seen, budget, cases = set(), [MAX_FILE], []
    for row in _rows(source['cases']):
        _fields(row, ('id', 'prompt', 'expected'))
        cases.append({'id': _id(row['id'], seen),
                      'prompt_sha256': _text(row['prompt'], budget, nonempty=True),
                      'expected_sha256': _text(row['expected'], budget)})
    cases.sort(key=lambda row: row['id'])
    return {'schema_version': 1, 'cases': cases, 'suite_sha256': _fingerprint(cases)}


def score(manifest, supplied, *, pinned_sha256):
    """Score all frozen cases; compare pairs only where both answers are supplied."""
    _version(manifest, ('schema_version', 'cases', 'suite_sha256'))
    pin = _digest(pinned_sha256)
    cases = _rows(manifest['cases'])
    seen = set()
    for row in cases:
        _fields(row, ('id', 'prompt_sha256', 'expected_sha256'))
        _id(row['id'], seen)
        _digest(row['prompt_sha256'])
        _digest(row['expected_sha256'])
    if [r['id'] for r in cases] != sorted(seen):
        raise ValueError('manifest is not in canonical order')
    if _fingerprint(cases) != pin or _digest(manifest['suite_sha256']) != pin:
        raise ValueError('manifest does not match pinned suite')
    _version(supplied, ('schema_version', 'suite_sha256', 'cases'))
    if _digest(supplied['suite_sha256']) != pin:
        raise ValueError('results do not match pinned suite')
    expected = {r['id']: r for r in cases}
    received, seen, budget = {}, set(), [MAX_FILE]
    for row in _rows(supplied['cases'], allow_empty=True):
        _fields(row, ('id', 'prompt_sha256', 'baseline', 'candidate'))
        key = _id(row['id'], seen)
        if key not in expected or _digest(row['prompt_sha256']) != expected[key]['prompt_sha256']:
            raise ValueError('unknown case or mismatched prompt fingerprint')
        received[key] = {side: None if row[side] is None else _text(row[side], budget)
                         for side in ('baseline', 'candidate')}
    totals = {side: {'observed': 0, 'correct': 0, 'missing': 0}
              for side in ('baseline', 'candidate')}
    pairs = []
    for row in cases:
        answers = received.get(row['id'], {'baseline': None, 'candidate': None})
        for side, answer in answers.items():
            target = totals[side]
            if answer is None:
                target['missing'] += 1
            else:
                target['observed'] += 1
                target['correct'] += answer == row['expected_sha256']
        if all(answer is not None for answer in answers.values()):
            pairs.append({'id': row['id'], 'expected': row['expected_sha256'], **answers})
    # Reuse the existing exact-answer comparator with digests, not plaintext.
    paired = compare(pairs) if pairs else {'n': 0, 'baseline_correct': 0, 'candidate_correct': 0,
                                           'wins': 0, 'losses': 0, 'ties': 0}
    return {'schema_version': 1, 'suite_sha256': pin, 'frozen_cases': len(cases),
            'baseline': totals['baseline'], 'candidate': totals['candidate'],
            'paired': {key: paired[key] for key in ('n', 'baseline_correct', 'candidate_correct',
                                                'wins', 'losses', 'ties')},
            'complete': all(total['missing'] == 0 for total in totals.values()),
            'scope': 'supplied_exact_answers_only', 'model_executed': False,
            'model_execution_verified': False, 'network_used': False,
            'suite_provenance_verified': False}


def _object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError('duplicate JSON key')
        obj[key] = value
    return obj


def _integer(value):
    if len(value) > 10:
        raise ValueError('JSON integer too large')
    return int(value)


def _reject_number(_):
    raise ValueError('unsupported JSON number')


def load(path):
    """Read an explicit bounded regular file; no file paths inside JSON are opened."""
    before = os.lstat(path)
    reparse = getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0)
    def regular(info):
        return (stat.S_ISREG(info.st_mode) and info.st_size <= MAX_FILE
                and not getattr(info, 'st_file_attributes', 0) & reparse)
    if not regular(before):
        raise ValueError('expected bounded regular file')
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    flags |= getattr(os, 'O_BINARY', 0)
    fd = os.open(path, flags)
    try:
        opened = os.fstat(fd)
        if not regular(opened) or (before.st_dev, before.st_ino) != (opened.st_dev, opened.st_ino):
            raise ValueError('input changed while opening')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read(MAX_FILE + 1)
    finally:
        os.close(fd)
    if len(raw) > MAX_FILE:
        raise ValueError('file exceeds limit')
    return json.loads(raw.decode('utf-8', errors='strict'), object_pairs_hook=_object,
                      parse_int=_integer, parse_float=_reject_number,
                      parse_constant=_reject_number)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='operation', required=True)
    make = sub.add_parser('freeze')
    make.add_argument('source', type=Path)
    check = sub.add_parser('score')
    check.add_argument('manifest', type=Path)
    check.add_argument('results', type=Path)
    check.add_argument('--pin', required=True)
    args = parser.parse_args(argv)
    try:
        report = (freeze(load(args.source)) if args.operation == 'freeze' else
                  score(load(args.manifest), load(args.results), pinned_sha256=args.pin))
    except (OSError, ValueError, UnicodeError, RecursionError, OverflowError):
        print('Invalid suite, pin or results; no model executed.', file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return int(args.operation == 'score' and not report['complete'])


if __name__ == '__main__':
    raise SystemExit(main())
