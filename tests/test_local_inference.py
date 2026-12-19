import copy
import hashlib
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from tools import local_inference as li

ROOT=Path(__file__).resolve().parents[1]
DIGEST='a'*64
NAME='test-model:latest'


def job():
    return {'models':[{'id':'local-demo','location':'local','availability':'available',
        'capabilities':['text'],'context_tokens':4096,'max_output_tokens':128,
        'ram_mib':512,'vram_mib':0,'input_microusd_per_million':0,
        'output_microusd_per_million':0,'priority':0}],
        'request':{'capabilities':['text'],'input_tokens':128,'max_output_tokens':16,
        'available_ram_mib':1024,'available_vram_mib':0,'max_cost_microusd':0,
        'allow_remote':False,'allow_paid':False,'policy':'local_first'},
        'bindings':[{'id':'local-demo','name':NAME,'digest':DIGEST}],
        'prompt':'Ответь: тест.', 'context_tokens':512}


class Server:
    """Real loopback HTTP transport; deterministic fake provider, not a model."""
    def __init__(self):
        self.calls=[]
        self.responses={
            '/api/tags':{'models':[{'name':NAME,'model':NAME,'size':1024,'digest':DIGEST}]},
            '/api/show':{'details':{'format':'gguf'},'capabilities':['completion'],
                         'model_info':{'general.architecture':'demo','demo.context_length':4096}},
            '/api/generate':{'model':NAME,'done':True,'response':'Тест OK','eval_count':3,'prompt_eval_count':12},
        }
        self.status={}; self.headers={}; self.raw={}
        owner=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def dispatch(self):
                raw=self.rfile.read(int(self.headers.get('Content-Length','0')))
                owner.calls.append((self.command,self.path,json.loads(raw) if raw else None))
                payload=owner.raw.get(self.path,json.dumps(owner.responses.get(self.path,{}),ensure_ascii=False).encode())
                self.send_response(owner.status.get(self.path,200))
                self.send_header('Content-Type','application/json')
                for k,v in owner.headers.get(self.path,{}).items():self.send_header(k,v)
                self.send_header('Content-Length',str(len(payload)));self.end_headers()
                try:self.wfile.write(payload)
                except OSError:pass
            do_GET=do_POST=dispatch
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':0.01},daemon=True)
    def __enter__(self):self.thread.start();return self
    def __exit__(self,*args):self.server.shutdown();self.server.server_close();self.thread.join(2)
    def run(self,payload=None):
        return li.generate_local(job() if payload is None else payload,confirm_local_only=True,port=self.server.server_port,timeout=3)


