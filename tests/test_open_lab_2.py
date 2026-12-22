"""Offline v2 regression tests. No models or provider accounts are involved."""
import base64
import copy
import json
from pathlib import Path
import sqlite3
import struct
import tempfile
import threading
import unittest
from unittest.mock import patch

from tools import agent_team, asset_3d as glb, release_gate
from tools.measure_runs import report
from tools.local_memory import Memory
from tools.memory_transfer import import_notes, export_notes
from tools.install_selected import selected
from tools.model_hub import shortlist
from tools.project_doctor import examine
from tools.skill_router import recommend, near
from tools.lab import COMMANDS

ROOT=Path(__file__).resolve().parents[1]
NOW='2026-01-01T10:00:00+00:00'


def data(path):
    return json.loads((ROOT/path).read_text(encoding='utf-8'))


class TokenPlan(unittest.TestCase):
    def setUp(self):
        from tools.token_plan import pack
        self.pack=pack
        self.example=data('examples/token-plan.json')

    def test_best_set(self):
        result=self.pack(self.example)
        self.assertEqual(result['selected'],['goal','api','tests'])
        self.assertEqual(result['remaining_tokens'],0)
        self.assertNotIn('Synthetic goal',str(result))

    def test_repeated_requirement(self):
        self.example['messages'][2]['required']=True
        self.example['messages'][4]['required']=True
        self.assertEqual(self.pack(self.example)['selected'],['goal','api','repeat'])

    def test_insufficient_budget(self):
        self.example['window']=501
        with self.assertRaises(ValueError):
            self.pack(self.example)

    def test_missing_counts(self):
        self.example['messages'][2]['tokens']=None
        with self.assertRaises(ValueError):
            self.pack(self.example)

    def test_conflicting_duplicates(self):
        self.example['messages'][-1]['tokens']=251
        with self.assertRaises(ValueError):
            self.pack(self.example)


class Metrics(unittest.TestCase):
    def setUp(self):
        self.rows=data('examples/measurements.json')

    def test_paired_coverage(self):
        r=report(self.rows)
        self.assertEqual((r['tokens']['reduction'],r['tokens']['unknown_pairs']),(450,1))
        self.assertEqual(r['usd']['baseline'],'0.003625')
        self.assertEqual(r['usd']['reduction'],'0.001200')
        self.assertEqual(r['ms']['reduction'],-10)
        self.assertEqual(r['quality']['wins'],1)
        self.assertNotIn('synthetic-1',str(r))

    def test_missing_prices(self):
        self.rows[0]['baseline']['rates_usd_million']=None
        r=report(self.rows)
        self.assertIsNone(r['usd']['candidate'])
        self.assertEqual(r['ms']['paired'],2)

    def test_duplicate_cases(self):
        with self.assertRaises(ValueError):
            report(self.rows+self.rows)

    def test_bad_measurements(self):
        for k,v in [('cached',1200),('ms',True),('input',-1),('rates_usd_million',['0','1','NaN'])]:
            rows=copy.deepcopy(self.rows)
            rows[0]['candidate'][k]=v
            with self.subTest(k=k),self.assertRaises(ValueError):
                report(rows)

    def test_zero_rate(self):
        self.rows[0]['baseline']['rates_usd_million']=['0','0','0']
        self.assertIsNone(report(self.rows)['usd']['reduction_pct'])


class Team(unittest.TestCase):
    def setUp(self):
        self.jobs=data('examples/team.json')

    def test_approval(self):
        out=agent_team.coordinate(self.jobs)
        self.assertEqual(out['jobs']['evaluate']['status'],'approval_required')
        self.assertTrue(agent_team.coordinate(self.jobs,approvals=['evaluate'])['all_passed'])
        self.assertNotIn('print(',str(out))

    def test_preview(self):
        with patch.object(agent_team,'run',side_effect=AssertionError):
            result=agent_team.coordinate(self.jobs,preview=True)
            self.assertFalse(result['all_passed'])

    def test_cancel_blocks_children(self):
        out=agent_team.coordinate(self.jobs,cancel=['context'],approvals=['evaluate'])
        self.assertEqual(out['jobs']['evaluate']['blocked_by'],['context'])
        self.assertEqual(out['jobs']['syntax']['status'],'passed')

    def test_failed_prerequisite(self):
        self.jobs[0]['arguments']['source']='x ='
        out=agent_team.coordinate(self.jobs,approvals=['evaluate'])
        self.assertEqual(out['jobs']['evaluate']['status'],'blocked')

    def test_one_worker_per_agent(self):
        self.jobs[0]['agent']=self.jobs[1]['agent']
        out=agent_team.coordinate(self.jobs,approvals=['evaluate'])
        self.assertEqual(list(map(len,out['waves'])),[1,1,1])

    def test_real_concurrency(self):
        original=agent_team.run
        barrier=threading.Barrier(2,timeout=10)
        def simultaneous(jobs):
            barrier.wait()
            return original(jobs)
        with patch.object(agent_team,'run',simultaneous):
            self.assertTrue(agent_team.coordinate(self.jobs[:2])['all_passed'])

    def test_checked_before_run(self):
        for bad in [dict(operation='shell'),dict(depends_on=['evaluate']),dict(agent='../../other')]:
            jobs=copy.deepcopy(self.jobs)
            jobs[1].update(bad)
            with self.subTest(bad=bad),patch.object(agent_team,'run',side_effect=AssertionError),self.assertRaises(ValueError):
                agent_team.coordinate(jobs)


