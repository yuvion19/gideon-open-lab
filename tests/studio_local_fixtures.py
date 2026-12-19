"""Write independent Python expectations for the optional Studio CDP check."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.local_inference import plan_local
from tools.project_plan import plan
from tests.test_studio_local import values, python_job

ROOT=Path(__file__).resolve().parents[1]


def fixtures():
    cases=[values(),values(prompt='😀'*20),values(prompt='\ufeff'),values(prompt=''),
        values(prompt=' \t\n\u001c'),values(prompt='\ud800'),
        values(**{'model-name':'model:cloud'}),values(**{'model-name':'namespace/model:latest'}),
        values(**{'model-name':'x:tag\n'}),values(**{'model-id':'constructor'}),
        values(**{'model-digest':''}),values(**{'model-digest':'A'*64}),
        values(**{'model-vram':''}),values(**{'available-ram':'1'}),
        values(**{'model-context':'255'}),values(**{'context':'32769'}),
        values(**{'output':'2049'}),values(**{'input-reserve':'1'}),
        values(**{'model-output':'15'}),values(**{'model-vram':'1'}),
        values(**{'model-ram':'0','available-ram':'0'}),
        values(prompt='я'*20,**{'input-reserve':'56'}),
        values(prompt='я'*20,**{'input-reserve':'55'}),
        values(**{'context':'32768','model-context':'32768'})]
    local=[]
    for value in cases:
        try:
            job=python_job(value);valid=plan_local(job)['status']=='ready'
        except (ValueError,TypeError,UnicodeError):valid=False
        local.append({'values':value,'expected':{'valid':True,'job':job} if valid else {'valid':False}})
    graphs=[
        [{'id':'a','title':'А'}],
        [{'id':'a','title':'A','status':'done','evidence':'fixture'},{'id':'b','title':'B','depends_on':['a'],'approval_required':True}],
        [{'id':'a','title':'A','status':'done','evidence':'fixture'},{'id':'b','title':'B','depends_on':['a'],'approval_required':True,'approved':True}],
        [{'id':'a','title':'A','status':'failed'},{'id':'b','title':'B','depends_on':['a']}],
        [{'id':'constructor','title':'valid'},{'id':'b','title':'B','depends_on':['constructor']}],
        [{'id':'a','title':'A','depends_on':['b']},{'id':'b','title':'B','depends_on':['a']}],
        [{'id':'a','title':'A','status':'done'}],
        [{'id':'a','title':'A','depends_on':['missing']}],
        [{'id':'a','title':'A','approved':1}],
        [{'id':'a','title':'😀'*500}],[{'id':'a','title':'😀'*501}],
        [{'id':'a','title':'\u001c'}],[{'id':'a','title':'\ufeff'}],[]]
    graph=[]
    for tasks in graphs:
        try:expected={'valid':True,'plan':plan(tasks)}
        except (ValueError,TypeError):expected={'valid':False}
        graph.append({'tasks':tasks,'expected':expected})
    sample=values(prompt='<img src=x onerror=alert(1)> Тест 😀')
    return {'html_sha256':hashlib.sha256((ROOT/'docs/studio.html').read_bytes()).hexdigest(),
        'local':local,'graphs':graph,'sample_values':sample,'sample_job':python_job(sample),
        'sample_graph':[{'id':'a','title':'<img src=x onerror=alert(1)>','status':'done','evidence':'manual ref'},
                        {'id':'b','title':'Release','depends_on':['a'],'approval_required':True}]}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('output',type=Path);args=parser.parse_args()
    result=fixtures()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=True,indent=2);stream.write('\n')
    print(f"Wrote {len(result['local'])} job and {len(result['graphs'])} graph fixtures to {args.output}")


if __name__=='__main__':main()
