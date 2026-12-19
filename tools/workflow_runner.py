"""Run bounded dependency-ordered batches of explicitly allowlisted pure local tools."""
import argparse
import hashlib
import json
from pathlib import Path
if __package__:
    from .context_optimizer import optimize
    from .paired_benchmark import compare
    from .python_diagnostics import diagnose
    from .gltf_audit import audit
    from .project_plan import plan
    from .model_router import route_model
    from .retrieval import retrieve
else:
    from context_optimizer import optimize
    from paired_benchmark import compare
    from python_diagnostics import diagnose
    from gltf_audit import audit
    from project_plan import plan
    from model_router import route_model
    from retrieval import retrieve

OPERATIONS={
    'optimize_context':(optimize,{'blocks','budget'}),
    'compare_answers':(compare,{'cases'}),
    'diagnose_python':(diagnose,{'source'}),
    'audit_gltf':(audit,{'doc'}),
    'route_model':(route_model,{'models','request'}),
    'retrieve_context':(retrieve,{'documents','query','limit','budget'}),
}


def run(jobs):
    if not isinstance(jobs,list) or not 1<=len(jobs)<=100:raise ValueError('jobs must be a list of 1..100 entries')
    tasks=[]; indexed={}
    for j in jobs:
        if not isinstance(j,dict) or set(j)-{'id','title','depends_on','operation','arguments'}:raise ValueError('invalid job fields')
        name=j.get('operation');args=j.get('arguments')
        if not isinstance(name,str) or name not in OPERATIONS or not isinstance(args,dict) or set(args)!=OPERATIONS[name][1]:raise ValueError('unknown operation or incorrect arguments')
        tasks.append({k:v for k,v in j.items() if k in ('id','title','depends_on')})
    # Validate the entire DAG before executing even a pure operation.
    graph=plan(tasks);indexed={j['id']:j for j in jobs};results={}
    canonical=json.dumps(jobs,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
    if len(canonical)>2_000_000:raise ValueError('job input exceeds budget')
    for batch in graph['topological_batches']:
        for n in batch:
            j=indexed[n]; blocked=[d for d in j.get('depends_on',[]) if results[d]['status']!='passed']
            if blocked:results[n]={'status':'blocked','dependencies':blocked};continue
            fn=OPERATIONS[j['operation']][0]
            try:
                r=fn(**j['arguments'])
                # An unmet model policy blocks descendants just like a failed diagnostic.
                passed=(r.get('syntax_ok',True) and r.get('subset_passed',True)
                        and not (j['operation']=='route_model' and r['status']!='selected'))
                results[n]={'status':'passed' if passed else 'failed','result':r}
            except (ValueError,TypeError,KeyError,UnicodeError,RecursionError):results[n]={'status':'failed','error':'invalid or unsupported tool input'}
    return {'input_sha256':hashlib.sha256(canonical.encode()).hexdigest(),'batches':graph['topological_batches'],'jobs':results,'all_passed':all(x['status']=='passed' for x in results.values()),'external_actions':False,'parallel_execution':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('jobs',type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
    try:
        if a.jobs.stat().st_size>2_000_000:raise ValueError('input too large')
        result=run(json.loads(a.jobs.read_text(encoding='utf-8')))
        text=json.dumps(result,ensure_ascii=True,indent=2)+'\n'
        if a.report:
            # Never overwrite: reports can contain supplied task data. Review before sharing.
            with a.report.open('x',encoding='utf-8',newline='\n') as f:f.write(text)
        else:print(text,end='')
        return int(not result['all_passed'])
    except (OSError,ValueError,TypeError) as e:p.exit(2,f'Error: {e}\n')

if __name__=='__main__':raise SystemExit(main())
