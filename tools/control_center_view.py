"""Self-contained control center view, with no executable command bridge."""
TEMPLATE=r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-src 'self'; base-uri 'none'; form-action 'none'">
<meta name="color-scheme" content="light dark"><title>GIDEON Control Center</title>
<style>
:root{color-scheme:light dark;--bg:#edf3f1;--panel:#fff;--ink:#172e2a;--muted:#526963;--line:#c8d8d1;--accent:#17654d;--soft:#e0f0e9}
@media(prefers-color-scheme:dark){:root{--bg:#101e21;--panel:#192c2e;--ink:#e7f6ef;--muted:#adc9bf;--line:#38534d;--accent:#a4eac3;--soft:#27433c}}
*{box-sizing:border-box}[hidden]{display:none!important}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif}
header,main,footer{max-width:1180px;margin:auto;padding:20px clamp(14px,4vw,36px)}header{padding-top:32px}h1{font-size:clamp(2rem,6vw,4rem);line-height:1.04;letter-spacing:-.05em;margin:.4em 0}h2{font-size:1.3rem;margin:0 0 .7em}a{color:var(--accent);text-underline-offset:3px}nav,.bar{display:flex;flex-wrap:wrap;gap:12px;align-items:center}nav{margin:12px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:16px;align-items:start}.panel,.metric{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px;min-width:0}.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:10px;margin-bottom:16px}.metric b{display:block;font-size:1.65rem;line-height:1.2}.muted{color:var(--muted);font-size:.875rem}
label{display:block;font-weight:600;margin-top:8px}select,textarea,button{font:inherit;color:inherit;background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:9px;min-height:44px;max-width:100%}select,textarea{width:100%;margin-bottom:8px}textarea{font:13px/1.55 ui-monospace,monospace;resize:vertical;min-height:86px}button{cursor:pointer}button[aria-pressed=true]{background:var(--soft)}:focus-visible{outline:3px solid var(--accent);outline-offset:3px}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:300px;overflow:auto;background:var(--bg);padding:10px;border-radius:8px;font-size:.8rem}iframe{display:block;width:100%;height:430px;border:1px solid var(--line);border-radius:10px}summary{cursor:pointer;color:var(--accent)}.reference-list{list-style:none;padding:0;overflow-wrap:anywhere}.reference-list li{padding:9px 0;border-bottom:1px solid var(--line)}.reference-list small{display:block;color:var(--muted)}p{margin:.5em 0 1em}footer{color:var(--muted)}
</style></head><body>
<header><div class="bar"><strong>GIDEON / OPEN LAB</strong><span id="version"></span><button id="en" aria-pressed="true" type="button">EN</button><button id="ru" aria-pressed="false" type="button" lang="ru">RU</button></div><h1>Control Center</h1>
<p class="muted" data-en>Offline workspace. Choose, review and copy commands; nothing is executed in the browser.</p><p class="muted" data-ru hidden>Локальный интерфейс. Выбирайте, проверяйте и копируйте команды; браузер ничего не исполняет.</p>
<nav><a href="index.html">Skills / Навыки</a><a href="studio.html">Studio / Задачи</a><a href="workbench.md">Guide / Инструкция</a><a href="control-center.md">Control Center guide</a></nav></header>
<main><div class="metrics" id="metrics"></div>
<div class="grid">
<section class="panel"><h2>01 / <span data-en>Workflow &amp; prompts</span><span data-ru hidden>Сценарии и промпты</span></h2>
<label for="profile">Profile / Профиль</label><select id="profile"></select><label for="recipe">Recipe / Сценарий</label><select id="recipe"></select>
<p id="profile-info" class="muted"></p><pre id="recipe-info" aria-live="polite"></pre>
<h3><span data-en>Source evidence</span><span data-ru hidden>Источники и лицензии</span></h3>
<p id="reference-counts" class="muted" role="status"></p><ul id="reference-list" class="reference-list"></ul>
<details><summary>Evidence details / Доказательства</summary><pre id="reference-evidence"></pre></details>
<p class="muted" data-en>Root-license observations only; no installation or runtime verification.</p><p class="muted" data-ru hidden>Проверены только исходные файлы лицензий; установка и запуск не проверялись.</p>
<details><summary>Approval gates / Согласования</summary><pre id="reference-approvals"></pre></details>
<label for="prompt-command">Compose command / Команда</label><textarea id="prompt-command" readonly></textarea><a href="index.html#chat-export">Chat export / Экспорт в чат</a> · <a href="prompt-router.md">Prompt Router</a></section>
<section class="panel"><h2>02 / Creative Studio</h2><label for="preset">Preset / Пресет</label><select id="preset"></select><label for="theme">Theme / Тема</label><select id="theme"></select>
<iframe sandbox="" id="preview" title="Original offline creative preview"></iframe><p class="muted" data-en>The cube image is schematic, not a GLB render.</p><p class="muted" data-ru hidden>Куб — схема, а не рендер GLB.</p>
<label for="creative-command">Build command / Команда</label><textarea id="creative-command" readonly></textarea><a href="creative-studio.md">Creative Studio guide</a></section>
<section class="panel"><h2>03 / MCP</h2><p class="muted" data-en>Bundled descriptors only. No external connection.</p><p class="muted" data-ru hidden>Встроенные дескрипторы. Без внешнего подключения.</p><label for="mcp-tool">Tool / Инструмент</label><select id="mcp-tool"></select><pre id="mcp-info"></pre><label for="mcp-command">Inventory command / Команда</label><textarea id="mcp-command" readonly>python tools/lab.py mcp-inventory --server demo inventory --builtin</textarea><a href="mcp-inventory.md">MCP guide</a></section>
<section class="panel"><h2>04 / <span data-en>Orchestration</span><span data-ru hidden>Оркестрация</span></h2>
<p class="muted" data-en>Synthetic jobs, two declared resource slots. Preview only.</p><p class="muted" data-ru hidden>Тестовые задания, два условных слота. Только предпросмотр.</p>
<label for="workers">Workers / Исполнители</label><select id="workers"><option>1</option><option selected>2</option><option>4</option></select>
<label><input id="approved" type="checkbox"> Include review gate / Разрешить этап evaluate</label><pre id="wave-info" aria-live="polite"></pre>
<label for="team-command">Preview command / Команда</label><textarea id="team-command" readonly></textarea><a href="team-resources.md">Resource policy / Лимиты</a> · <a href="studio.html">Task planner</a></section>
</div><noscript>Open the linked guides or enable JavaScript for offline previews.</noscript></main><footer>GIDEON Open Lab · Local previews · No external execution</footer>
<script id="data" type="application/json">@@DATA@@</script>
<script>
'use strict';
const d=JSON.parse(document.getElementById('data').textContent), $=id=>document.getElementById(id);
let lang='en';
function options(id,values,selected){const e=$(id);e.replaceChildren();for(const v of values){const o=document.createElement('option');o.value=v;o.textContent=v;e.append(o)}if(values.includes(selected))e.value=selected}
function set(id,value){$(id).textContent=value}
function info(id,value){set(id,JSON.stringify(value,null,2))}
function recipeOptions(){options('recipe',d.profiles[$('profile').value].recipes,$('recipe').value);prompt()}
function references(recipe){
 const counts=d.reference_counts;
 set('reference-counts',lang==='ru'?counts.reviewed+' проверено / '+counts.pending+' ожидают / '+counts.pinned+' закреплено':counts.reviewed+' reviewed / '+counts.pending+' pending / '+counts.pinned+' pinned');
 const rows=d.recipes[recipe].tools.map(n=>d.reference_evidence[n]);
 const list=$('reference-list');list.replaceChildren();
 for(const r of rows){
   const li=document.createElement('li'),b=document.createElement('b'),note=document.createElement('small');
   b.textContent=r.name;
   note.textContent=(r.license_review==='source-reviewed'?(lang==='ru'?'Источник проверен: ':'Source reviewed: ')+r.license_id:(lang==='ru'?'Лицензия ожидает проверки':'License review pending'))+' / '+(lang==='ru'?'Запуск не проверен':'Runtime not tested')+(r.pin?' / '+r.pin.commit.slice(0,12):'');
   li.append(b,note);list.append(li);
 }
 info('reference-evidence',rows);info('reference-approvals',d.approvals)
}
function prompt(){const p=$('profile').value,r=$('recipe').value;set('profile-info',d.profiles[p][lang]);info('recipe-info',d.recipes[r]);references(r);$('prompt-command').value='python tools/lab.py prompt-route compose "Synthetic task" --recipe '+r+' --profile '+p+' --lang '+lang}
function creative(){const p=$('preset').value,t=$('theme').value;const key=[p,t,lang].join(':');$('preview').srcdoc=d.previews[key];$('creative-command').value='python tools/lab.py creative build '+p+' --theme '+t+' --lang '+lang+' --output ../demo-'+p}
function mcp(){info('mcp-info',d.mcp.find(t=>t.name===$('mcp-tool').value))}
function team(){const w=$('workers').value,a=$('approved').checked;info('wave-info',d.waves[w+':'+Number(a)]);$('team-command').value='python tools/lab.py team examples/team-resources.json --resource-policy examples/team-capacities.json --workers '+w+(a?' --approve evaluate':'')}
function metrics(){const labels=lang==='en'?{skills:'Skills',tools:'References',commands:'CLI commands',recipes:'Recipes'}:{skills:'Навыки',tools:'Ресурсы',commands:'Команды CLI',recipes:'Сценарии'};const root=$('metrics');root.replaceChildren();for(const k of Object.keys(labels)){const card=document.createElement('div'),b=document.createElement('b'),s=document.createElement('span');card.className='metric';b.textContent=d.counts[k];s.textContent=labels[k];card.append(b,s);root.append(card)}}
function language(l){lang=l;document.documentElement.lang=l;for(const e of document.querySelectorAll('[data-en],[data-ru]'))e.hidden=!e.hasAttribute('data-'+l);for(const n of ['en','ru'])$(n).setAttribute('aria-pressed',String(n===l));metrics();prompt();creative()}
set('version',d.version);
options('profile',Object.keys(d.profiles),'general');options('preset',d.presets,'editorial-grid');options('theme',d.themes,'mint');options('mcp-tool',d.mcp.map(t=>t.name));recipeOptions();language('en');mcp();team();
$('profile').addEventListener('change',recipeOptions);$('recipe').addEventListener('change',prompt);
$('preset').addEventListener('change',creative);$('theme').addEventListener('change',creative);$('mcp-tool').addEventListener('change',mcp);
$('workers').addEventListener('change',team);$('approved').addEventListener('change',team);
$('en').addEventListener('click',()=>language('en'));$('ru').addEventListener('click',()=>language('ru'));
for(const e of document.querySelectorAll('textarea[readonly]'))e.addEventListener('focus',()=>e.select());
</script></body></html>
'''