class LocalInferenceTests(unittest.TestCase):
    def test_preview_has_no_prompt_or_network(self):
        original=job();before=copy.deepcopy(original)
        with patch.object(li,'_json_request',side_effect=AssertionError('unexpected network')):
            r=li.plan_local(original)
        self.assertEqual(original,before);self.assertEqual(r['status'],'ready')
        self.assertFalse(r['model_executed']);self.assertFalse(r['network_used'])
        self.assertNotIn(original['prompt'],json.dumps(r,ensure_ascii=False))

    def test_execute_needs_confirmation_and_valid_parameters(self):
        with patch.object(li,'_json_request',side_effect=AssertionError('unexpected network')):
            for opts in ({},{'confirm_local_only':1},{'confirm_local_only':True,'port':True},
                         {'confirm_local_only':True,'port':65536},{'confirm_local_only':True,'timeout':121}):
                with self.subTest(opts=opts),self.assertRaises(ValueError):li.generate_local(job(),**opts)

    def test_reject_remote_paid_and_nontext_policy(self):
        for k,v in [('allow_remote',True),('allow_paid',True),('max_cost_microusd',1),('capabilities',['text','tools'])]:
            x=job();x['request'][k]=v
            with self.subTest(k=k),self.assertRaises(ValueError):li.plan_local(x)

    def test_no_model_or_binding_or_context(self):
        for k in ('ram','binding','context'):
            x=job()
            if k=='ram':x['request']['available_ram_mib']=1
            elif k=='binding':x['bindings']=[]
            else:x['context_tokens']=8192
            with self.subTest(k=k),patch.object(li,'_json_request',side_effect=AssertionError('unexpected network')):
                self.assertEqual(li.generate_local(x,confirm_local_only=True)['status'],'blocked')

    def test_invalid_binding_and_cloud_names(self):
        for name in ('example:cloud','example-cloud:latest','https://server','namespace/model:latest','test','../x:latest','x:remote'):
            x=job();x['bindings'][0]['name']=name
            with self.subTest(name=name),self.assertRaises(ValueError):li.plan_local(x)
        for digest in ('a'*63,'G'*64,None):
            x=job();x['bindings'][0]['digest']=digest
            with self.subTest(digest=digest),self.assertRaises(ValueError):li.plan_local(x)

    def test_prompt_and_token_limits(self):
        for changes in ({'prompt':''},{'prompt':'я'*32001},{'context_tokens':32769},{'context_tokens':256,'prompt':'a'*130}):
            with self.subTest(changes=list(changes)),self.assertRaises(ValueError):li.plan_local(dict(job(),**changes))
        x=job();x['request']['max_output_tokens']=2049
        with self.assertRaises(ValueError):li.plan_local(x)
        x=job();x['request']['input_tokens']=0
        with self.assertRaises(ValueError):li.plan_local(x)

    def test_actual_http_payload_and_report(self):
        with Server() as s:
            r=s.run()
            self.assertEqual(s.calls,[('GET','/api/tags',None),('POST','/api/show',{'model':NAME,'verbose':False}),
                ('POST','/api/generate',{'model':NAME,'prompt':job()['prompt'],'stream':False,'raw':True,
                'options':{'num_ctx':512,'num_predict':16}})])
        self.assertEqual(r['status'],'completed');self.assertEqual(r['response'],'Тест OK')
        self.assertTrue(r['server_reported_completion']);self.assertIsNone(r['model_executed'])
        self.assertFalse(r['server_local_only_verified']);self.assertFalse(r['billing_verified'])

    def test_preflight_mismatch_never_sends_prompt(self):
        for k in ('missing','duplicate','digest','zero_size','remote','format','context','capability','detail_remote'):
            with self.subTest(k=k),Server() as s:
                tags=s.responses['/api/tags']['models'];detail=s.responses['/api/show']
                if k=='missing':tags.clear()
                elif k=='duplicate':tags.append(dict(tags[0]))
                elif k=='digest':tags[0]['digest']='b'*64
                elif k=='zero_size':tags[0]['size']=0
                elif k=='remote':tags[0]['remote_host']='cloud.example'
                elif k=='format':detail['details']['format']='remote'
                elif k=='context':detail['model_info']['demo.context_length']=128
                elif k=='capability':detail['capabilities']=['embedding']
                else:detail['remote_model']='other'
                with self.assertRaises(li.LocalInferenceError):s.run()
                self.assertNotIn('/api/generate',[p for _,p,_ in s.calls])

    def test_redirect_never_followed(self):
        with Server() as s:
            s.status['/api/tags']=307;s.headers['/api/tags']={'Location':'https://example.invalid/'}
            with self.assertRaises(li.LocalInferenceError):s.run()
            self.assertEqual(len(s.calls),1)

    def test_provider_errors_no_retry_or_echo(self):
        for mutation in ({'done':False},{'model':'wrong:latest'},{'eval_count':17},{'eval_count':True},{'prompt_eval_count':129},{'response':''},{'response':None},{'remote_host':'cloud'}):
            with self.subTest(mutation=mutation),Server() as s:
                s.responses['/api/generate'].update(mutation)
                with self.assertRaises(li.LocalInferenceError) as e:s.run()
                self.assertNotIn(job()['prompt'],str(e.exception));self.assertEqual(len(s.calls),3)

    def test_bounded_and_invalid_json(self):
        for raw in (b'{"models":[],"models":[]}',b'{"models":NaN}',b'not-json',b'x'*1025):
            with self.subTest(n=len(raw)),Server() as s,patch.object(li,'MAX_RESPONSE_BYTES',1024):
                s.raw['/api/tags']=raw
                with self.assertRaises(li.LocalInferenceError):s.run()
                self.assertEqual(len(s.calls),1)

    def test_load_job_and_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'job.json';p.write_text(json.dumps(job()),encoding='utf-8')
            self.assertEqual(li.load_job(p),job())
            cmd=[sys.executable,str(ROOT/'tools/local_inference.py'),str(p)]
            r=subprocess.run(cmd,capture_output=True,timeout=10,check=True)
            self.assertEqual(json.loads(r.stdout)['status'],'ready')
            r=subprocess.run(cmd+['--execute'],capture_output=True,timeout=10)
            self.assertEqual(r.returncode,2)
            with Server() as s:
                r=subprocess.run(cmd+['--execute','--confirm-local-only','--port',str(s.server.server_port)],capture_output=True,timeout=10,check=True)
                self.assertEqual(json.loads(r.stdout)['response'],'Тест OK');self.assertEqual(len(s.calls),3)
            p.write_text('{"a":1,"a":2}',encoding='utf-8')
            with self.assertRaises(ValueError):li.load_job(p)

    def test_execution_uses_one_snapshot_despite_caller_mutation(self):
        original=job();expected=copy.deepcopy(original);sent=[]
        with Server() as server:
            responses=copy.deepcopy(server.responses)
        def transport(port,path,body,timeout):
            sent.append((path,copy.deepcopy(body)))
            if path=='/api/tags':
                original['prompt']='CHANGED PROMPT'
                original['request']['input_tokens']=9999
                original['request']['max_output_tokens']=2048
                original['bindings'][0]['name']='changed:latest'
                original['context_tokens']=32768
            return responses[path]
        with patch.object(li,'_json_request',side_effect=transport):
            result=li.generate_local(original,confirm_local_only=True)
        self.assertEqual(sent[-1][1]['prompt'],expected['prompt'])
        self.assertEqual(sent[-1][1]['model'],NAME)
        self.assertEqual(sent[-1][1]['options'],{'num_ctx':512,'num_predict':16})
        self.assertEqual(result['prompt_sha256'],hashlib.sha256(expected['prompt'].encode()).hexdigest())
        self.assertEqual(result['context_tokens'],expected['context_tokens'])

    def test_mutated_input_limit_cannot_relax_postflight(self):
        original=job()
        with Server() as server:
            responses=copy.deepcopy(server.responses)
        def transport(port,path,body,timeout):
            original['request']['input_tokens']=400
            return dict(responses[path],prompt_eval_count=300) if path=='/api/generate' else responses[path]
        with patch.object(li,'_json_request',side_effect=transport),self.assertRaises(li.LocalInferenceError) as caught:
            li.generate_local(original,confirm_local_only=True)
        self.assertEqual(caught.exception.stage,'postflight')
        self.assertTrue(caught.exception.generation_may_have_started)

    def test_failure_stage_does_not_claim_unsent_generation(self):
        for endpoint,stage,maybe in [('/api/tags','preflight',False),('/api/show','preflight',False),
                                      ('/api/generate','generation',True)]:
            with self.subTest(endpoint=endpoint),Server() as server:
                server.status[endpoint]=503
                with self.assertRaises(li.LocalInferenceError) as caught:server.run()
                error=caught.exception.as_dict()
                self.assertEqual(error['stage'],stage)
                self.assertIs(error['generation_may_have_started'],maybe)
                self.assertFalse(error['retry_performed'])
                self.assertNotIn(job()['prompt'],json.dumps(error,ensure_ascii=False))
                self.assertEqual(sum(p==endpoint for _,p,_ in server.calls),1)

    def test_cli_reports_sanitized_postflight_failure(self):
        with tempfile.TemporaryDirectory() as d,Server() as server:
            path=Path(d)/'job.json';path.write_text(json.dumps(job()),encoding='utf-8')
            server.responses['/api/generate']['done']=False
            result=subprocess.run([sys.executable,str(ROOT/'tools/local_inference.py'),str(path),
                '--execute','--confirm-local-only','--port',str(server.server.server_port)],
                capture_output=True,timeout=10)
            self.assertEqual(result.returncode,2);self.assertEqual(result.stdout,b'')
            error=json.loads(result.stderr)
            self.assertEqual(error['status'],'error');self.assertEqual(error['stage'],'postflight')
            self.assertTrue(error['generation_may_have_started']);self.assertFalse(error['retry_performed'])
            self.assertNotIn(job()['prompt'],result.stderr.decode())

if __name__=='__main__':unittest.main()
