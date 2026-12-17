"""Measure deterministic skill routing on labeled, synthetic tasks (no LLM/API)."""
from pathlib import Path
import argparse
import json
import statistics
import sys
import time
import platform
if __package__:
    from .skill_router import route, legacy_route, recommend, ROOT
else:
    from skill_router import route, legacy_route, recommend, ROOT


def evaluate(cases, entries, repeats=10, *, engine="hybrid"):
    if engine not in ("legacy", "hybrid"): raise ValueError("unknown engine")
    matcher=legacy_route if engine=="legacy" else route
    if not cases or not 1 <= repeats <= 100:
        raise ValueError('nonempty fixtures and 1–100 repeats required')
    known={e['name'] for e in entries}
    seen=set(); rows=[]; durations=[]
    for case in cases:
        if not isinstance(case,dict) or not isinstance(case.get('query'),str) or not case['query'].strip():
            raise ValueError('invalid case')
        q=case['query']; expected=case['expected']; lang=case['lang']
        if q in seen or lang not in ('en','ru') or (expected is not None and expected not in known):
            raise ValueError('duplicate or invalid fixture')
        seen.add(q)
        ranked=matcher(q,entries,3)
        names=[x['name'] for x in ranked]
        for _ in range(repeats):
            start=time.perf_counter_ns(); matcher(q,entries,3); durations.append(time.perf_counter_ns()-start)
        rows.append(dict(query=q,lang=lang,expected=expected,ranked=names,top1=(names[:1]==[expected] if expected else not names),top3=(expected in names if expected else not names)))
    return {'engine':engine,'cases':len(rows),'top1':sum(x['top1'] for x in rows),'top3':sum(x['top3'] for x in rows),'samples':len(durations),'median_ms':round(statistics.median(durations)/1e6,4),'min_ms':round(min(durations)/1e6,4),'max_ms':round(max(durations)/1e6,4),'python':platform.python_version(),'system':platform.system(),'rows':rows}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repeats',type=int,default=10);p.add_argument('--cases',type=Path,default=ROOT/'examples/router-cases.json');p.add_argument('--engine',choices=['legacy','hybrid'],default='hybrid');a=p.parse_args()
    try:
        result=evaluate(json.loads(a.cases.read_text(encoding='utf-8')),json.loads((ROOT/'catalog/skills.json').read_text(encoding='utf-8')),a.repeats,engine=a.engine)
    except (OSError,ValueError,TypeError,KeyError) as e:
        print(f'Error: {e}',file=sys.stderr);return 2
    print(json.dumps(result,ensure_ascii=False,indent=2));return 0

if __name__=='__main__': sys.exit(main())
