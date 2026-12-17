"""Offline search and evidence filters for the external catalog."""
from html import escape
from urllib.parse import urlparse


def url(value):
    p=urlparse(value)
    if p.scheme!='https' or not p.hostname or p.username or p.password or any(ord(c)<33 or c=='\\' for c in value):
        raise ValueError('unsafe catalog link')
    return escape(value,quote=True)


def render_catalog(entries):
    items=[]
    for row in sorted(entries,key=lambda r:r['name'].casefold()):
        reviewed=row['license_review']=='source-reviewed'
        searchable=' '.join(row.get(k,'') for k in ('name','category','license_id','license_scope'))
        if reviewed:
            evidence=f'''<p class="muted"><a href="{url(row['license_source'])}" rel="noopener noreferrer">{escape(row['license_id'])}</a> · {escape(row['license_checked'])}<br>{escape(row['license_scope'])}</p>'''
        else:
            evidence='<p class="muted"><span data-en>License review pending</span><span data-ru hidden>Лицензия не проверена</span></p>'
        items.append(f'''<li class="catalog-item" data-catalog-category="{escape(row['category'],quote=True)}" data-reviewed="{str(reviewed).lower()}" data-catalog-search="{escape(searchable,quote=True)}"><div><a href="{url(row['url'])}" rel="noopener noreferrer"><strong>{escape(row['name'])}</strong></a> <span class="tag">{escape(row['category'])}</span>{evidence}<p class="muted"><span data-en>Runtime: not tested</span><span data-ru hidden>Запуск: не проверен</span></p></div></li>''')
    opts=''.join(f'<option value="{escape(c,quote=True)}">{escape(c)}</option>' for c in sorted({r['category'] for r in entries}))
    return '''<div id="catalog-filters" class="bar" hidden><div><label for="tool-search"><span data-en>Search tools or licenses</span><span data-ru hidden>Поиск инструментов и лицензий</span></label><input id="tool-search" type="search" autocomplete="off" placeholder="MIT, Blender…"></div><div><label for="tool-category"><span data-en>Category</span><span data-ru hidden>Категория</span></label><select id="tool-category"><option value="">All / Все</option>'''+opts+'''</select></div><div><label for="tool-evidence"><span data-en>License evidence</span><span data-ru hidden>Сведения о лицензии</span></label><select id="tool-evidence"><option value="">All / Все</option><option value="true">Source reviewed / Источник проверен</option><option value="false">Pending / Не проверено</option></select></div><button type="button" id="tool-reset"><span data-en>Reset</span><span data-ru hidden>Сбросить</span></button></div><p class="muted" id="tool-count" role="status" aria-live="polite"></p><ul class="links catalog-grid">'''+''.join(items)+'''</ul>'''


def render_packs(packs):
    cards=[]
    for p in packs:
        names=', '.join(p['skills'])
        name=escape(p['name'])
        cards.append(f'''<article class="panel pack-card"><h3><span data-en>{escape(p['title'])}</span><span data-ru hidden>{escape(p['title_ru'])}</span></h3><p class="muted">{escape(names)}</p><pre>python tools/install_pack.py {name} --target ./local-skills</pre></article>''')
    return '''<section id="packs"><h2><span data-en>Skill packs</span><span data-ru hidden>Наборы навыков</span></h2><p data-en>Run these preview commands from the extracted source tree. Add --apply only after reviewing the paths. No existing skill is overwritten.</p><p data-ru hidden>Команды предварительного просмотра запускаются из распакованного репозитория. Добавляйте --apply только после проверки путей. Существующие навыки не перезаписываются.</p><div class="grid">'''+''.join(cards)+'''</div></section>'''

CSS='''
.catalog-grid li{display:block;align-self:start;padding:12px;border:1px solid var(--line);border-radius:10px;background:var(--surface);min-width:0;overflow-wrap:anywhere}.catalog-grid p{margin:5px 0}.pack-card pre{max-height:none;overflow-wrap:anywhere}
'''
JS='''
const toolItems=[...document.querySelectorAll('.catalog-item')];
const toolSearch=document.getElementById('tool-search'),toolCategory=document.getElementById('tool-category'),toolEvidence=document.getElementById('tool-evidence');
function filterCatalog(){let n=0;const words=toolSearch.value.normalize('NFKC').toLowerCase().trim().split(/\\s+/).filter(Boolean);for(const item of toolItems){const show=(!toolCategory.value||item.dataset.catalogCategory===toolCategory.value)&&(!toolEvidence.value||item.dataset.reviewed===toolEvidence.value)&&words.every(w=>item.dataset.catalogSearch.normalize('NFKC').toLowerCase().includes(w));item.hidden=!show;if(show)n++;}document.getElementById('tool-count').textContent=language==='ru'?`${n} из ${toolItems.length} ресурсов`:`${n} of ${toolItems.length} resources`;}
toolSearch.addEventListener('input',filterCatalog);toolCategory.addEventListener('change',filterCatalog);toolEvidence.addEventListener('change',filterCatalog);document.getElementById('tool-reset').addEventListener('click',()=>{toolSearch.value='';toolCategory.value='';toolEvidence.value='';filterCatalog();toolSearch.focus();});for(const b of document.querySelectorAll('[data-language]'))b.addEventListener('click',filterCatalog);document.getElementById('catalog-filters').hidden=false;filterCatalog();
'''
