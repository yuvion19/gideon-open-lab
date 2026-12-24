"""Generate a self-contained bilingual HTML directory from original skills and catalog."""
from pathlib import Path
from html import escape
import argparse
import json
import sys
from urllib.parse import urlparse
if __package__:
    from . import workbench, control_center
    from .catalog_widget import render_catalog, render_packs, CSS as CATALOG_CSS, JS as CATALOG_JS
    from .task_builder import HTML as BRIEF_HTML, CSS as BRIEF_CSS, JS as BRIEF_JS
    from .router_widget import HTML as ROUTER_HTML, CSS as ROUTER_CSS, script as router_script
    from .chat_export_widget import render_widget, script as chat_script, CSS as CHAT_CSS, NAV as CHAT_NAV
else:
    import workbench, control_center
    from catalog_widget import render_catalog, render_packs, CSS as CATALOG_CSS, JS as CATALOG_JS
    from task_builder import HTML as BRIEF_HTML, CSS as BRIEF_CSS, JS as BRIEF_JS
    from router_widget import HTML as ROUTER_HTML, CSS as ROUTER_CSS, script as router_script
    from chat_export_widget import render_widget, script as chat_script, CSS as CHAT_CSS, NAV as CHAT_NAV

ROOT = Path(__file__).resolve().parents[1]


def safe_url(value: str) -> str:
    u = urlparse(value)
    if u.scheme != 'https' or not u.hostname or u.username or u.password:
        raise ValueError('only public HTTPS links without credentials are allowed')
    return escape(value, quote=True)


def render(root: Path = ROOT) -> str:
    entries = json.loads((root / 'catalog/skills.json').read_text(encoding='utf-8'))
    tools = json.loads((root / 'catalog/tools.json').read_text(encoding='utf-8'))
    version = escape((root / 'VERSION').read_text(encoding='utf-8').strip())
    cards = []
    for e in sorted(entries, key=lambda e: e['name']):
        slug = escape(e['name'], quote=True)
        raw = (root / 'skills' / e['name'] / 'SKILL.md').read_text(encoding='utf-8')
        raw_ru = (root / 'skills' / e['name'] / 'SKILL.ru.md').read_text(encoding='utf-8')
        desc = next(line.removeprefix('description: ').strip('"') for line in raw.splitlines() if line.startswith('description: '))
        keywords = ' '.join(e['keywords'])
        search = escape(' '.join([e['name'], e['title'], e['title_ru'], desc, e['summary_ru'], keywords]), quote=True)
        cards.append(f'''<article class="skill" data-category="{escape(e['category'], quote=True)}" data-search="{search}" id="skill-{slug}">
<div class="tag">{escape(e['category'])}</div><h3><span data-en>{escape(e['title'])}</span><span data-ru hidden>{escape(e['title_ru'])}</span></h3>
<p><span data-en>{escape(desc)}</span><span data-ru hidden>{escape(e['summary_ru'])}</span></p>
<details><summary><span data-en>View instructions</span><span data-ru hidden>Инструкция</span></summary><p class="muted">SKILL.md · Apache-2.0 · EN / RU</p><pre id="source-{slug}" data-en lang="en">{escape(raw)}</pre><pre id="source-{slug}-ru" data-ru lang="ru" hidden>{escape(raw_ru)}</pre><button type="button" class="copy" data-copy="source-{slug}" hidden><span data-en>Copy SKILL.md</span><span data-ru hidden>Копировать SKILL.md</span></button></details></article>''')
    categories = sorted({e['category'] for e in entries})
    options = ''.join(f'<option value="{escape(c, quote=True)}">{escape(c)}</option>' for c in categories)
    links = render_catalog(tools)
    pack_entries = json.loads((root/'catalog/packs.json').read_text(encoding='utf-8'))
    packs = render_packs(pack_entries)
    chat = render_widget(entries,pack_entries)
    skill_options = ''.join(f'<option value="{escape(e["name"], quote=True)}">{escape(e["title"])} / {escape(e["title_ru"])}</option>' for e in sorted(entries,key=lambda e:e['name']))
    brief = BRIEF_HTML.replace('__SKILL_OPTIONS__', skill_options).replace('<div class="brief-actions">', ROUTER_HTML+'<div class="brief-actions">')
    rules = json.loads((root/'catalog/router-rules.json').read_text(encoding='utf-8'))
    recipes = escape((root / 'docs/recipes.md').read_text(encoding='utf-8'))
    return '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="description" content="Explore 100 bilingual AI agent skills, offline Python engineering tools, MCP workflows, practical examples and reproducible checks. Free-first and open source."><meta property="og:type" content="website"><meta property="og:site_name" content="GIDEON Open Lab"><meta property="og:title" content="GIDEON Open Lab — Open-source AI Agent Skills &amp; Python Tools"><meta property="og:description" content="Explore 100 bilingual AI agent skills, offline Python engineering tools, MCP workflows, practical examples and reproducible checks. Free-first and open source."><meta name="twitter:card" content="summary"><meta name="twitter:title" content="GIDEON Open Lab — Open-source AI Agent Skills &amp; Python Tools"><meta name="twitter:description" content="Explore 100 bilingual AI agent skills, offline Python engineering tools, MCP workflows, practical examples and reproducible checks. Free-first and open source."><title>GIDEON Open Lab — Open-source AI Agent Skills &amp; Python Tools</title><style>
