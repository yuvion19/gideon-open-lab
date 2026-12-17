"""Render the offline chat exporter using the catalog's existing skill text."""
from html import escape
import json

if __package__:
    from .chat_export import INTRO, TASK, DEFAULT_CHARS, MAX_CHARS
else:
    from chat_export import INTRO, TASK, DEFAULT_CHARS, MAX_CHARS

CSS = '''
.chat-choices{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:7px;max-height:300px;overflow:auto;padding:6px;border:1px solid var(--line);border-radius:8px}
.chat-choices label{display:flex;align-items:flex-start;gap:8px;font-size:.92rem;font-weight:500;min-height:44px;padding:6px;overflow-wrap:anywhere}.chat-choices input{width:20px;height:20px;min-height:20px;flex-shrink:0;margin:4px 0}.chat-output{width:100%;min-height:180px;resize:vertical;font:13px/1.5 ui-monospace,monospace;color:var(--text);background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:12px}.chat-actions{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}.chat-field{min-width:0;margin-bottom:12px}.chat-actions button:disabled{opacity:.5;cursor:default}#chat-status{overflow-wrap:anywhere}
'''
NAV = '<a href="#chat-export"><span data-en>Chat export (preview)</span><span data-ru hidden>Экспорт в чат (предпросмотр)</span></a>'


def render_widget(entries, packs):
    def search_text(e):
        return escape(' '.join([e['name'], e['title'], e['title_ru'], e['summary_ru'], *e['keywords']]), quote=True)
    skills = ''.join(f'<label data-chat-search="{search_text(e)}"><input type="checkbox" value="{escape(e["name"],quote=True)}" data-chat-skill><span><span data-en>{escape(e["title"])}</span><span data-ru hidden>{escape(e["title_ru"])}</span></span></label>' for e in sorted(entries,key=lambda e:e['name']))
    opts = ''.join(f'<option value="{escape(p["name"],quote=True)}">{escape(p["title"])} / {escape(p["title_ru"])}</option>' for p in packs)
    return '''<section id="chat-export"><h2><span data-en>Chat prompt exporter — preview</span><span data-ru hidden>Экспорт навыков в чат — предварительная версия</span></h2>
<p data-en>Choose skills or one pack, then copy a complete prompt to your preferred AI chat. Works locally; no account or API. Review the text and fill in the task yourself. Never include secrets.</p><p data-ru hidden>Выберите навыки или один набор, затем скопируйте готовый промпт в любой чат ИИ. Работает локально, без аккаунта и API. Проверьте текст и заполните задачу самостоятельно. Не добавляйте секреты.</p>
<noscript>JavaScript required for export / Для экспорта нужен JavaScript.</noscript><div class="panel" id="chat-panel" hidden>
<div class="chat-field"><label for="chat-pack"><span data-en>Pack or manual selection</span><span data-ru hidden>Набор или ручной выбор</span></label><select id="chat-pack"><option value="">Manual / Вручную</option>''' + opts + '''</select></div>
<div class="chat-field" id="chat-manual"><details open><summary><span data-en>Select skills</span><span data-ru hidden>Выбрать навыки</span></summary><label for="chat-search"><span data-en>Find skills by name or keyword</span><span data-ru hidden>Найти навыки по названию или ключевому слову</span></label><div class="bar"><div><input id="chat-search" type="search" autocomplete="off" maxlength="200" placeholder="HTML, tests, контекст…"></div><button id="chat-search-clear" type="button"><span data-en>Clear filter</span><span data-ru hidden>Очистить фильтр</span></button></div><p id="chat-selection-count" class="muted" role="status" aria-live="polite"></p><p id="chat-no-results" hidden><span data-en>No matching skills. Your existing selections are kept.</span><span data-ru hidden>Нет подходящих навыков. Ваш выбор сохранён.</span></p><div class="chat-choices" role="group" aria-label="Skills / Навыки">''' + skills + '''</div></details></div>
<div class="bar"><div><label for="chat-lang"><span data-en>Prompt language</span><span data-ru hidden>Язык промпта</span></label><select id="chat-lang"><option value="en">English</option><option value="ru">Русский</option></select></div><div><label for="chat-budget"><span data-en>Character limit (not tokens)</span><span data-ru hidden>Лимит символов (не токенов)</span></label><input id="chat-budget" type="number" min="1" max="''' + str(MAX_CHARS) + '''" step="1" value="''' + str(DEFAULT_CHARS) + '''" inputmode="numeric"></div></div>
<div class="chat-actions"><button type="button" id="chat-generate"><span data-en>Generate prompt</span><span data-ru hidden>Сформировать промпт</span></button><button type="button" id="chat-reset"><span data-en>Reset</span><span data-ru hidden>Сбросить</span></button></div><p id="chat-status" class="muted" role="status" aria-live="polite"></p>
<label for="chat-output"><span data-en>Generated prompt</span><span data-ru hidden>Готовый промпт</span></label><textarea class="chat-output" id="chat-output" readonly rows="10" spellcheck="false"></textarea>
<div class="chat-actions"><button id="chat-copy" type="button" disabled><span data-en>Copy</span><span data-ru hidden>Копировать</span></button><button id="chat-save" type="button" disabled><span data-en>Save text</span><span data-ru hidden>Сохранить текст</span></button></div><p class="muted" data-en>Apache-2.0 instructions. The character count is not a token estimate. Export does not execute an AI model.</p><p class="muted" data-ru hidden>Инструкции Apache-2.0. Число символов не является оценкой токенов. Экспорт не запускает нейросеть.</p></div></section>'''


