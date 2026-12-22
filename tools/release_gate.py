"""Pure checks for a publisher-supplied pair of GitHub Actions push runs."""
EXPECTED = {
    'check.yml': {f'validate ({os_name}, {v})'
                  for os_name in ('ubuntu-latest','windows-latest','macos-latest')
                  for v in ('3.10','3.13')},
    'sdk.yml': {'wheel (ubuntu-latest)','wheel (windows-latest)'},
}


def require_run(name, sha, workflow_id, run_id, run, page):
    expected = EXPECTED[name]
    if (run['id'] != run_id or run['workflow_id'] != workflow_id or
            run['head_sha'] != sha or run['head_branch'] != 'main' or
            run['event'] != 'push' or run['status'] != 'completed' or
            run['conclusion'] != 'success'):
        raise ValueError('Run does not match the reviewed main commit')
    jobs = page['jobs']
    if (page['total_count'] != len(expected) or len(jobs) != len(expected) or
            {j['name'] for j in jobs} != expected):
        raise ValueError('Unexpected CI matrix')
    for job in jobs:
        if (job['run_id'] != run_id or job['head_sha'] != sha or
                job['status'] != 'completed' or job['conclusion'] != 'success' or
                job['run_attempt'] != run['run_attempt']):
            raise ValueError('Incomplete job or different attempt')
