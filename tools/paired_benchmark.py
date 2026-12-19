"""Compare supplied exact-answer results on one fixed task set; no model execution."""
import argparse
import json
from pathlib import Path


def compare(cases):
    if not isinstance(cases,list) or not 1<=len(cases)<=10000:raise ValueError('invalid case list')
    seen=set();rows=[];wins=losses=ties=base=variant=0
    for c in cases:
        if not isinstance(c,dict) or set(c)!={'id','expected','baseline','candidate'}:raise ValueError('invalid case fields')
        if any(not isinstance(x,str) or len(x)>20000 for x in c.values()) or not c['id'] or c['id'] in seen:raise ValueError('invalid case or duplicate id')
        seen.add(c['id']);a=c['baseline']==c['expected'];b=c['candidate']==c['expected'];base+=a;variant+=b
        wins+=b and not a;losses+=a and not b;ties+=a==b
        rows.append({'id':c['id'],'baseline_correct':a,'candidate_correct':b})
    return {'n':len(rows),'baseline_correct':base,'candidate_correct':variant,'wins':wins,'losses':losses,'ties':ties,'rows':rows,'model_executed':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('cases',type=Path);a=p.parse_args()
    try:
        if a.cases.stat().st_size>5_000_000:raise ValueError('input too large')
        print(json.dumps(compare(json.loads(a.cases.read_text(encoding='utf-8'))),indent=2,ensure_ascii=True))
    except (OSError,ValueError,TypeError) as e:p.exit(2,f'Error: {e}\n')

if __name__=='__main__':main()
