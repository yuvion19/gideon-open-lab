"""Recommend only local zero-rate candidates from a user-provided inventory."""
from datetime import datetime, timezone
import argparse
import json
from pathlib import Path
if __package__:
    from .local_resources import observe_local_resources, evaluate_resource_budget
    from .model_router import route_model, load_input
else:
    from local_resources import observe_local_resources, evaluate_resource_budget
    from model_router import route_model, load_input


def shortlist(data, observation=None, now=None):
    req = dict(data['request'],allow_paid=False,allow_remote=False,max_cost_microusd=0,
               policy='local_first')
    models = data['models']
    result = route_model(models,req)
    checked = {}
    if observation is not None:
        # Do not let static memory values override missing or insufficient observations.
        for m in models:
            if m['location'] != 'local' or None in (m['ram_mib'],m['vram_mib']):
                continue
            checked[m['id']] = evaluate_resource_budget(
                {'ram_mib':m['ram_mib'],'vram_mib':m['vram_mib']},observation,now_utc=now)
        # Admission above includes a reserve. Set remaining limits using only this sample.
        ram = [v['ram']['available_mib'] for v in checked.values() if v['ram']['available_mib'] is not None]
        gpu = [v['vram']['available_mib'] for v in checked.values() if v['vram']['available_mib'] is not None]
        req['available_ram_mib'] = min(ram) if ram else None
        req['available_vram_mib'] = min(gpu) if gpu else 0
        result = route_model(models, req)
        reasons = {item['id']:item['reasons'] for item in result['rejected']}
        for key, check in checked.items():
            if check['status'] != 'sufficient':
                reasons.setdefault(key,[]).extend(check['reasons'] or ['budget_unknown'])
        result['ranked'] = [x for x in result['ranked'] if x['id'] not in reasons]
        result['rejected'] = [{'id':k,'reasons':list(dict.fromkeys(v))} for k,v in sorted(reasons.items())]
        best = result['ranked'][0] if result['ranked'] else None
        result.update(status='selected' if best else 'no_eligible_model',selected=best['id'] if best else None,
                      estimated_cost_microusd=0 if best else None)
    result.update(source='local_observation' if observation is not None else 'declared',
                  resource_checks=checked, downloaded=False, licenses_verified=False)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('inventory',type=Path)
    p.add_argument('--observe',action='store_true')
    p.add_argument('--gpu',action='store_true')
    a=p.parse_args()
    if a.gpu and not a.observe:
        p.error('--gpu requires --observe')
    try:
        data=load_input(a.inventory)
        sample=observe_local_resources(include_gpu=a.gpu) if a.observe else None
        result=shortlist(data,sample,datetime.now(timezone.utc).isoformat())
        print(json.dumps(result,indent=2))
        return int(result['status']!='selected')
    except (ValueError,OSError,TypeError,RecursionError):
        p.exit(2,'Invalid inventory or observation.\n')


if __name__=='__main__':
    raise SystemExit(main())