class Hub(unittest.TestCase):
    def setUp(self):
        self.data=data('examples/model-routing.json')
        self.sample={'schema_version':1,'observed_at':NOW,'network_used':False,'resources_reserved':False,
                     'ram':dict(status='ok',total_mib=8192,available_mib=5000,source='test_fixture',
                                scope='client_process_environment',reason=None),
                     'gpu':dict(status='not_requested',devices=[],source='not_requested',reason=None)}

    def test_enforced_policy(self):
        self.data['request'].update(allow_remote=True,allow_paid=True,max_cost_microusd=10**10)
        out=shortlist(self.data)
        self.assertEqual([x['id'] for x in out['ranked']],['demo-local-text'])
        self.assertFalse(out['model_executed'])
        self.assertTrue(self.data['request']['allow_paid'])

    def test_unknown_memory(self):
        out=shortlist(self.data,{},NOW)
        self.assertFalse(out['ranked'])
        self.assertIsNone(out['selected'])

    def test_conservative_reserve(self):
        self.assertEqual(shortlist(self.data,self.sample,NOW)['selected'],'demo-local-text')
        self.sample['ram']['available_mib']=4200
        out=shortlist(self.data,self.sample,NOW)
        self.assertIsNone(out['selected'])
        self.assertEqual(out['status'],'no_eligible_model')
        self.assertTrue(out['rejected'])

    def test_stale(self):
        out=shortlist(self.data,self.sample,'2026-01-01T10:01:00+00:00')
        self.assertIsNone(out['selected'])

    def test_unknown_gpu_is_not_free_memory(self):
        self.data['models'][0]['vram_mib']=1
        self.assertIsNone(shortlist(self.data,self.sample,NOW)['selected'])