def script(packs):
    data = json.dumps({'intro':INTRO,'task':TASK,'packs':{p['name']:p['skills'] for p in packs},'max':MAX_CHARS,'default':DEFAULT_CHARS},ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
    return '''
;(()=>{'use strict';
const config=''' + data + ''', get=id=>document.getElementById(id);
const pack=get('chat-pack'), lang=get('chat-lang'), budget=get('chat-budget'), output=get('chat-output'), status=get('chat-status'), copy=get('chat-copy'), save=get('chat-save'), manual=get('chat-manual');
const boxes=[...document.querySelectorAll('[data-chat-skill]')], search=get('chat-search');
let generation=0, message=['',''];
function show(){status.textContent=message[document.documentElement.lang==='ru'?1:0];}
function report(en,ru){message=[en,ru];show();}
function clear(){generation++;output.value='';copy.disabled=true;save.disabled=true;report('','');}
function filterSkills(){const words=search.value.normalize('NFKC').toLowerCase().trim().split(/\\s+/).filter(Boolean);let visible=0;for(const box of boxes){const row=box.closest('[data-chat-search]');const match=words.every(word=>row.dataset.chatSearch.normalize('NFKC').toLowerCase().includes(word));row.hidden=!match;if(match)visible++;}get('chat-no-results').hidden=visible!==0;const selected=boxes.filter(b=>b.checked).length;get('chat-selection-count').textContent=document.documentElement.lang==='ru'?visible+' из '+boxes.length+' · выбрано '+selected:visible+' of '+boxes.length+' · '+selected+' selected';}
function mode(){manual.hidden=Boolean(pack.value);for(const box of boxes)box.disabled=Boolean(pack.value);clear();filterSkills();}
function generate(){clear();const language=lang.value, limit=Number(budget.value);if(!Object.prototype.hasOwnProperty.call(config.intro,language)||!Number.isInteger(limit)||limit<1||limit>config.max){report('Enter a valid character limit (1–'+config.max+').','Укажите допустимый лимит символов (1–'+config.max+').');return;}
const names=pack.value?config.packs[pack.value]:boxes.filter(b=>b.checked).map(b=>b.value);
if(!Array.isArray(names)||!names.length){report('Select at least one skill or a pack.','Выберите хотя бы один навык или набор.');return;}
const parts=['# GIDEON Open Lab','Apache-2.0 | https://github.com/yuvion19/gideon-open-lab',config.intro[language]];
for(const name of names){const source=get('source-'+name+(language==='ru'?'-ru':''));if(!source){report('Bundled skill missing.','Не найден исходный навык.');return;}parts.push('## '+name,source.textContent.trim());}
const result=parts.join('\\n\\n')+'\\n'+config.task[language], n=Array.from(result).length;
if(n>limit){report('Character budget exceeded: '+n+' > '+limit+'. Choose fewer skills.','Превышен лимит: '+n+' > '+limit+'. Выберите меньше навыков.');return;}
output.value=result;copy.disabled=false;save.disabled=false;report(n+' characters · '+names.length+' skills',n+' символов · '+names.length+' навыков');}
pack.addEventListener('change',mode);lang.addEventListener('change',clear);budget.addEventListener('input',clear);search.addEventListener('input',filterSkills);get('chat-search-clear').addEventListener('click',()=>{search.value='';filterSkills();search.focus();});for(const box of boxes)box.addEventListener('change',()=>{clear();filterSkills();});
get('chat-generate').addEventListener('click',generate);get('chat-reset').addEventListener('click',()=>{pack.value='';lang.value=document.documentElement.lang==='ru'?'ru':'en';budget.value=String(config.default);search.value='';for(const box of boxes)box.checked=false;mode();});
copy.addEventListener('click',async()=>{if(!output.value)return;const id=generation;try{if(!navigator.clipboard||!navigator.clipboard.writeText)throw Error('clipboard');await navigator.clipboard.writeText(output.value);if(id===generation)report('Copied.','Скопировано.');}catch{if(id===generation){output.focus();output.select();report('Copy the selected text manually.','Скопируйте выделенный текст вручную.');}}});
save.addEventListener('click',()=>{if(!output.value)return;const url=URL.createObjectURL(new Blob([output.value],{type:'text/plain;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='gideon-chat-'+lang.value+'.txt';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);});
for(const b of document.querySelectorAll('[data-language]'))b.addEventListener('click',()=>{show();filterSkills();});
get('chat-panel').hidden=false;mode();
})();
'''
