"""Install multiple reviewed skills and packs with a single preflight."""
import argparse
from pathlib import Path
import json
if __package__:
    from .install_pack import load_packs
    from .install_skill import install, checked_target, project_target, PROFILES, ROOT
else:
    from install_pack import load_packs
    from install_skill import install, checked_target, project_target, PROFILES, ROOT


def selected(names, packs, target, lang='en', apply=False):
    if type(apply) is not bool or not 1 <= len(names)+len(packs) <= 100:
        raise ValueError('select one to 100 skills or packs')
    choices = {p['name']:p['skills'] for p in load_packs()}
    if any(n not in choices for n in packs):
        raise ValueError('unknown pack')
    ordered = list(dict.fromkeys([*names, *(n for p in packs for n in choices[p])]))
    known = {r['name'] for r in json.loads((ROOT/'catalog/skills.json').read_text(encoding='utf-8'))}
    if not set(ordered) <= known:
        raise ValueError('unknown skill')
    target = checked_target(target)
    paths = [install(n,target,False,lang=lang) for n in ordered]
    if apply:
        for path in paths:
            install(path.name,target,True,lang=lang)
    return {'skills':ordered,'applied':apply,'language':lang,'count':len(paths),
            'destinations':[str(p) for p in paths]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('skills',nargs='*')
    p.add_argument('--pack',action='append',default=[])
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--target',type=Path)
    group.add_argument('--client',choices=sorted(PROFILES))
    p.add_argument('--project',type=Path)
    p.add_argument('--lang',choices=['ru','en'],default='en')
    p.add_argument('--apply',action='store_true')
    a=p.parse_args()
    if bool(a.client)!=bool(a.project):
        p.error('supply --client and --project together')
    try:
        dest=project_target(a.client,a.project) if a.client else a.target
        print(json.dumps(selected(a.skills,a.pack,dest,a.lang,a.apply),indent=2))
    except (OSError,ValueError) as e:
        p.exit(2, f'{e}. Inspect any partial output before retrying.\n')


if __name__=='__main__':
    main()
