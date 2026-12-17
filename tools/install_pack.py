"""Preview or copy a curated pack of existing skills, without starting an agent."""
from pathlib import Path
import argparse
import json
import re
import sys

if __package__:
    from .install_skill import install, project_target, PROFILES, ROOT
else:
    from install_skill import install, project_target, PROFILES, ROOT

NAME = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')


def validate_packs(packs, known):
    if not isinstance(packs, list) or not packs:
        raise ValueError('packs must be a nonempty array')
    seen = set()
    for row in packs:
        if not isinstance(row, dict) or set(row) != {'name','title','title_ru','skills'}:
            raise ValueError('invalid pack fields')
        name = row['name']
        if not isinstance(name, str) or not NAME.fullmatch(name) or len(name)>64 or name in seen:
            raise ValueError('invalid or duplicate pack name')
        seen.add(name)
        if any(not isinstance(row[k],str) or not row[k].strip() for k in ('title','title_ru')):
            raise ValueError('invalid pack title')
        skills = row['skills']
        if not isinstance(skills,list) or not skills or any(not isinstance(n,str) or n not in known for n in skills) or len(set(skills))!=len(skills):
            raise ValueError('invalid, duplicate or unknown pack skill')
    return packs


def load_packs(root=ROOT):
    paths=[root/'catalog/packs.json',root/'catalog/skills.json']
    if any(p.is_symlink() or p.parent.is_symlink() for p in paths):
        raise ValueError('symlink registry not allowed')
    packs,skills=[json.loads(p.read_text(encoding='utf-8')) for p in paths]
    return validate_packs(packs,{e['name'] for e in skills})


def plan(name, target, lang='en', root=ROOT):
    pack=next((p for p in load_packs(root) if p['name']==name),None)
    if pack is None:
        raise ValueError('unknown pack')
    target=Path(target).expanduser().absolute()
    # Reject regular-file ancestors and case-insensitive collisions even on Linux.
    for p in (target,*target.parents):
        if p.is_symlink() or (p.exists() and not p.is_dir()):
            raise ValueError('invalid target ancestor')
    occupied={p.name.casefold() for p in target.iterdir()} if target.is_dir() else set()
    if any(n.casefold() in occupied for n in pack['skills']):
        raise FileExistsError('pack conflicts with an existing skill; nothing written')
    return [install(n,target,False,root,lang) for n in pack['skills']]


def install_pack(name,target,apply=False,lang='en',root=ROOT):
    destinations=plan(name,target,lang,root)
    if apply:
        for dest in destinations:
            # Recheck each path at time of use; never replace existing directories.
            install(dest.name,dest.parent,True,root,lang)
    return destinations


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('name',nargs='?');p.add_argument('--list',action='store_true')
    g=p.add_mutually_exclusive_group();g.add_argument('--target',type=Path);g.add_argument('--client',choices=sorted(PROFILES))
    p.add_argument('--project',type=Path);p.add_argument('--lang',choices=['en','ru'],default='en');p.add_argument('--apply',action='store_true')
    a=p.parse_args()
    try:
        if a.list:
            if a.name or a.target or a.client or a.project or a.apply: p.error('--list must be used without installation arguments')
            for row in load_packs(): print(row['name']+': '+row['title_ru' if a.lang=='ru' else 'title']+' ('+str(len(row['skills']))+')')
            return 0
        if not a.name or not (a.target or a.client) or bool(a.client)!=bool(a.project): p.error('provide a pack and --target OR --client with --project')
        target=project_target(a.client,a.project) if a.client else a.target
        for dest in install_pack(a.name,target,a.apply,a.lang): print(('Installed: ' if a.apply else 'Dry run: ')+str(dest))
    except (ValueError,OSError) as exc:
        p.exit(1,f'Error: {exc}; if applying, inspect for partial output before retrying.\n')
    return 0

if __name__=='__main__': sys.exit(main())
