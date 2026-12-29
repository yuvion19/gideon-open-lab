"""Generate the offline control center from existing public modules."""
import argparse
import json
from pathlib import Path
import sys
if __package__:
    from . import agent_team, creative_studio, lab, mcp_inventory, prompt_router, workflow_recipe, source_evidence
    from .mcp_schemas import TOOLS
    from .control_center_view import TEMPLATE
else:
    import agent_team, creative_studio, lab, mcp_inventory, prompt_router, workflow_recipe, source_evidence
    from mcp_schemas import TOOLS
    from control_center_view import TEMPLATE

ROOT=Path(__file__).resolve().parents[1]

def snapshot(root=ROOT):
    recipes,tools=workflow_recipe.load(root)
    pins=source_evidence.load(root)
    refs={}
    for name,row in tools.items():
        refs[name]={k:row.get(k) for k in ("name","url","status","license_review","runtime_test","license_id","license_source","license_checked","license_scope")}
        refs[name]["pin"]=pins.get(name)
    reviewed=sum(r["license_review"]=="source-reviewed" for r in refs.values())
    review_counts={"reviewed":reviewed,"pending":len(refs)-reviewed,"pinned":len(pins)}
    read=lambda p:json.loads((root/p).read_text(encoding='utf-8'))
    jobs=read('examples/team-resources.json')
    capacities=read('examples/team-capacities.json')
    waves={}
    for workers in (1,2,4):
        for approved in (False,True):
            waves[f'{workers}:{int(approved)}']=agent_team.coordinate(
                jobs,limit=workers,approvals=['evaluate'] if approved else (),
                preview=True,resource_limits=capacities)
    profiles={k:{'en':v[0],'ru':v[1],'recipes':list(v[2]) or sorted(recipes)}
              for k,v in sorted(prompt_router.PROFILES.items())}
    previews={}
    for preset in creative_studio.PRESETS:
        for theme in creative_studio.THEMES:
            for lang in ('en','ru'):
                previews[f'{preset}:{theme}:{lang}']=creative_studio.payloads(preset,theme,lang)['preview.html'].decode('utf-8')
    return {'version':(root/'VERSION').read_text(encoding='utf-8').strip(),
            'counts':{'skills':len(read('catalog/skills.json')),'tools':len(tools),'commands':len(lab.COMMANDS),'recipes':len(recipes)},
            'reference_evidence':refs,'reference_counts':review_counts,'approvals':list(workflow_recipe.APPROVALS),
            'recipes':recipes,'profiles':profiles,'presets':list(creative_studio.PRESETS),
            'themes':list(creative_studio.THEMES),'previews':previews,
            'mcp':mcp_inventory.inventory('demo',{'tools':TOOLS})['tools'],'waves':waves}

def render(root=ROOT):
    raw=json.dumps(snapshot(root),ensure_ascii=True,sort_keys=True,separators=(',',':'))
    raw=raw.replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
    return TEMPLATE.replace('@@DATA@@',raw)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');a=p.parse_args()
    dest=ROOT/'docs/control-center.html';expected=render()
    if a.check:
        return int(not dest.is_file() or dest.read_text(encoding='utf-8')!=expected)
    dest.write_text(expected,encoding='utf-8',newline='\n')
    return 0

if __name__=='__main__':sys.exit(main())
