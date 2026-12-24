import json
from pathlib import Path
import copy
import threading
import unittest
from unittest.mock import patch
from tools import agent_team

ROOT=Path(__file__).resolve().parents[1]

class ResourceTeam(unittest.TestCase):
    def setUp(self):
        self.jobs=json.loads((ROOT/'examples/team.json').read_text(encoding='utf-8'))
        for job in self.jobs:
            job['resources']={'slots':1}
        self.limits={'slots':1}

    def preview(self, **kw):
        return agent_team.coordinate(self.jobs,preview=True,resource_limits=self.limits,**kw)

    def test_serial_capacity(self):
        with patch.object(agent_team,'run',side_effect=AssertionError):
            r=self.preview(approvals=['evaluate'])
        self.assertEqual(r['waves'],[['context'],['syntax'],['evaluate']])
        self.assertEqual(r['wave_resources'],[{'slots':1}]*3)
        self.assertFalse(r['resource_reservations'])
        self.assertEqual(r['capacity_source'],'declared')
        self.assertNotIn('print(',str(r))

    def test_parallel_capacity(self):
        self.limits['slots']=2
        r=self.preview(approvals=['evaluate'])
        self.assertEqual(r['waves'],[['context','syntax'],['evaluate']])
        self.assertEqual(r['wave_resources'],[{'slots':2},{'slots':1}])
        barrier=threading.Barrier(2,timeout=10)
        original=agent_team.run
        def simultaneous(jobs):
            if jobs[0]['id']!='evaluate':
                barrier.wait()
            return original(jobs)
        with patch.object(agent_team,'run',simultaneous):
            out=agent_team.coordinate(self.jobs,approvals=['evaluate'],resource_limits=self.limits,expected_admission=r['admission_sha256'])
        self.assertTrue(out['all_passed'])
        self.assertEqual(out['admission_sha256'],r['admission_sha256'])

    def test_agent_conflict(self):
        self.limits['slots']=2
        self.jobs[0]['agent']=self.jobs[1]['agent']
        self.assertEqual(self.preview()['waves'],[['context'],['syntax']])

    def test_multi_resource(self):
        self.limits={'slots':2,'ram':10}
        for j in self.jobs:
            j['resources']['ram']=6
        self.assertEqual(self.preview()['waves'],[['context'],['syntax']])

    def test_requires_exact_review(self):
        pin=self.preview(approvals=['evaluate'])['admission_sha256']
        with patch.object(agent_team,'run',side_effect=AssertionError):
            for kwargs in ({},{'expected_admission':'0'*64},{'expected_admission':pin,'cancel':['context']},{'expected_admission':pin,'limit':1}):
                with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                    agent_team.coordinate(self.jobs,approvals=['evaluate'] if 'cancel' not in kwargs and 'limit' not in kwargs else [],resource_limits=self.limits,**kwargs)
            changed=copy.deepcopy(self.jobs)
            changed[0]['title']='Changed'
            with self.assertRaises(ValueError):
                agent_team.coordinate(changed,approvals=['evaluate'],resource_limits=self.limits,expected_admission=pin)
            with self.assertRaises(ValueError):
                agent_team.coordinate(self.jobs,approvals=['evaluate'],resource_limits={'slots':2},expected_admission=pin)

    def test_invalid_resources(self):
        for bad in ({},{'slots':0},{'slots':True},{'other':1},{'slots':2},{'Slots':1},{'slots':1.5}):
            jobs=copy.deepcopy(self.jobs)
            jobs[0]['resources']=bad
            with self.subTest(bad=bad),patch.object(agent_team,'run',side_effect=AssertionError),self.assertRaises(ValueError):
                agent_team.coordinate(jobs,preview=True,resource_limits=self.limits)
        with self.assertRaises(ValueError):
            agent_team.coordinate(self.jobs,preview=True)
        del self.jobs[0]['resources']
        with self.assertRaises(ValueError):
            self.preview()

    def test_gate_cancel_failure(self):
        r=self.preview()
        self.assertEqual(r['jobs']['evaluate']['status'],'approval_required')
        r=self.preview(cancel=['context'],approvals=['evaluate'])
        self.assertEqual(r['jobs']['evaluate']['status'],'blocked')
        self.jobs[0]['arguments']['source']='x ='
        r=self.preview(approvals=['evaluate'])
        out=agent_team.coordinate(self.jobs,approvals=['evaluate'],resource_limits=self.limits,expected_admission=r['admission_sha256'])
        self.assertFalse(out['all_passed'])
        self.assertEqual(out['jobs']['evaluate']['status'],'blocked')

    def test_legacy_shape(self):
        for job in self.jobs:
            del job['resources']
        r=agent_team.coordinate(self.jobs,preview=True)
        self.assertEqual(r['waves'],[['context','syntax']])
        self.assertNotIn('admission_sha256',r)