class Files(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base=Path(temp.name).resolve()
        self.old=self.base/'before.db'
        self.new=self.base/'after.db'
        self.out=self.base/'notes.json'

    def test_unicode_search(self):
        m=Memory(self.old)
        m.add('a','1','Проверка Модели_1','demo')
        self.assertEqual(len(m.search('a','модели_1')),1)
        self.assertFalse(m.search('a','%'))

    def test_private_transfer(self):
        m=Memory(self.old)
        m.add('a','1','решение','review')
        m.add('b','2','other','unrelated')
        self.assertEqual(export_notes(self.old,'a',self.out)['exported'],1)
        self.assertNotIn('other',self.out.read_text(encoding='utf-8'))
        self.assertFalse(import_notes(self.new,'a',self.out)['applied'])
        self.assertFalse(self.new.exists())
        import_notes(self.new,'a',self.out,True)
        self.assertEqual(m.search('a'),Memory(self.new).search('a'))
        with self.assertRaises(FileExistsError):
            export_notes(self.old,'a',self.out)

    def test_transfer_atomic(self):
        m=Memory(self.old)
        m.add('a','1','one','demo')
        m.add('a','2','two','demo')
        export_notes(self.old,'a',self.out)
        Memory(self.new).add('a','2','original','demo')
        with self.assertRaises(sqlite3.IntegrityError):
            import_notes(self.new,'a',self.out,True)
        self.assertEqual([r['text'] for r in Memory(self.new).search('a')],['original'])

    def test_no_cross_project(self):
        Memory(self.old).add('a','1','x','test')
        export_notes(self.old,'a',self.out)
        with self.assertRaises(ValueError):
            import_notes(self.new,'b',self.out,True)
        self.assertFalse(self.new.exists())

    def test_invalid_export(self):
        with self.assertRaises(ValueError):
            export_notes(self.old,'a',self.out)
        self.assertFalse(self.old.exists())

    def test_install_preview(self):
        target=self.base/'test'
        result=selected(['hyperflow','hyperflow'],['starter'],target,lang='ru')
        self.assertEqual(len(set(result['skills'])),result['count'])
        self.assertFalse(target.exists())
        selected(['hyperflow','hyperflow'],['starter'],target,'ru',True)
        self.assertEqual((target/'hyperflow'/'SKILL.md').read_bytes(),(ROOT/'skills/hyperflow/SKILL.ru.md').read_bytes())

    def test_preflight_prevents_partial_writes(self):
        (self.base/'code-review').mkdir()
        with self.assertRaises(FileExistsError):
            selected(['hyperflow','code-review'],[],self.base,apply=True)
        self.assertFalse((self.base/'hyperflow').exists())

    def test_doctor(self):
        (self.base/'broken.py').write_text('x=\n',encoding='utf-8')
        (self.base/'a.json').write_text('{"k":1,"k":2}',encoding='utf-8')
        (self.base/'README.md').write_text('[test](unknown.md)',encoding='utf-8')
        (self.base/'text.py').write_bytes(b'raise RuntimeError("private") # demo  \n')
        (self.base/'.env').write_text('private',encoding='utf-8')
        output=examine(self.base)
        self.assertEqual(len(output['issues']),4)
        self.assertNotIn('private',str(output))
        self.assertEqual(len(examine(self.base,True)['patches']),1)
        self.assertEqual((self.base/'text.py').read_bytes(),b'raise RuntimeError("private") # demo  \n')

    def test_doctor_empty(self):
        self.assertFalse(examine(self.base)['passed'])


class Assets(unittest.TestCase):
    def setUp(self):
        # Synthetic, structurally valid texture container with two equal 1x1 PNGs.
        png=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')
        self.n=len(png)
        aligned=png+b'\0'*(-len(png)%4)
        binary=aligned*2+b'ABCD'
        self.doc={'asset':{'version':'2.0'},'buffers':[{'byteLength':len(binary)}],
                  'bufferViews':[dict(buffer=0,byteOffset=i*len(aligned),byteLength=len(png)) for i in range(2)]
                                +[dict(buffer=0,byteOffset=2*len(aligned),byteLength=4)],
                  'images':[dict(bufferView=i,mimeType='image/png') for i in range(2)],
                  'textures':[dict(source=0),dict(source=1)]}
        self.body=binary
        self.raw=glb.encode(self.doc,binary)

    def test_texture_dedup_and_following_view(self):
        small,count=glb.compact(self.raw)
        self.assertLess(len(small),len(self.raw))
        self.assertEqual(count,1)
        doc,b=glb.parse(small)
        for before,after in zip(self.doc['bufferViews'],doc['bufferViews']):
            x,y=before['byteOffset'],after['byteOffset']
            n=before['byteLength']
            self.assertEqual(self.body[x:x+n],b[y:y+n])
        self.assertEqual(glb.inspect(small)['textures'],2)

    def test_header_bounds(self):
        for bad in [b'',self.raw[:-1],b'BAD!'+self.raw[4:],self.raw[:12]+struct.pack('<I',3)+self.raw[16:]]:
            with self.assertRaises(ValueError):
                glb.inspect(bad)

    def test_extensions_not_repacked(self):
        self.doc['extensionsUsed']=['TEST_unknown']
        with self.assertRaises(ValueError):
            glb.compact(glb.encode(self.doc,self.body))

    def test_no_external_reads(self):
        self.doc['images'][0]={'uri':'external.png'}
        raw=glb.encode(self.doc,self.body)
        self.assertFalse(glb.inspect(raw)['external_resources_read'])
        with self.assertRaises(ValueError):
            glb.compact(raw)

    def test_invalid_texture(self):
        self.doc['textures'][0]['source']=10
        with self.assertRaises(ValueError):
            glb.inspect(glb.encode(self.doc,self.body))


class Routing(unittest.TestCase):
    def test_one_edit(self):
        for word in ('repositry','repositroy','repositorry','reposatory'):
            self.assertTrue(near(word,'repository'))
        self.assertFalse(near('random','repository'))

    def test_english_russian(self):
        entries=data('catalog/skills.json')
        for q in ['Проверь репозитроий','Review this repositroy']:
            r=recommend(q,entries)
            self.assertEqual(r['ranked'][0]['name'],'repository-onboarding')
            self.assertIn('≈',str(r['ranked'][0]['cues']))
            self.assertFalse(r['automatic_action'])

    def test_supported_commands(self):
        self.assertGreaterEqual(len(COMMANDS),37)
        for path in COMMANDS.values():
            self.assertTrue((ROOT/'tools'/path).is_file())


class Release(unittest.TestCase):
    def setUp(self):
        self.run=dict(id=1,workflow_id=2,head_sha='abc',head_branch='main',status='completed',
                      conclusion='success',event='push',run_attempt=1)
        self.jobs=[dict(run_id=1,head_sha='abc',status='completed',run_attempt=1,
                        conclusion='success',name=k) for k in sorted(release_gate.EXPECTED['sdk.yml'])]

    def check_run(self):
        release_gate.require_run('sdk.yml','abc',2,1,self.run,dict(jobs=self.jobs,total_count=len(self.jobs)))

    def test_gate(self):
        self.check_run()
        self.jobs.pop()
        with self.assertRaises(ValueError):
            self.check_run()

    def test_bad_job(self):
        for field,value in [('run_attempt',2),('head_sha','other'),('conclusion','skipped'),('status','queued')]:
            saved=self.jobs[0][field]
            self.jobs[0][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                self.check_run()
            self.jobs[0][field]=saved

    def test_mismatch(self):
        self.run['event']='pull_request'
        with self.assertRaises(ValueError):
            self.check_run()
