"""Stable-shaped, experimental Python API for the bundled offline library."""
import argparse
import json
from pathlib import Path
import platform
import re
import sys

if __package__:
    from .skill_router import recommend, validate_rules
    from .chat_export import export_prompt
    from .install_pack import validate_packs
    from .project_plan import plan as plan_tasks
    from .context_optimizer import optimize as optimize_context
    from .paired_benchmark import compare as compare_answers
    from .extension_registry import validate_extension, verify_extension
    from .retrieval import retrieve as retrieve_context
    from .model_router import route_model, load_input as load_model_input
    from .workflow_runner import run as run_workflow
    from .local_inference import plan_local, inspect_local, generate_local
    from .local_resources import observe_local_resources, evaluate_resource_budget
    from .run_receipt import summarize_run_receipt
else:
    from skill_router import recommend, validate_rules
    from chat_export import export_prompt
    from install_pack import validate_packs
    from project_plan import plan as plan_tasks
    from context_optimizer import optimize as optimize_context
    from paired_benchmark import compare as compare_answers
    from extension_registry import validate_extension, verify_extension
    from retrieval import retrieve as retrieve_context
    from model_router import route_model, load_input as load_model_input
    from workflow_runner import run as run_workflow
    from local_inference import plan_local, inspect_local, generate_local
    from local_resources import observe_local_resources, evaluate_resource_budget
    from run_receipt import summarize_run_receipt

ROOT=Path(__file__).resolve().parents[1]
NAME=re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')
API_VERSION='1'


def _text(path):
    if not path.is_relative_to(ROOT) or any(p.is_symlink() for p in (path,*path.parents) if p.is_relative_to(ROOT)) or not path.is_file() or path.stat().st_size>1_000_000:
        raise ValueError('missing or unsafe bundled resource')
    return path.read_text(encoding='utf-8')


def version():
    return _text(ROOT/'VERSION').strip()


def list_skills():
    return json.loads(_text(ROOT/'catalog/skills.json'))


def list_packs():
    return validate_packs(json.loads(_text(ROOT/'catalog/packs.json')), {s['name'] for s in list_skills()})


def get_skill(name,lang='en'):
    if not isinstance(name,str) or len(name)>64 or not NAME.fullmatch(name) or lang not in ('en','ru') or name not in {s['name'] for s in list_skills()}:
        raise ValueError('unknown skill or language')
    return _text(ROOT/'skills'/name/('SKILL.ru.md' if lang=='ru' else 'SKILL.md'))


def suggest_skills(query,limit=5):
    entries=list_skills(); rules=json.loads(_text(ROOT/'catalog/router-rules.json'))
    validate_rules(rules,entries)
    return recommend(query,entries,limit,rules)


def make_prompt(skills=(),*,pack=None,lang='en',max_chars=16000):
    return export_prompt(skills,pack,lang,max_chars,ROOT)


def doctor():
    """Report only bundled resources and public runtime facts, never environment values."""
    errors=[]; counts={}
    try:
        entries=list_skills(); packs=list_packs(); names={s['name'] for s in entries}
        if not entries or len(names)!=len(entries): raise ValueError('invalid skill registry')
        validate_rules(json.loads(_text(ROOT/'catalog/router-rules.json')),entries)
        for name in sorted(names):
            for lang in ('en','ru'):
                if not get_skill(name,lang).startswith('---\n'):raise ValueError('invalid bundled skill')
        for name in ('LICENSE','NOTICE'):
            if not _text(ROOT/name).strip():raise ValueError('missing license notices')
        v=version()
        counts={'skills':len(entries),'packs':len(packs),'languages':['en','ru']}
    except (OSError,ValueError,TypeError,KeyError):
        errors.append('bundled resource validation failed'); v=None
    if sys.version_info<(3,10):errors.append('Python 3.10+ required')
    return {'ok':not errors,'api_version':API_VERSION,'version':v,'python':platform.python_version(),
            'os':platform.system(),'resources':counts,'errors':errors,'model_executed':False,
            'client_compatibility_verified':False,'network_used':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    for name in ('doctor','skills','packs'):sub.add_parser(name)
    r=sub.add_parser('route');r.add_argument('query');r.add_argument('--limit',type=int,default=5)
    m=sub.add_parser('model-route',help='Plan from explicit model metadata; never call a model');m.add_argument('input',type=Path)
    g=sub.add_parser('skill');g.add_argument('name');g.add_argument('--lang',choices=['en','ru'],default='en')
    e=sub.add_parser('prompt');group=e.add_mutually_exclusive_group(required=True);group.add_argument('--skill',action='append',default=[]);group.add_argument('--pack');e.add_argument('--lang',choices=['en','ru'],default='en');e.add_argument('--max-chars',type=int,default=16000)
    a=p.parse_args()
    try:
        if a.command=='skill':output=get_skill(a.name,a.lang)
        elif a.command=='prompt':output=make_prompt(a.skill,pack=a.pack,lang=a.lang,max_chars=a.max_chars)
        else:
            result={'doctor':doctor,'skills':list_skills,'packs':list_packs}.get(a.command)
            if a.command=='model-route':result=route_model(**load_model_input(a.input))
            else:result=result() if result else suggest_skills(a.query,a.limit)
            output=json.dumps(result,ensure_ascii=True,indent=2)+'\n'
            sys.stdout.buffer.write(output.encode('utf-8'))
            if a.command=='model-route':return int(result['status']!='selected')
            return int(a.command=='doctor' and not result['ok'])
        sys.stdout.buffer.write(output.encode('utf-8'));return 0
    except (OSError,ValueError,TypeError,KeyError,UnicodeError,RecursionError) as exc:
        p.exit(2,f'Error: {exc}\n')

if __name__=='__main__':raise SystemExit(main())
