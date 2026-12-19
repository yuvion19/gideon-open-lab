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
folder=Path(sys.executable).parent
suffix='.exe' if sys.platform=='win32' else ''
p=subprocess.run([str(folder/('gideon'+suffix)), 'doctor'],capture_output=True,check=True,timeout=30)
assert json.loads(p.stdout)['ok']
messages=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'sdk-smoke','version':'1'}}},{'jsonrpc':'2.0','method':'notifications/initialized'},{'jsonrpc':'2.0','id':2,'method':'tools/list'},{'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'plan_tasks','arguments':{'tasks':[{'id':'a','title':'Test'}]}}}]
p=subprocess.run([str(folder/('gideon-mcp'+suffix))],input=('\n'.join(map(json.dumps,messages))+'\n').encode(),capture_output=True,timeout=20,check=True)
a=list(map(json.loads,p.stdout.splitlines())); assert len(a)==3 and {t['name'] for t in a[1]['result']['tools']}=={'suggest_skills','plan_tasks','optimize_context','compare_answers','retrieve_context'} and not a[2]['result']['isError']
print('PASS: installed wheel API, CLI and subprocess MCP; no model calls')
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
