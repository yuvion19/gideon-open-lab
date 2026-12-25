"""Declared resource capacities for the existing local team scheduler."""
import hashlib
import json
import re

RESOURCE = re.compile(r'[a-z][a-z0-9-]{0,47}')
SHA = re.compile(r'[a-f0-9]{64}')


def _mapping(value, maximum):
    if type(value) is not dict or not 1<=len(value)<=maximum:
        raise ValueError('invalid resource mapping size')
    for k,v in value.items():
        if type(k) is not str or not RESOURCE.fullmatch(k) or type(v) is not int or not 1<=v<=1_000_000:
            raise ValueError('invalid resource name or units')
    return dict(sorted(value.items()))


def validate(jobs, capacities):
    limits=_mapping(capacities,32)
    demands={}
    for job in jobs:
        need=_mapping(job.get('resources'),16)
        if any(k not in limits or v>limits[k] for k,v in need.items()):
            raise ValueError('unknown or insufficient declared resource capacity')
        demands[job['id']]=need
    return limits,demands


def admission(jobs, workers, approvals, cancelled, capacities):
    record=dict(schema_version=1,jobs=jobs,workers=workers,
                approvals=sorted(approvals),cancelled=sorted(cancelled),
                resource_limits=capacities)
    encoded=json.dumps(record,ensure_ascii=True,sort_keys=True,
                       separators=(',',':'),allow_nan=False).encode('ascii')
    return hashlib.sha256(encoded).hexdigest()


def wave(ready, owners, demands, capacities, limit):
    selected=[]; agents=set(); used={}
    for key in ready:
        if len(selected)>=limit:
            break
        if owners[key] in agents:
            continue
        need=demands.get(key,{})
        if any(used.get(k,0)+v>capacities[k] for k,v in need.items()):
            continue
        selected.append(key); agents.add(owners[key])
        for k,v in need.items():
            used[k]=used.get(k,0)+v
    if ready and not selected:
        raise ValueError('no task fits the declared limits')
    return selected,dict(sorted(used.items()))
