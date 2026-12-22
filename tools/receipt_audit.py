"""Summarize explicit GIDEON run receipts without revealing their contents."""
import argparse
import json
from pathlib import Path
import sys

MAX_FILES = 64
STATES = ('completed', 'blocked', 'failed', 'incomplete')
MODES = ('preview', 'inspect', 'execute', 'unknown')


def audit_receipts(paths, *, reader=None):
    """Use the existing bounded validator; never scan directories or retry runs.

    Reject repeated run IDs rather than counting a copied or conflicting receipt
    twice. Unidentified incomplete receipts cannot be deduplicated and are
    counted only as files. All reporting is aggregate, with no paths or hashes.
    A server-reported completion is not proof of actual model execution.
    """
    if not isinstance(paths, (tuple, list)) or not 1 <= len(paths) <= MAX_FILES:
        raise ValueError('provide 1 to 64 explicit receipt paths')
    if reader is None:
        if __package__:
            from .run_receipt import summarize_run_receipt as reader
        else:
            from run_receipt import summarize_run_receipt as reader
    outcomes = {mode: {state: 0 for state in STATES} for mode in MODES}
    seen = set()
    unidentified = reported = uncertain = 0
    tokens = {key: {'known_runs': 0, 'sum': 0}
              for key in ('prompt_eval_count', 'eval_count')}
    for path in paths:
        summary = reader(path)
        state = summary['state']
        mode = summary['mode'] or 'unknown'
        run_id = summary['run_id']
        if run_id is None:
            unidentified += 1
        else:
            if run_id in seen:
                raise ValueError('repeated receipt run ID')
            seen.add(run_id)
        outcomes[mode][state] += 1
        if mode == 'execute' and state in ('failed', 'incomplete'):
            uncertain += summary['generation_may_have_started'] is not False
        if mode == 'execute' and state == 'completed':
            result = summary['result']
            if result['server_reported_completion'] is True:
                reported += 1
                for key in tokens:
                    value = result[key]
                    if value is not None:
                        tokens[key]['known_runs'] += 1
                        tokens[key]['sum'] += value
    issues = sum(by_state[s] for by_state in outcomes.values()
                 for s in ('blocked', 'failed', 'incomplete'))
    return {'schema_version': 1, 'files': len(paths),
            'identified_runs': len(seen), 'unidentified_files': unidentified,
            'outcomes': outcomes, 'noncompleted_files': issues,
            'server_reported_completions': reported,
            'identified_execute_failures_or_incomplete_maybe_started': uncertain,
            'server_reported_token_counts': tokens,
            'integrity_scope': 'structural_only', 'model_execution_verified': False,
            'publisher_verified': False, 'retry_performed': False,
            'network_used': False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipts', type=Path, nargs='+')
    args = parser.parse_args(argv)
    try:
        report = audit_receipts(args.receipts)
    except (OSError, ValueError, UnicodeError, RecursionError):
        print('Invalid, duplicate or unreadable receipt; no run retried.', file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return int(report['noncompleted_files'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())
