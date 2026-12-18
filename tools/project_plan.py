"""Validate task dependencies and return ready batches; never execute task text."""
import argparse
import json
from pathlib import Path
import re

ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z')
STATES = {'pending', 'running', 'done', 'failed'}


def plan(tasks):
    if not isinstance(tasks, list) or not 1 <= len(tasks) <= 500:
        raise ValueError('tasks must be a list of 1..500 entries')
    nodes = {}
    for t in tasks:
        if not isinstance(t, dict) or set(t) - {'id','title','depends_on','status','approval_required','approved','evidence'}:
            raise ValueError('invalid task fields')
        n = t.get('id'); title = t.get('title'); deps = t.get('depends_on', [])
        status = t.get('status', 'pending')
        if not isinstance(n,str) or not ID.fullmatch(n) or n in nodes:
            raise ValueError('invalid or duplicate task id')
        if not isinstance(title,str) or not title.strip() or len(title)>500:
            raise ValueError('invalid task title')
        if not isinstance(deps,list) or any(not isinstance(d,str) or not ID.fullmatch(d) for d in deps) or len(set(deps))!=len(deps):
            raise ValueError('invalid dependencies: '+n)
        if status not in STATES or type(t.get('approval_required',False)) is not bool or type(t.get('approved',False)) is not bool:
            raise ValueError('invalid state or approval')
        ev=t.get('evidence','')
        if not isinstance(ev,str) or len(ev)>2000 or (status=='done' and not ev.strip()):
            raise ValueError('done requires evidence reference: '+n)
        nodes[n] = dict(t,depends_on=deps,status=status)
    for n,t in nodes.items():
        if any(d not in nodes for d in t['depends_on']):
            raise ValueError('unknown dependency: '+n)
    remaining=set(nodes); resolved=set(); levels=[]
    while remaining:
        level=sorted(n for n in remaining if set(nodes[n]['depends_on'])<=resolved)
        if not level: raise ValueError('dependency cycle')
        levels.append(level); remaining.difference_update(level); resolved.update(level)
    ready=[]; blocked={}; done=[]; running=[]; failed=[]
    for n in sorted(nodes):
        t=nodes[n]; status=t['status']; incomplete=[d for d in t['depends_on'] if nodes[d]['status']!='done']
        approval=t.get('approval_required',False) and not t.get('approved',False)
        if status in ('running','done') and (incomplete or approval):
            raise ValueError('inconsistent active/completed task: '+n)
        if status=='done': done.append(n)
        elif status=='running': running.append(n)
        elif status=='failed': failed.append(n)
        elif incomplete or approval: blocked[n]={'dependencies':incomplete,'approval_required':approval}
        else: ready.append(n)
    return {'ready':ready,'blocked':blocked,'running':running,'done':done,'failed':failed,'topological_batches':levels,'executes_tasks':False,'evidence_verified':False}


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('tasks',type=Path); a=p.parse_args()
    try:
        if a.tasks.stat().st_size>500_000: raise ValueError('input too large')
        print(json.dumps(plan(json.loads(a.tasks.read_text(encoding='utf-8'))),ensure_ascii=True,indent=2))
    except (ValueError,OSError,TypeError) as e: p.exit(2,f'Error: {e}\n')

if __name__=='__main__': main()