:root{color-scheme:light dark;--bg:#f4f6fa;--surface:#fff;--text:#14213a;--muted:#4b5a73;--line:#cbd5e1;--accent:#1555a8;--tag:#e5edf8} @media(prefers-color-scheme:dark){:root{--bg:#0e1522;--surface:#172236;--text:#edf4ff;--muted:#c0ccdf;--line:#43536d;--accent:#9accff;--tag:#263b57}}
*{box-sizing:border-box}[hidden]{display:none!important}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.6 system-ui,sans-serif}a{color:var(--accent);text-underline-offset:3px}a:hover{text-decoration-thickness:2px}:focus-visible{outline:3px solid var(--accent);outline-offset:3px}header,main,footer{max-width:1180px;margin:auto;padding:24px clamp(16px,4vw,48px)}header{padding-top:48px}h1{font-size:clamp(2.6rem,7vw,5rem);line-height:1.04;letter-spacing:-.055em;margin:12px 0 16px}h2{font-size:1.55rem;margin:32px 0 10px}h3{font-size:1.07rem;line-height:1.35;margin:10px 0}p{margin:8px 0 14px}.lead{font-size:1.15rem;max-width:750px}.eyebrow{letter-spacing:.13em;font-weight:700;font-size:.75rem;color:var(--accent)}.bar{display:flex;gap:12px;flex-wrap:wrap;align-items:end;justify-content:space-between}.bar>div{flex:1;min-width:min(100%,210px)}label{display:block;font-weight:600;margin-bottom:4px}input,select,button{font:inherit;color:var(--text);background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:10px 12px;min-height:44px}input,select{width:100%}button{cursor:pointer}button[aria-pressed=true]{background:var(--tag);border-color:var(--accent)}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,275px),1fr));gap:14px;align-items:start}.skill,.panel{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:18px;min-width:0}.tag{display:inline-block;background:var(--tag);color:var(--text);padding:2px 8px;border-radius:6px;font-size:.75rem}.muted{color:var(--muted);font-size:.875rem}summary{cursor:pointer;font-weight:650;color:var(--accent);padding:6px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:420px;overflow:auto;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:12px;font:13px/1.6 ui-monospace,monospace}.copy{margin-top:4px}.links{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:8px}.links li{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;border-bottom:1px solid var(--line);padding:7px 0}.skip{position:absolute;left:8px;top:-100px;background:var(--surface);padding:8px}.skip:focus{top:8px}nav{display:flex;gap:14px;flex-wrap:wrap}footer{border-top:1px solid var(--line)}.count{font-variant-numeric:tabular-nums}.lang{display:flex;gap:8px;justify-content:flex-end}noscript{display:block;margin:12px 0;color:var(--muted)}
''' + BRIEF_CSS + ROUTER_CSS + CATALOG_CSS + CHAT_CSS + workbench.CSS + '''
</style></head><body><a class="skip" href="#main">Skip to content</a><header>
<div id="lab-top"><div class="brand"><svg viewBox="0 0 36 36" aria-hidden="true"><rect width="36" height="36" rx="10" fill="#11584f"/><path d="M25 10a11 11 0 1 0 3 12v-5H17" fill="none" stroke="#b4ffca" stroke-width="3"/><circle cx="27" cy="9" r="3" fill="#ffbe86"/></svg><h1>GIDEON Open Lab</h1></div><div class="lang" id="languages" hidden><button type="button" data-language="en" aria-pressed="true">EN</button><button type="button" data-language="ru" aria-pressed="false" lang="ru">RU</button></div></div>
<nav aria-label="Sections"><a href="control-center.html"><span data-en>Control Center</span><span data-ru hidden>Центр управления</span></a><a href="#launch"><span data-en>Start</span><span data-ru hidden>Старт</span></a><a href="#academy"><span data-en>Academy</span><span data-ru hidden>Практикум</span></a>''' + CHAT_NAV + '''<a href="#task-builder"><span data-en>Build a brief</span><span data-ru hidden>Конструктор задания</span></a><a href="#skills"><span data-en>Skills</span><span data-ru hidden>Навыки</span></a><a href="#packs"><span data-en>Packs</span><span data-ru hidden>Наборы</span></a><a href="#catalog"><span data-en>Tools</span><span data-ru hidden>Инструменты</span></a><a href="#recipes"><span data-en>Workflows</span><span data-ru hidden>Сценарии</span></a><a href="starter.html"><span data-en>Web starter</span><span data-ru hidden>Веб-шаблон</span></a><a href="studio.html"><span data-en>Studio planner</span><span data-ru hidden>Планировщик Studio</span></a></nav></header>
<main id="main">''' + workbench.intro(version) + brief + chat + '''<section id="skills"><h2><span data-en>Reusable skills</span><span data-ru hidden>Готовые навыки</span></h2><p data-en>Text instructions for AI assistants, not autonomous services. All skills include complete English and Russian instructions.</p><p data-ru hidden>Текстовые инструкции для ИИ, не автономные сервисы. Полные инструкции доступны на русском и английском.</p><div id="filters" class="bar" hidden><div><label for="search"><span data-en>Search skills</span><span data-ru hidden>Поиск навыков</span></label><input id="search" type="search" autocomplete="off" placeholder="HTML, tests, контекст…"></div><div><label for="category"><span data-en>Category</span><span data-ru hidden>Категория</span></label><select id="category"><option value="">All / Все</option>''' + options + '''</select></div><button id="clear" type="button"><span data-en>Reset</span><span data-ru hidden>Сбросить</span></button></div><p id="count" class="muted count" role="status" aria-live="polite">''' + str(len(entries)) + ''' skills</p><noscript>All instructions are available below. Enable JavaScript for filters and language switching.</noscript><div class="grid">''' + '\n'.join(cards) + '''</div><p id="no-results" hidden><span data-en>No matching skills. Try other keywords.</span><span data-ru hidden>Нет подходящих навыков. Попробуйте другие слова.</span></p><p id="feedback" role="status" aria-live="polite" class="muted"></p></section>
''' + packs + '''<section id="catalog"><h2>''' + str(len(tools)) + ''' <span data-en>upstream references</span><span data-ru hidden>внешних ресурсов</span></h2><p data-en>External references only. Where shown, licensing information comes from upstream sources; runtime and dependency licenses have not been independently tested.</p><p data-ru hidden>Внешние ресурсы. Сведения о лицензии приводятся по первичным источникам, если указаны. Запуск программ и лицензии зависимостей независимо не проверены.</p>''' + links + '''</section>
<section id="recipes"><h2><span data-en>Practical workflows</span><span data-ru hidden>Практические сценарии</span></h2><div class="panel"><pre>''' + recipes + '''</pre></div></section></main><footer><p>GIDEON Open Lab · ''' + version + ''' · Apache-2.0 (skills and code); CC BY 4.0 (original educational prose)</p><p><a href="https://www.apache.org/licenses/LICENSE-2.0">Apache-2.0</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · <a href="https://agentskills.io/specification">Agent Skills format</a></p></footer>
<script>
'use strict';
const cards=[...document.querySelectorAll('.skill')], search=document.getElementById('search'), category=document.getElementById('category');
let language='en';
function filter(){const words=search.value.normalize('NFKC').toLowerCase().trim().split(/\\s+/).filter(Boolean);let n=0;for(const c of cards){const hay=c.dataset.search.normalize('NFKC').toLowerCase();const show=(!category.value||c.dataset.category===category.value)&&words.every(w=>hay.includes(w));c.hidden=!show;if(show)n++;}document.getElementById('count').textContent=language==='ru'?`${n} из ${cards.length} навыков`:`${n} of ${cards.length} skills`;document.getElementById('no-results').hidden=n!==0;}
function changeLanguage(lang){language=lang;document.documentElement.lang=lang;for(const el of document.querySelectorAll('[data-en],[data-ru]'))el.hidden=!(lang==='en'?el.hasAttribute('data-en'):el.hasAttribute('data-ru'));for(const b of document.querySelectorAll('[data-language]'))b.setAttribute('aria-pressed',String(b.dataset.language===lang));document.getElementById('feedback').textContent='';filter();}
async function copySource(button){const source=document.getElementById(button.dataset.copy+(language==='ru'?'-ru':''));const status=document.getElementById('feedback');try{if(!navigator.clipboard||!navigator.clipboard.writeText)throw new Error('clipboard unavailable');await navigator.clipboard.writeText(source.textContent);status.textContent=language==='ru'?'Инструкция скопирована.':'Instructions copied.';}catch{const selection=window.getSelection();if(selection){const range=document.createRange();range.selectNodeContents(source);selection.removeAllRanges();selection.addRange(range);}status.textContent=language==='ru'?'Выделите или скопируйте инструкцию вручную.':'Copy the selected instructions manually.';}}
for(const b of document.querySelectorAll('[data-language]'))b.addEventListener('click',()=>changeLanguage(b.dataset.language));for(const b of document.querySelectorAll('[data-copy]')){b.hidden=false;b.addEventListener('click',()=>copySource(b));}search.addEventListener('input',filter);category.addEventListener('change',filter);document.getElementById('clear').addEventListener('click',()=>{search.value='';category.value='';filter();search.focus();});document.getElementById('languages').hidden=false;document.getElementById('filters').hidden=false;filter();
''' + BRIEF_JS + router_script(entries,rules) + CATALOG_JS + chat_script(pack_entries) + workbench.script() + '''
</script></body></html>\n'''


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    out = ROOT / 'docs/index.html'
    expected = render()
    center = ROOT / "docs/control-center.html"
    expected_center = control_center.render()
    if a.check:
        if not out.is_file() or out.read_text(encoding='utf-8') != expected:
            print('FAIL: regenerate docs/index.html with python tools/build_site.py')
            return 1
        if not center.is_file() or center.read_text(encoding="utf-8") != expected_center:
            print("FAIL: regenerate docs/control-center.html with python tools/build_site.py")
            return 1
        print('PASS: generated site matches sources')
    else:
        out.write_text(expected, encoding='utf-8', newline='\n')
        center.write_text(expected_center,encoding="utf-8",newline="\n")
        print('Generated docs/index.html and docs/control-center.html')
    return 0


if __name__ == '__main__':
    sys.exit(main())
