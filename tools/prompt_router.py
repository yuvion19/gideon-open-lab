"""Compose reviewed prompts from existing public skills and workflow recipes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
if __package__:
    from . import chat_export, skill_router, workflow_recipe
else:
    import chat_export, skill_router, workflow_recipe

ROOT = Path(__file__).resolve().parents[1]
# Profiles are local output conventions, not claims about external AI clients.
PROFILES = {
    'general': ('Review scope, evidence and unresolved issues.',
                'Проверь границы задачи, доказательства и открытые вопросы.', ()),
    'development': ('Return a minimal patch plan, tests and rollback steps.',
                    'Подготовь минимальный план изменений, тесты и откат.',
                    ('skills','prompts','security','benchmark','integration','memory')),
    'web-design': ('Describe responsive layout, accessibility and visual checks.',
                   'Опиши адаптивную верстку, доступность и визуальные проверки.', ('design','motion')),
    'motion': ('Specify timing, reduced motion and performance checks.',
               'Укажи тайминг, reduced motion и проверку производительности.', ('motion','design')),
    '3d': ('Specify scene assets, materials, LOD and render checks.',
           'Укажи объекты сцены, материалы, LOD и проверку рендера.', ('3d',)),
    'mcp': ('Describe tool contracts, permissions and smoke tests.',
            'Опиши контракты инструментов, разрешения и smoke-тесты.', ('mcp','security','integration')),
    'orchestration': ('Describe dependencies, approvals, failure recovery and receipts.',
                      'Опиши зависимости, разрешения, восстановление и журналы.', ('orchestration','remote','memory')),
}


def _goal(goal):
    if type(goal) is not str or not goal.strip() or len(goal)>skill_router.MAX_QUERY:
        raise ValueError('invalid goal')
    goal.encode('utf-8',errors='strict')


def _recipes(profile,root):
    if profile not in PROFILES:
        raise ValueError('unknown output profile')
    rows,_=workflow_recipe.load(root)
    allowed=PROFILES[profile][2]
    return {k:v for k,v in rows.items() if not allowed or k in allowed}


def suggest(goal, profile='general', root=ROOT):
    _goal(goal)
    recipes=_recipes(profile,root)
    entries=json.loads((root/'catalog/skills.json').read_text(encoding='utf-8'))
    rules=json.loads((root/'catalog/router-rules.json').read_text(encoding='utf-8'))
    ranked=skill_router.recommend(goal,entries,8,rules)
    scores={r['name']:r['score'] for r in ranked['ranked'] if r['score']>=4}
    candidates=[]
    for key,r in recipes.items():
        hits=[n for n in r['skills'] if n in scores]
        if hits:
            candidates.append(dict(id=key,matched_skills=hits,score=sum(scores[n] for n in hits)))
    candidates.sort(key=lambda r:(-r['score'],r['id']))
    if not candidates:
        status='no-match'
    elif ranked['status']!='suggested' or (len(candidates)>1 and candidates[0]['score']==candidates[1]['score']):
        status='review'
    else:
        status='suggested'
    return dict(profile=profile,status=status,skill_suggestions=ranked,recipes=candidates,automatic_action=False)


def compose(goal, recipe, profile='general', lang='en', max_chars=16000, skills=None, root=ROOT):
    _goal(goal)
    recipes=_recipes(profile,root)
    if recipe not in recipes:
        raise ValueError('recipe not available in profile')
    if lang not in ('en','ru') or type(max_chars) is not int or not 1<=max_chars<=chat_export.MAX_CHARS:
        raise ValueError('invalid language or character budget')
    row=recipes[recipe]
    chosen=list(row['skills'] if skills is None else skills)
    if not chosen or any(type(n) is not str or n not in row['skills'] for n in chosen) or len(chosen)!=len(set(chosen)):
        raise ValueError('invalid skill selection')
    body=chat_export.export_prompt(chosen,lang=lang,max_chars=chat_export.MAX_CHARS,root=root)
    tail=chat_export.TASK[lang]
    if not body.endswith(tail):
        raise ValueError('unexpected exporter format')
    template=PROFILES[profile][int(lang=='ru')]
    fields={'goal':goal,'recipe':recipe,'profile':profile,'evidence_required':row['evidence'],
            'separate_approval_required':list(workflow_recipe.APPROVALS),
            'external_tool_references_only':row['tools']}
    prompt=body[:-len(tail)]+'\n\n'+template+'\n\n'+tail+json.dumps(fields,ensure_ascii=False,indent=2)+'\n'
    if len(prompt)>max_chars:
        raise ValueError('character budget exceeded; select fewer skills')
    raw=prompt.encode('utf-8')
    return dict(profile=profile,recipe=recipe,skills=chosen,lang=lang,prompt=prompt,
                characters=len(prompt),utf8_bytes=len(raw),max_chars=max_chars,
                prompt_sha256=hashlib.sha256(raw).hexdigest(),
                model_tokens=None,automatic_action=False)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='operation',required=True)
    sub.add_parser('profiles')
    for operation in ('suggest','compose'):
        p=sub.add_parser(operation)
        p.add_argument('goal')
        p.add_argument('--profile',choices=sorted(PROFILES),default='general')
        if operation=='compose':
            p.add_argument('--recipe',required=True)
            p.add_argument('--lang',choices=('en','ru'),default='en')
            p.add_argument('--max-chars',type=int,default=16000)
            p.add_argument('--skill',action='append')
    args=parser.parse_args(argv)
    try:
        if args.operation=='profiles':
            result=[dict(id=k,description_en=v[0],description_ru=v[1],
                         recipes=list(_recipes(k,ROOT))) for k,v in sorted(PROFILES.items())]
        elif args.operation=='suggest':
            result=suggest(args.goal,args.profile)
        else:
            result=compose(args.goal,args.recipe,args.profile,args.lang,args.max_chars,args.skill)
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        print('Invalid prompt route or budget; review input and selection.',file=sys.stderr)
        return 2
    print(json.dumps(result,ensure_ascii=True,indent=2))
    return 0


if __name__=='__main__':
    sys.exit(main())
