"""Deterministic tests for the local ecosystem; no model or external services."""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from tools.project_plan import plan
from tools.context_optimizer import optimize, measured_cost
from tools.local_memory import Memory
from tools.paired_benchmark import compare
from tools.python_diagnostics import diagnose
from tools.gltf_audit import audit
from tools.chat_export import export_prompt
from tools.install_pack import load_packs
from tools.mcp_local import Server
from tools.skill_router import recommend
ROOT=Path(__file__).resolve().parents[1]

def task(n,**k):return {'id':n,'title':n,**k}

class PlanTests(unittest.TestCase):
    def test_batches(self):
        x=plan([task('b',depends_on=['a']),task('a'),task('c')]);self.assertEqual(x['ready'],['a','c']);self.assertEqual(x['topological_batches'],[['a','c'],['b']]);self.assertFalse(x['executes_tasks'])
    def test_evidence_and_approval(self):
        x=plan([task('a',status='done',evidence='test-id'),task('b',depends_on=['a'],approval_required=True)]);self.assertEqual(x['done'],['a']);self.assertTrue(x['blocked']['b']['approval_required'])
    def test_cycles_and_missing_dependencies(self):
        for ts in ([task('a',depends_on=['b']),task('b',depends_on=['a'])],[task('a',depends_on=['missing'])],[task('a'),task('a')]):
            with self.subTest(ts=ts),self.assertRaises(ValueError):plan(ts)
    def test_false_completion(self):
        for ts in ([task('a',status='done')],[task('a'),task('b',status='done',evidence='x',depends_on=['a'])],[task('a',status='running',approval_required=True)]):
            with self.subTest(ts=ts),self.assertRaises(ValueError):plan(ts)

class ContextTests(unittest.TestCase):
    def test_budget_and_duplicates(self):
        x=optimize([{'id':'a','text':'цель','required':True},{'id':'b','text':'цель'},{'id':'c','text':'long optional'},{'id':'d','text':'x','priority':1}],7);self.assertEqual(x['text'],'цель\n\nx');self.assertEqual(x['characters'],7);self.assertIsNone(x['model_tokens']);self.assertEqual({e['reason'] for e in x['excluded']},{'exact_duplicate','budget'})
    def test_required_fails_closed(self):
        with self.assertRaises(ValueError):optimize([{'id':'x','text':'too big','required':True}],3)
    def test_distinct_versions_retained(self):
        x=optimize([{'id':'a','text':'v1'},{'id':'b','text':'v2'}],20);self.assertEqual(x['selected'],['a','b'])
    def test_cost(self):
        self.assertEqual(measured_cost(1000000,500000,'2','4'),'4')
        with self.assertRaises(ValueError):measured_cost(1,1,'NaN','0')
    def test_invalid_budget(self):
        with self.assertRaises(ValueError):optimize([{'id':'a','text':'x'}],True)

class MemoryTests(unittest.TestCase):
    def test_persistence_and_isolation(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t).resolve()/'notes.sqlite';m=Memory(p);m.add('a','1','100% _test','sample');m.add('b','1','private other','sample');m=Memory(p)
            self.assertEqual([x['id'] for x in m.search('a','%')],['1']);self.assertEqual(m.search('a','private'),[]);self.assertEqual(len(m.search('b')),1);self.assertTrue(m.delete('a','1'));self.assertEqual(m.search('a'),[]);self.assertEqual(len(m.search('b')),1)
    def test_duplicate_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            m=Memory(Path(t).resolve()/'db');m.add('a','1','original','source')
            with self.assertRaises(sqlite3.IntegrityError):m.add('a','1','replacement','source')
            self.assertEqual(m.search('a')[0]['text'],'original')
    def test_invalid_id(self):
        with tempfile.TemporaryDirectory() as t:
            m=Memory(Path(t).resolve()/'db')
            with self.assertRaises(ValueError):m.search('../other')

