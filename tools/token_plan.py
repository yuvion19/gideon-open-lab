"""Pack whole, individually measured messages within a declared context window."""
import argparse
import json
from pathlib import Path
if __package__:
    from .benchmark_suite import load
    from .project_plan import ID
else:
    from benchmark_suite import load
    from project_plan import ID


def count(n, bound=1_000_000, low=0):
    if type(n) is not int or not low<=n<=bound:
        raise ValueError('invalid integer')
    return n


def pack(data):
    if type(data) is not dict or set(data)!={'window','response','overhead','messages'}:
        raise ValueError('expected context settings and messages')
    budget=count(data['window'],low=1)-count(data['response'],low=1)-count(data['overhead'])
    rows=data['messages']
    if type(rows) is not list or not 1<=len(rows)<=128:
        raise ValueError('expected 1..128 messages')
    best,seen,required={},set(),set()
    total=0
    for i,r in enumerate(rows):
        if type(r) is not dict or set(r)!={'id','text','tokens','required','value'}:
            raise ValueError('unexpected message')
        key=r['id']
        if type(key) is not str or not ID.fullmatch(key) or key in seen:
            raise ValueError('invalid or duplicate ID')
        seen.add(key)
        if type(r['required']) is not bool or not isinstance(r['text'],str) or not r['text'].strip():
            raise ValueError('invalid message')
        count(r['value'],10000,1)
        total+=count(r['tokens'],low=1)
        if r['required']:
            required.add(i)
            budget-=r['tokens']
        text=r['text']
        if text in best:
            previous=rows[best[text]]
            if previous['tokens']!=r['tokens']:
                raise ValueError('conflicting measurements')
            if previous['required'] or (not r['required'] and previous['value']>=r['value']):
                continue
        best[text]=i
    if budget<0:
        raise ValueError('required input plus reservations exceeds window')
    optional=sorted(set(best.values())-required)
    # Exact knapsack on a capped state space. Equal values prefer lower usage,
    # then the earlier deterministic selection. Required repeats are retained.
    capacity=min(budget,sum(rows[i]['tokens'] for i in optional))
    if capacity*len(optional)>4_000_000:
        raise ValueError('split the optional message set')
    dp={0:(0,0)}
    for i in optional:
        r=rows[i]
        for used,(score,bits) in list(dp.items()):
            cost=used+r['tokens']
            value=score+r['value']
            if cost<=capacity and value>dp.get(cost,(-1,0))[0]:
                dp[cost]=(value,bits|(1<<i))
    used=min(dp,key=lambda n:(-dp[n][0],n))
    chosen=required|{i for i in optional if dp[used][1]&(1<<i)}
    ids=[r['id'] for i,r in enumerate(rows) if i in chosen]
    cost=sum(rows[i]['tokens'] for i in chosen)
    return dict(selected=ids,input_tokens=cost,excluded_input_tokens=total-cost,
                remaining_tokens=budget-used,reserved_reply=data['response'],overhead=data['overhead'],
                declared_counts_only=True,actual_savings_verified=False,model_executed=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(pack(load(a.file)),indent=2))
    except (ValueError,OSError,RecursionError,TypeError):
        p.exit(2,'Invalid input, inconsistent measurements or insufficient budget.\n')


if __name__=='__main__':
    main()
