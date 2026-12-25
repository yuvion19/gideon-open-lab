"""Coordinate named local workers over a validated DAG of pure operations."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import json
import hashlib
from copy import deepcopy
from pathlib import Path
if __package__:
    from .project_plan import plan, ID
    from .workflow_runner import OPERATIONS, run
    from .benchmark_suite import load
    from . import team_resources
else:
    from project_plan import plan, ID
    from workflow_runner import OPERATIONS, run
    from benchmark_suite import load
    import team_resources


def coordinate(jobs, limit=2, approvals=(), cancel=(), preview=False, *,
               resource_limits=None, expected_admission=None):
    if type(limit) is not int or not 1 <= limit <= 4 or type(jobs) is not list or not 1 <= len(jobs) <= 100:
        raise ValueError('1..100 jobs and 1..4 workers required')
    resource_mode = resource_limits is not None
    if not resource_mode and (expected_admission is not None or any(type(j) is dict and 'resources' in j for j in jobs)):
        raise ValueError('resource policy required')
    if resource_mode:
        jobs,resource_limits=deepcopy(jobs),deepcopy(resource_limits)
    spec, owner, tasks, gated = {}, {}, [], set()
    for j in jobs:
        if type(j) is not dict or set(j)-{'id','title','operation','arguments','depends_on','agent','approval_required','resources'}:
            raise ValueError('invalid assignment')
        agent = j.get('agent')
        if type(agent) is not str or not ID.fullmatch(agent):
            raise ValueError('agent must be a short identifier')
        required = j.get('approval_required',False)
        if type(required) is not bool:
            raise ValueError('invalid gate')
        name = j.get('operation')
        if type(name) is not str or name not in OPERATIONS or type(j.get('arguments')) is not dict or set(j['arguments'])!=OPERATIONS[name][1]:
            raise ValueError('invalid operation or arguments')
        if type(j.get('id')) is not str:
            raise ValueError('missing job id')
        key = j['id']
        tasks.append({k:j[k] for k in ('id','title','depends_on') if k in j})
        spec[key] = {k:j[k] for k in ('id','title','operation','arguments') if k in j}
        owner[key] = agent
        if required:
            gated.add(key)
    graph = plan(tasks)
    encoded = json.dumps(jobs,sort_keys=True,allow_nan=False,separators=(',',':')).encode()
    if len(encoded)>2_000_000:
        raise ValueError('job input exceeds budget')
    approved, cancelled = set(approvals),set(cancel)
    if not approved<=gated or not cancelled<=set(spec) or approved & cancelled:
        raise ValueError('invalid approval or cancellation')
    capacities,demands={},{}
    admission_sha=None
    if resource_mode:
        capacities,demands=team_resources.validate(jobs,resource_limits)
        admission_sha=team_resources.admission(jobs,limit,approved,cancelled,capacities)
        if expected_admission is not None and (type(expected_admission) is not str or not team_resources.SHA.fullmatch(expected_admission) or expected_admission!=admission_sha):
            raise ValueError('admission fingerprint mismatch')
        if not preview and expected_admission is None:
            raise ValueError('resource-aware execution requires reviewed admission fingerprint')
    results, waves, wave_resources = {}, [], []
    deps = {j['id']:j.get('depends_on',[]) for j in jobs}

    def execute(key):
        # Only the existing fixed operation registry runs. No task text or shell.
        try:
            return run([spec[key]])['jobs'][key]['status']
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError,AttributeError):
            return 'failed'

    with ThreadPoolExecutor(max_workers=limit) as pool:
        for batch in graph['topological_batches']:
            ready=[]
            for key in batch:
                blocked = [n for n in deps[key] if results[n]['status'] not in ('passed','planned')]
                if key in cancelled:
                    state='cancelled'
                elif blocked:
                    state='blocked'
                elif key in gated-approved:
                    state='approval_required'
                else:
                    ready.append(key)
                    state='planned'
                results[key]={'agent':owner[key],'status':state,'blocked_by':blocked}
            while ready:
                wave, usage = team_resources.wave(ready,owner,demands,capacities,limit)
                waves.append(wave)
                wave_resources.append(usage)
                if not preview:
                    for key,state in zip(wave,pool.map(execute,wave)):
                        results[key]['status']=state
                ready=[n for n in ready if n not in wave]
    report = {'input_sha256':hashlib.sha256(encoded).hexdigest(),'jobs':results,
            'waves':waves,'workers_limit':limit,'preview':preview,
            'all_passed':not preview and all(x['status']=='passed' for x in results.values()),
            'external_actions':False,'model_executed':False}
    if resource_mode:
        report.update(admission_sha256=admission_sha,resource_limits=capacities,
                      wave_resources=wave_resources,resource_reservations=False,
                      capacity_source='declared')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('jobs',type=Path)
    parser.add_argument('--workers',type=int,default=2)
    parser.add_argument('--approve',action='append',default=[])
    parser.add_argument('--cancel',action='append',default=[])
    parser.add_argument('--run',action='store_true')
    parser.add_argument('--resource-policy',type=Path)
    parser.add_argument('--expect-admission')
    a=parser.parse_args()
    try:
        limits=load(a.resource_policy) if a.resource_policy is not None else None
        if a.resource_policy is not None and type(limits) is not dict:
            raise ValueError('resource policy must be an object')
        r=coordinate(load(a.jobs),a.workers,a.approve,a.cancel,not a.run,
                     resource_limits=limits,expected_admission=a.expect_admission)
        print(json.dumps(r,indent=2))
        return int(a.run and not r['all_passed'])
    except (OSError,ValueError,TypeError,RecursionError):
        parser.exit(2,'Invalid assignment or job graph.\n')


if __name__=='__main__':
    raise SystemExit(main())
