"""Build current offline browser expectations from the Python implementation."""
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.skill_router import recommend
from tools.chat_export import export_prompt
from tools.install_pack import load_packs


def digest(text):
    return {'sha256':hashlib.sha256(text.encode()).hexdigest(),'chars':len(text)}


def fixtures():
    entries=json.loads((ROOT/'catalog/skills.json').read_text(encoding='utf-8'))
    names=sorted(row['name'] for row in entries)
    packs=[row['name'] for row in load_packs()]
    sources={}
    exports=[]
    for lang in ('en','ru'):
        for name in names:
            text=(ROOT/'skills'/name/('SKILL.ru.md' if lang=='ru' else 'SKILL.md')).read_text(encoding='utf-8')
            sources['source-'+name+('-ru' if lang=='ru' else '')]=digest(text)
            exports.append(dict(lang=lang,skill=name,**digest(export_prompt([name],lang=lang))))
        for pack in packs:
            exports.append(dict(lang=lang,pack=pack,**digest(export_prompt(pack=pack,lang=lang))))
    files=sorted((ROOT/'examples').glob('router*cases.json'))+[ROOT/'examples/router-workflows.json']
    queries=[c['query'] for path in files for c in json.loads(path.read_text(encoding='utf-8'))]
    queries.extend(['Проверь репозитроий','Review this repositroy','Проверь готовность к релзиу','What is a repositroy?'])
    routes=[dict(query=q,expected=recommend(q,entries,3)) for q in queries]
    return dict(skills=names,pack_names=packs,exports=exports,sources=sources,routes=routes,
                html_sha256=hashlib.sha256((ROOT/'docs/index.html').read_bytes()).hexdigest())


if __name__=='__main__':
    with Path(sys.argv[1]).open('x',encoding='utf-8') as stream:
        json.dump(fixtures(),stream,ensure_ascii=False)
