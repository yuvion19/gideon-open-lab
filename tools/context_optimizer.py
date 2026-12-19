"""Select explicit context blocks without truncation; count characters, not tokens."""
import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path


def optimize(blocks, budget):
    if type(budget) is not int or not 1<=budget<=100_000: raise ValueError('budget must be 1..100000')
    if not isinstance(blocks,list) or not 1<=len(blocks)<=500: raise ValueError('invalid block list')
    rows=[]; seen=set(); excluded=[]; groups={}
    for b in blocks:
        if not isinstance(b,dict) or set(b)-{'id','text','required','priority'}: raise ValueError('invalid block fields')
        n=b.get('id'); s=b.get('text'); required=b.get('required',False); priority=b.get('priority',0)
        if not isinstance(n,str) or not n.strip() or len(n)>128 or n in seen: raise ValueError('invalid or duplicate id')
        if not isinstance(s,str) or not s.strip() or len(s)>100_000 or type(required) is not bool or type(priority) is not int or not -1000<=priority<=1000: raise ValueError('invalid block')
        seen.add(n); rows.append((n,s,required,priority))
    # Exact text duplicates only: never collapse differing whitespace, versions or contradictory facts.
    rows.sort(key=lambda t:(not t[2],-t[3],t[0]))
    selected=[]; total=0
    for n,s,required,priority in rows:
        if s in groups:
            excluded.append({'id':n,'reason':'exact_duplicate','canonical':groups[s]}); continue
        added=len(s)+(2 if selected else 0)
        if total+added>budget:
            if required: raise ValueError('mandatory context exceeds budget')
            excluded.append({'id':n,'reason':'budget'});continue
        groups[s]=n
        selected.append((n,s));total+=added
    out='\n\n'.join(s for _,s in selected)
    return {'text':out,'characters':len(out),'utf8_bytes':len(out.encode('utf-8')),'selected':[n for n,_ in selected],'excluded':excluded,'budget':budget,'model_tokens':None}


def measured_cost(input_tokens,output_tokens,input_per_million,output_per_million):
    if any(type(x) is not int or not 0<=x<=10**12 for x in (input_tokens,output_tokens)): raise ValueError('invalid measured token count')
    try: rates=[Decimal(str(x)) for x in (input_per_million,output_per_million)]
    except InvalidOperation as e: raise ValueError('invalid rate') from e
    if any(not x.is_finite() or not 0<=x<=10**6 for x in rates): raise ValueError('invalid rate')
    return str((input_tokens*rates[0]+output_tokens*rates[1])/Decimal(1_000_000))


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('blocks',type=Path);p.add_argument('--budget',type=int,default=16000);a=p.parse_args()
    try:
        if a.blocks.stat().st_size>2_000_000: raise ValueError('input too large')
        print(json.dumps(optimize(json.loads(a.blocks.read_text(encoding='utf-8')),a.budget),ensure_ascii=True,indent=2))
    except (ValueError,OSError,TypeError) as e: p.exit(2,f'Error: {e}\n')

if __name__=='__main__':main()
