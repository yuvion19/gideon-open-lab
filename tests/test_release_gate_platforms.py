"""Regression tests for the required release platform matrix."""
import unittest

from tools.release_gate import require_run


class ReleasePlatformGateTests(unittest.TestCase):
    def setUp(self):
        self.run = dict(id=1, workflow_id=2, head_sha='abc', head_branch='main',
                        status='completed', conclusion='success', event='push', run_attempt=1)
        names = ('validate (ubuntu-latest, 3.10)', 'validate (ubuntu-latest, 3.13)',
                 'validate (windows-latest, 3.10)', 'validate (windows-latest, 3.13)')
        self.jobs = [dict(name=name, run_id=1, head_sha='abc', status='completed',
                          conclusion='success', run_attempt=1) for name in names]

    def check(self):
        require_run('check.yml', 'abc', 2, 1, self.run,
                    dict(jobs=self.jobs, total_count=len(self.jobs)))

    def test_four_required_jobs_pass(self):
        self.check()

    def test_missing_required_job_fails(self):
        self.jobs.pop()
        with self.assertRaises(ValueError):
            self.check()

    def test_macos_cannot_replace_required_job(self):
        self.jobs[-1]['name'] = 'validate (macos-latest, 3.13)'
        with self.assertRaises(ValueError):
            self.check()

    def test_failed_or_wrong_attempt_job_fails(self):
        self.jobs[0]['conclusion'] = 'failure'
        with self.assertRaises(ValueError):
            self.check()
        self.jobs[0]['conclusion'] = 'success'
        self.jobs[0]['run_attempt'] = 2
        with self.assertRaises(ValueError):
            self.check()

    def test_wrong_commit_or_event_fails(self):
        self.run['head_sha'] = 'other'
        with self.assertRaises(ValueError):
            self.check()
        self.run['head_sha'] = 'abc'
        self.run['event'] = 'pull_request'
        with self.assertRaises(ValueError):
            self.check()
