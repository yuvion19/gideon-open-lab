"""Optional Node execution of Studio's pure job builder against Python preflight.

This exercises the actual inline function, not a second JS implementation.
It is not a browser/DOM/Safari or model-runtime test. Node is not a core runtime
requirement: these parity checks skip explicitly when it is unavailable.
"""
import json
from pathlib import Path
import shutil
import subprocess
import unittest
from tools.local_inference import plan_local

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which('node')
RUNNER = r"""
const fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync(process.argv[1],'utf8');
const start=html.indexOf('// LOCAL_JOB_BUILDER_BEGIN'),end=html.indexOf('// LOCAL_JOB_BUILDER_END');
if(start<0||end<=start)throw Error('missing builder');
const context=vm.createContext({TextEncoder});
vm.runInContext(html.slice(start,end),context,{timeout:1000});
const cases=JSON.parse(fs.readFileSync(0,'utf8'));
const result=cases.map(value=>{context.input=value;try{return {job:vm.runInContext('buildLocalJob(input)',context,{timeout:1000})}}catch(e){return {error:e.message}}});
process.stdout.write(JSON.stringify(result));
"""


def values(**changes):
    sample = {'model-id':'local-demo','model-name':'test-model:latest','model-digest':'a'*64,
        'model-context':'4096','model-output':'2048','model-ram':'512','model-vram':'0',
        'available-ram':'1024','available-vram':'0','context':'512','output':'16',
        'input-reserve':'128','prompt':'Ответь: тест.'}
    sample.update(changes)
    return sample


def python_job(v):
    """Independent mapping to the published Python schema for decimal fixtures."""
    return {'models':[{'id':v['model-id'],'location':'local','availability':'available',
        'capabilities':['text'],'context_tokens':int(v['model-context']),
        'max_output_tokens':int(v['model-output']),'ram_mib':int(v['model-ram']),
        'vram_mib':int(v['model-vram']),'input_microusd_per_million':0,
        'output_microusd_per_million':0,'priority':0}],
        'request':{'capabilities':['text'],'input_tokens':int(v['input-reserve']),
        'max_output_tokens':int(v['output']),'available_ram_mib':int(v['available-ram']),
        'available_vram_mib':int(v['available-vram']),'max_cost_microusd':0,
        'allow_remote':False,'allow_paid':False,'policy':'local_first'},
        'bindings':[{'id':v['model-id'],'name':v['model-name'],'digest':v['model-digest']}],
        'prompt':v['prompt'],'context_tokens':int(v['context'])}


def run_builder(cases):
    result = subprocess.run([NODE,'-e',RUNNER,str(ROOT/'docs/studio.html')],
        input=json.dumps(cases,ensure_ascii=True).encode(),capture_output=True,timeout=15,check=True)
    return json.loads(result.stdout)


@unittest.skipUnless(NODE, 'Node unavailable; optional Studio JS parity not run')
class StudioLocalBuilderTests(unittest.TestCase):
    def assert_parity(self, fixtures):
        results=run_builder(fixtures)
        for fixture,result in zip(fixtures,results):
            with self.subTest(fields={k:str(v)[:70] for k,v in fixture.items()}):
                try:
                    expected=python_job(fixture)
                    valid=plan_local(expected)['status']=='ready'
                except (ValueError,TypeError,UnicodeError):
                    valid=False
                self.assertEqual('job' in result,valid,result)
                if valid:
                    self.assertEqual(result['job'],expected)
                    self.assertEqual(plan_local(result['job'])['status'],'ready')

    def test_exact_five_field_job_and_language_text(self):
        self.assert_parity([values(),values(prompt='hello'),values(prompt='😀'*20),
                            values(prompt='\ufeff'),values(prompt='<script>alert(1)</script>')])

    def test_names_ids_and_digest_contract(self):
        cases=[values(**{'model-name':v}) for v in ('x:cloud','x-remote:latest','namespace/model:latest',
            'https://example.invalid','model','x:tag\n','X:tag','x:'+'a'*64,'')]
        cases += [values(**{'model-id':v}) for v in ('__proto__','Upper','a\n','x'*65,'')]
        cases += [values(**{'model-digest':v}) for v in ('a'*63,'A'*64,'a'*64+'\n','',None)]
        cases += [values(**{'model-name':'x'*63+':'+'y'*63,'model-id':'constructor'})]
        self.assert_parity(cases)

    def test_explicit_memory_required_and_unknown_not_zero(self):
        cases=[]
        for key in ('model-ram','model-vram','available-ram','available-vram'):
            cases.extend(values(**{key:v}) for v in ('',None,'10000001'))
        cases.extend([values(**{'available-ram':'511'}),values(**{'model-vram':'1'}),
                      values(**{'model-ram':'0','available-ram':'0'}),
                      values(**{'model-vram':'8192','available-vram':'8192'})])
        self.assert_parity(cases)

    def test_context_and_output_boundaries(self):
        self.assert_parity([values(**change) for change in (
            {'context':'255'},{'context':'256'},{'context':'32768','model-context':'32768'},
            {'context':'32769'},{'model-context':'511'},{'model-output':'15'},
            {'output':'0'},{'output':'2048','context':'4096'},
            {'output':'2049','context':'4096'},{'input-reserve':'497'},
            {'input-reserve':'496'},{'model-context':'0'},{'model-output':'10000001'})])

    def test_utf8_guard_and_unpaired_surrogates(self):
        fixtures=[values(prompt=p,**{'input-reserve':str(n)}) for p,n in (
            ('я'*20,56),('я'*20,55),('😀'*20,96),('😀'*20,95),
            ('',128),(' \t\n\u001c',128),('\u0085',128),('\ud800',128),('\udfff',128))]
        fixtures += [values(prompt='x'*64000,**{'context':'32768','model-context':'32768','input-reserve':'64016'}),
                     values(prompt='я'*32001,**{'context':'32768','model-context':'32768','input-reserve':'64018'})]
        self.assert_parity(fixtures)

    def test_ui_rejects_noncanonical_numeric_strings(self):
        # The form accepts decimal integers only; unlike int(), whitespace,
        # leading zeros, signs and coercion from bool/None are not accepted.
        fixtures=[values(**{'model-ram':v}) for v in ('01','1.0','1e3','+1','-1',' 1','1 ',True,1,None)]
        for result in run_builder(fixtures):self.assertIn('error',result)

    def test_template_commands_do_not_include_user_text(self):
        original=values(prompt='$(touch example); <img src=x onerror=alert(1)>',
                        **{'model-name':'my-model:tag'})
        result=run_builder([original])[0]['job']
        self.assertEqual(result['prompt'],original['prompt'])
        self.assertNotIn('command',result)
        self.assertFalse(result['request']['allow_paid']);self.assertFalse(result['request']['allow_remote'])


if __name__=='__main__':unittest.main()