class ToolTests(unittest.TestCase):
    def test_paired(self):
        rows=[{'id':'1','expected':'yes','baseline':'no','candidate':'yes'},{'id':'2','expected':'yes','baseline':'yes','candidate':'yes'}];r=compare(rows);self.assertEqual((r['wins'],r['losses'],r['ties']),(1,0,1));self.assertFalse(r['model_executed'])
        with self.assertRaises(ValueError):compare(rows+rows)
    def test_diagnostics(self):
        r=diagnose('x=1 # comment  \n');self.assertTrue(r['syntax_ok']);self.assertIn('+x=1 # comment\n',r['patch']);self.assertFalse(r['executed']);self.assertEqual(diagnose('x="  "\n')['patch'],'');self.assertFalse(diagnose('x=')['syntax_ok'])
    def test_gltf(self):
        r=audit({'asset':{'version':'2.0'},'buffers':[{'byteLength':4,'uri':'never-read.bin'}],'bufferViews':[{'buffer':0,'byteLength':5}]});self.assertFalse(r['subset_passed']);self.assertFalse(r['external_resources_read']);self.assertTrue(audit({'asset':{'version':'2.0'}})['subset_passed'])
    def test_gltf_invalid_references(self):
        self.assertFalse(audit({'asset':{'version':'2.0'},'nodes':[{'mesh':True,'children':[0]}]})['subset_passed'])

class MCPTests(unittest.TestCase):
    def test_protocol_subprocess(self):
        def req(i,method,p=None):return {'jsonrpc':'2.0','id':i,'method':method,'params':p or {}}
        data=[req(1,'tools/list'),req(2,'initialize',{'protocolVersion':'2025-11-25','clientInfo':{'name':'test','version':'1'},'capabilities':{}}),{'jsonrpc':'2.0','method':'notifications/initialized'},req(3,'tools/list'),req(4,'tools/call',{'name':'plan_tasks','arguments':{'tasks':[task('a')]}}),req(5,'tools/call',{'name':'optimize_context','arguments':{'blocks':[{'id':'a','text':'x'}],'budget':0}}),req(6,'tools/call',{'name':'read_file','arguments':{'path':'private'}})]
        p=subprocess.run([sys.executable,str(ROOT/'tools/mcp_local.py')],input='\n'.join(map(json.dumps,data))+'\n',text=True,capture_output=True,timeout=10);self.assertEqual(p.returncode,0,p.stderr);rs=[json.loads(line) for line in p.stdout.splitlines()];self.assertEqual(len(rs),6);self.assertIn('error',rs[0]);self.assertEqual({t['name'] for t in rs[2]['result']['tools']},{'suggest_skills','plan_tasks','optimize_context','compare_answers','retrieve_context','route_model'});self.assertEqual(json.loads(rs[3]['result']['content'][0]['text'])['ready'],['a']);self.assertTrue(rs[4]['result']['isError']);self.assertIn('error',rs[5])
    def test_oversized_input(self):
        p=subprocess.run([sys.executable,str(ROOT/'tools/mcp_local.py')],input=b'x'*1000001,timeout=10,capture_output=True);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'')

class ExpansionTests(unittest.TestCase):
    def test_catalog_packs_and_exports(self):
        entries=json.loads((ROOT/'catalog/skills.json').read_text(encoding='utf-8'));self.assertEqual(len(entries),100);self.assertEqual(len(load_packs()),14)
        for pack in load_packs():
            for lang in ('ru','en'):
                self.assertLessEqual(len(export_prompt(pack=pack['name'],lang=lang)),16000)
    def test_new_routes_explicit_titles(self):
        entries=json.loads((ROOT/'catalog/skills.json').read_text(encoding='utf-8'))
        cases=json.loads((ROOT/'examples/router-v10-cases.json').read_text(encoding='utf-8'))
        self.assertEqual(len(cases),120)
        for case in cases:
            with self.subTest(query=case['query']):self.assertEqual(recommend(case['query'],entries)['ranked'][0]['name'],case['expected'])


class WorkflowTests(unittest.TestCase):
    def test_pure_run_and_blocking(self):
        from tools.workflow_runner import run
        a={'id':'a','title':'A','operation':'diagnose_python','arguments':{'source':'x='}}
        b={'id':'b','title':'B','depends_on':['a'],'operation':'diagnose_python','arguments':{'source':'x=1'}}
        r=run([a,b]);self.assertEqual(r['jobs']['a']['status'],'failed');self.assertEqual(r['jobs']['b']['status'],'blocked');self.assertFalse(r['all_passed']);self.assertFalse(r['external_actions'])
        a['arguments']['source']='x=1';r=run([a,b]);self.assertTrue(r['all_passed']);self.assertEqual(r,run([a,b]))
    def test_unknown_operation_rejected_before_execution(self):
        from tools.workflow_runner import run
        with self.assertRaises(ValueError):run([{'id':'x','title':'X','operation':'shell','arguments':{'command':'noop'}}])
    def test_cli_dispatch(self):
        p=subprocess.run([sys.executable,str(ROOT/'tools/lab.py'),'plan',str(ROOT/'examples/project-plan.json')],capture_output=True,text=True,timeout=10);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout)['ready'],['implementation'])
