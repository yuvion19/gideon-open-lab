"""Install the exact built wheel into a temporary environment and test outside source."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import venv

SMOKE = r'''
import json, subprocess, sys, threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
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
for command in ['install','team','token-plan','measure','hub','doctor','suite','memory','memory-transfer','glb','receipt-audit']:
    binary=folder/('gideon-'+command+suffix)
    subprocess.run([str(binary),'--help'],check=True,capture_output=True,timeout=10)
# Verify resource-aware execution through the installed entry point.
teamfile=Path.cwd()/'team-resource-input.json'
capsfile=Path.cwd()/'team-resource-capacities.json'
teamfile.write_text(json.dumps([{'id':'one','title':'Example one','operation':'diagnose_python',
    'arguments':{'source':'x=1'},'agent':'first','resources':{'slots':1}},
    {'id':'two','title':'Example two','operation':'diagnose_python',
    'arguments':{'source':'x=2'},'agent':'second','resources':{'slots':1}}]),encoding='utf-8')
capsfile.write_text(json.dumps({'slots':2}),encoding='utf-8')
team=[str(folder/('gideon-team'+suffix)),str(teamfile),'--resource-policy',str(capsfile),'--workers','2']
preview=json.loads(subprocess.check_output(team,timeout=20))
assert preview['waves']==[['one','two']] and preview['wave_resources']==[{'slots':2}]
executed=json.loads(subprocess.check_output(team+['--run','--expect-admission',preview['admission_sha256']],timeout=20))
assert executed['all_passed'] and not executed['external_actions']
bad=subprocess.run(team+['--run','--expect-admission','0'*64],capture_output=True,timeout=20)
assert bad.returncode==2 and not bad.stdout
sample=subprocess.run([str(folder/('gideon-install'+suffix)),'code-review','hyperflow','--target','local-skills'],capture_output=True,check=True,timeout=10)
assert json.loads(sample.stdout)['count']==2 and not Path('local-skills').exists()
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
for operation in (g.inspect_local, g.generate_local):
    try:
        operation(local_job)
    except ValueError:
        pass
    else:
        raise AssertionError('missing confirmation accepted')
source.write_text(json.dumps(local_job),encoding='utf-8')
p=subprocess.run([str(folder/('gideon-local-infer'+suffix)),str(source)],capture_output=True,check=True,timeout=30)
assert json.loads(p.stdout)==g.plan_local(local_job)
# Native collection is real; unknown scope is valid and must stay explicit.
p=subprocess.run([str(folder/('gideon-resources'+suffix))],capture_output=True,check=True,timeout=30)
resources=json.loads(p.stdout)
assert resources['schema_version']==1 and resources['network_used'] is False
assert resources['gpu']['status']=='not_requested' and resources['resources_reserved'] is False
assert resources['ram']['status'] in {'ok','unknown'}
budget=g.evaluate_resource_budget({'ram_mib':64,'vram_mib':0}, resources,
    now_utc=datetime.now(timezone.utc).isoformat())
assert budget['status'] in {'sufficient','insufficient','unknown'} and budget['fit_verified'] is False
assert g.observe_local_resources()['network_used'] is False
preview_receipt=Path.cwd()/'preview.jsonl'
p=subprocess.run([str(folder/('gideon-local-infer'+suffix)),str(source),'--report',str(preview_receipt)],
    capture_output=True,check=True,timeout=30)
assert json.loads(p.stdout)['status']=='ready'
p=subprocess.run([str(folder/('gideon-receipt'+suffix)),str(preview_receipt)],
    capture_output=True,check=True,timeout=30)
summary=json.loads(p.stdout)
assert summary==g.summarize_run_receipt(preview_receipt)
assert summary['state']=='completed' and summary['result']['status']=='ready'
assert summary['generation_may_have_started'] is False and summary['integrity_scope']=='structural_only'
assert local_job['prompt'] not in preview_receipt.read_text(encoding='utf-8')
# Exercise the installed CLI's HTTP boundary, with synthetic metadata only.
calls=[]
replies={
    '/api/tags': {'models':[{'name':'demo:latest','model':'demo:latest','digest':'a'*64,'size':2048}]},
    '/api/show': {'details':{'format':'gguf'},'capabilities':['completion'],
                  'model_info':{'general.architecture':'demo','demo.context_length':1000}},
    '/api/ps': {'models':[{'name':'demo:latest','model':'demo:latest','digest':'a'*64,
                          'size':4096,'size_vram':0,'context_length':512}]},
}
class MetadataHandler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def dispatch(self):
        raw=self.rfile.read(int(self.headers.get('Content-Length','0')))
        calls.append((self.command,self.path,json.loads(raw) if raw else None))
        response=json.dumps(replies.get(self.path,{'error':'unexpected endpoint'})).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(response)))
        self.end_headers(); self.wfile.write(response)
    do_GET=do_POST=dispatch
server=ThreadingHTTPServer(('127.0.0.1',0),MetadataHandler)
thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':0.01},daemon=True)
thread.start()
try:
    inspection_receipt=Path.cwd()/'inspection.jsonl'
    p=subprocess.run([str(folder/('gideon-local-infer'+suffix)),str(source),'--inspect',
        '--confirm-local-only','--port',str(server.server_port),'--report',str(inspection_receipt)],
        capture_output=True,check=True,timeout=30)
    observed=json.loads(p.stdout)
    assert observed['status']=='inspected' and observed['model_executed'] is False
    assert observed['memory_verified'] is False and observed['server_local_only_verified'] is False
    assert observed['observation']=={'installed_size_bytes':2048,'architecture_context_tokens':1000,
        'loaded':True,'loaded_context_tokens':512,'loaded_size_bytes':4096,'loaded_vram_bytes':0}
    assert calls==[('GET','/api/tags',None),('POST','/api/show',{'model':'demo:latest','verbose':False}),('GET','/api/ps',None)]
    assert local_job['prompt'] not in json.dumps(calls)
    inspection_summary=g.summarize_run_receipt(inspection_receipt)
    assert inspection_summary['state']=='completed' and inspection_summary['result']['status']=='inspected'
    assert inspection_summary['generation_may_have_started'] is False
    assert local_job['prompt'] not in inspection_receipt.read_text(encoding='utf-8')
    # Existing receipt is rejected before any second HTTP request sequence.
    p=subprocess.run([str(folder/('gideon-local-infer'+suffix)),str(source),'--inspect',
        '--confirm-local-only','--port',str(server.server_port),'--report',str(inspection_receipt)],
        capture_output=True,timeout=30)
    assert p.returncode==2 and len(calls)==3
finally:
    server.shutdown(); server.server_close(); thread.join(2)
print('PASS: installed wheel API, CLI, six-operation workflow, subprocess MCP, native resource observation, receipt lifecycle and actual loopback metadata inspection against a fake provider; no model inference')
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
