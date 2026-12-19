"""Install the exact built wheel into a temporary environment and test outside source."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import venv

SMOKE = r'''
import json, subprocess, sys
from pathlib import Path
import gideon_open_lab as g
r=g.doctor(); assert r['ok'] and r['resources']['skills']==100 and r['resources']['packs']==14
assert g.get_skill('hyperflow','ru').startswith('---\n')
assert 'Моя задача' in g.make_prompt(['hyperflow'],lang='ru')
assert g.retrieve_context([{'id':'demo','text':'Москва'}], 'москва')['hits'][0]['source_id']=='demo'
assert g.plan_tasks([{'id':'a','title':'Example'}])['ready']==['a']
payload={'models':[{'id':'demo-installed','location':'local','availability':'available',
    'capabilities':['text'],'context_tokens':1000,'max_output_tokens':200,
    'ram_mib':64,'vram_mib':0,'input_microusd_per_million':0,
    'output_microusd_per_million':0,'priority':0}],
    'request':{'capabilities':['text'],'input_tokens':100,'max_output_tokens':50,
    'available_ram_mib':256,'available_vram_mib':0,'max_cost_microusd':0,
    'allow_remote':False,'allow_paid':False,'policy':'local_first'}}
expected=g.route_model(**payload); assert expected['selected']=='demo-installed'
jobs=[{'id':'route','title':'Plan only','operation':'route_model','arguments':payload},
      {'id':'retrieve','title':'Retrieve explicit text','depends_on':['route'],
       'operation':'retrieve_context','arguments':{'documents':[{'id':'demo','text':'Москва'}],
       'query':'москва','limit':1,'budget':1000}}]
jobs.extend([
    {'id':'diagnose','title':'Static diagnosis','operation':'diagnose_python','arguments':{'source':'x=1'}},
    {'id':'gltf','title':'glTF subset','operation':'audit_gltf','arguments':{'doc':{'asset':{'version':'2.0'}}}},
    {'id':'context','title':'Context budget','operation':'optimize_context','arguments':{'blocks':[{'id':'demo','text':'test'}],'budget':20}},
    {'id':'compare','title':'Exact comparison','operation':'compare_answers','arguments':{'cases':[{'id':'demo','expected':'yes','baseline':'no','candidate':'yes'}]}},
])
assert g.run_workflow(jobs)['all_passed']
folder=Path(sys.executable).parent
suffix='.exe' if sys.platform=='win32' else ''
p=subprocess.run([str(folder/('gideon'+suffix)), 'doctor'],capture_output=True,check=True,timeout=30)
assert json.loads(p.stdout)['ok']
source=Path.cwd()/'model-input.json';source.write_text(json.dumps(payload),encoding='utf-8')
p=subprocess.run([str(folder/('gideon'+suffix)), 'model-route',str(source)],capture_output=True,check=True,timeout=30)
assert json.loads(p.stdout)==expected
messages=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'sdk-smoke','version':'1'}}},{'jsonrpc':'2.0','method':'notifications/initialized'},{'jsonrpc':'2.0','id':2,'method':'tools/list'},{'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'plan_tasks','arguments':{'tasks':[{'id':'a','title':'Test'}]}}},
{'jsonrpc':'2.0','id':4,'method':'tools/call','params':{'name':'retrieve_context','arguments':jobs[1]['arguments']}},
{'jsonrpc':'2.0','id':5,'method':'tools/call','params':{'name':'route_model','arguments':payload}}]
p=subprocess.run([str(folder/('gideon-mcp'+suffix))],input=('\n'.join(map(json.dumps,messages))+'\n').encode(),capture_output=True,timeout=20,check=True)
a=list(map(json.loads,p.stdout.splitlines())); assert len(a)==5 and {t['name'] for t in a[1]['result']['tools']}=={'suggest_skills','plan_tasks','optimize_context','compare_answers','retrieve_context','route_model'}
assert all(not response['result']['isError'] for response in a[2:])
assert json.loads(a[3]['result']['content'][0]['text'])['hits'][0]['source_id']=='demo'
assert json.loads(a[4]['result']['content'][0]['text'])==expected
payload['models'][0]['context_tokens']=32
assert not g.run_workflow(jobs)['all_passed']
assert g.run_workflow(jobs)['jobs']['retrieve']['status']=='blocked'
source.write_text(json.dumps(payload),encoding='utf-8')
p=subprocess.run([str(folder/('gideon'+suffix)), 'model-route',str(source)],capture_output=True,timeout=30)
assert p.returncode==1 and json.loads(p.stdout)['status']=='no_eligible_model'
payload['models'][0]['context_tokens']=1000
local_job=dict(payload, bindings=[{'id':'demo-installed','name':'demo:latest','digest':'a'*64}], prompt='Hello',context_tokens=512)
assert g.plan_local(local_job)['status']=='ready'
try:
    g.generate_local(local_job)
except ValueError:
    pass
else:
    raise AssertionError('missing confirmation accepted')
source.write_text(json.dumps(local_job),encoding='utf-8')
p=subprocess.run([str(folder/('gideon-local-infer'+suffix)),str(source)],capture_output=True,check=True,timeout=30)
assert json.loads(p.stdout)==g.plan_local(local_job)
print('PASS: installed wheel API, model-route CLI, six-operation workflow, subprocess MCP retrieval/routing and local inference dry-run; no model calls')
'''

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('wheelhouse',type=Path);a=p.parse_args()
    wheels=list(a.wheelhouse.resolve().glob('*.whl'))
    if len(wheels)!=1:p.exit(2,'Expected one wheel\n')
    with tempfile.TemporaryDirectory(prefix='openlab-wheel-test-') as d:
        folder=Path(d);env=folder/'venv';venv.EnvBuilder(with_pip=True).create(env)
        executable=env/('Scripts/python.exe' if sys.platform=='win32' else 'bin/python')
        subprocess.run([str(executable),'-m','pip','install','--no-index','--no-deps','--disable-pip-version-check',str(wheels[0])],check=True,cwd=folder,timeout=90)
        subprocess.run([str(executable),'-I','-c',SMOKE],check=True,cwd=folder,timeout=90)
    return 0
if __name__=='__main__':raise SystemExit(main())
