import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tools import mcp_inventory as mi
from tools.mcp_schemas import TOOLS

ROOT=Path(__file__).resolve().parents[1]

def fixture(name='lookup'):
    return dict(name=name,description='Fixture',
                inputSchema={'type':'object','properties':{}},
                annotations={'readOnlyHint':True,'destructiveHint':False,
                             'openWorldHint':False,'idempotentHint':True})

def policy(result):
    return {'schema_version':1,'server':'demo','pins':[
        {k:r[k] for k in ('name','descriptor_sha256')}
        for r in mi.inventory('demo',result)['tools']]}

class InventoryTests(unittest.TestCase):
    def test_order_and_schema_hash(self):
        a,b=fixture('b'),fixture('a')
        r=mi.inventory('demo',{'tools':[a,b]})
        self.assertEqual([x['name'] for x in r['tools']],['a','b'])
        self.assertEqual(r,mi.inventory('demo',{'tools':[b,a]}))
        self.assertEqual(mi.fingerprint(a),mi.fingerprint(dict(reversed(list(a.items())))))
        self.assertEqual(r['tools'][0]['input_sha256'],r['tools'][1]['input_sha256'])

    def test_reject_bad_descriptors(self):
        for result in ({'tools':[],'nextCursor':'more'},
                       {'tools':[fixture(),fixture()]},
                       {'tools':[dict(fixture(),name='bad path')]},
                       {'tools':[dict(fixture(),inputSchema={'type':'string'})]},
                       {'tools':[dict(fixture(),annotations={'readOnlyHint':1})]},
                       {'tools':[None]},
                       {'tools':[fixture(str(i)) for i in range(257)]}):
            with self.subTest(result_type=str(type(result))),self.assertRaises(ValueError):
                mi.inventory('demo',result)
        with self.assertRaises(ValueError):
            mi.inventory('../bad',{'tools':[]})

    def test_drift(self):
        a=fixture('a')
        b=fixture('b')
        c=fixture('c')
        changed=copy.deepcopy(a)
        changed['inputSchema']['properties']['query']={'type':'string'}
        changed['annotations']['openWorldHint']=True
        d=mi.compare('demo',{'tools':[a,b]},{'tools':[changed,c]})
        self.assertEqual(d['added'],['c'])
        self.assertEqual(d['removed'],['b'])
        self.assertEqual(d['changed'],[dict(name='a',input_changed=True,hints_changed=True)])
        self.assertFalse(d['unchanged'])


    def test_review(self):
        r={'tools':[fixture()]}
        p=policy(r)
        self.assertTrue(mi.review('demo',r,p)['all_pins_match'])
        changed={'tools':[dict(fixture(),description='Changed')]}
        self.assertEqual(mi.review('demo',changed,p)['checks'][0]['status'],'descriptor-changed')
        unknown={'tools':[fixture('new')]}
        v=mi.review('demo',unknown,p)
        self.assertEqual(v['checks'][0]['status'],'unreviewed')
        self.assertEqual(v['missing_pins'],['lookup'])
        for hints in ({},{'readOnlyHint':False,'destructiveHint':False,'openWorldHint':False},
                      {'readOnlyHint':True,'destructiveHint':False,'openWorldHint':True}):
            q={'tools':[dict(fixture(),annotations=hints)]}
            self.assertEqual(mi.review('demo',q,policy(q))['checks'][0]['status'],'effects-require-review')
        self.assertFalse(mi.review('demo',{'tools':[]},policy({'tools':[]}))['all_pins_match'])
        with self.assertRaises(ValueError):
            mi.review('demo',r,dict(p,server='other'))
        with self.assertRaises(ValueError):
            mi.review('demo',r,dict(p,pins=p['pins']*2))

    def test_read_and_cli(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'snapshot.json'
            p.write_text(json.dumps({'tools':[fixture()]}),encoding='utf-8')
            self.assertEqual(len(mi.inventory('demo',mi.read(p))['tools']),1)
            p.write_text('{"tools":[],"tools":[]}',encoding='utf-8')
            with self.assertRaises(ValueError):
                mi.read(p)
            p.write_bytes(b' '* (mi.MAX_BYTES+1))
            with self.assertRaises(ValueError):
                mi.read(p)
            p.write_text('{"private":"not-for-output"}',encoding='utf-8')
            r=subprocess.run([sys.executable,'-m','tools.mcp_inventory','--server','demo','inventory','--file',str(p)],cwd=ROOT,capture_output=True,text=True,timeout=10)
            self.assertEqual(r.returncode,2)
            self.assertNotIn('not-for-output',r.stderr+r.stdout)

    def test_builtin(self):
        r=subprocess.run([sys.executable,'-m','tools.mcp_inventory','--server','demo','inventory','--builtin'],cwd=ROOT,capture_output=True,text=True,timeout=10)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)['tools'],mi.inventory('demo',{'tools':TOOLS})['tools'])

    def test_stdio_tools_list(self):
        requests=[
            {'jsonrpc':'2.0','id':1,'method':'initialize','params':{
                'protocolVersion':'2025-11-25','capabilities':{},
                'clientInfo':{'name':'inventory-test','version':'1'}}},
            {'jsonrpc':'2.0','method':'notifications/initialized'},
            {'jsonrpc':'2.0','id':2,'method':'tools/list'},
        ]
        wire=''.join(json.dumps(x)+'\n' for x in requests)
        proc=subprocess.run([sys.executable,'-m','tools.mcp_local'],
                            cwd=ROOT,input=wire,capture_output=True,text=True,timeout=10)
        self.assertEqual(proc.returncode,0,proc.stderr)
        replies=[json.loads(line) for line in proc.stdout.splitlines()]
        self.assertEqual([x['id'] for x in replies],[1,2])
        result=replies[1]['result']
        self.assertEqual(mi.inventory('demo',result),mi.inventory('demo',{'tools':TOOLS}))
        self.assertEqual(len(result['tools']),6)
        self.assertTrue(mi.review('demo',result,policy(result))['all_pins_match'])


if __name__=='__main__':
    unittest.main()
