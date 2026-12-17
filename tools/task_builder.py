"""Static bilingual task-brief builder fragment (no network, storage or API)."""

HTML = '''<section id="task-builder"><h2><span data-en>Task brief builder</span><span data-ru hidden>Конструктор задания для ИИ</span></h2>
<p data-en>Prepare a reusable brief for any chat or coding assistant. Keep secrets and personal information out. Inputs stay on this page.</p><p data-ru hidden>Подготовьте задание для любого чата или ИИ-разработчика. Не вводите секреты и личные данные. Введённое остаётся на этой странице.</p>
<noscript>Enable JavaScript to generate a brief; or use the workflow templates below.</noscript><div id="brief-panel" class="panel" hidden>
<label for="brief-goal"><span data-en>Goal (required)</span><span data-ru hidden>Цель (обязательно)</span></label><textarea id="brief-goal" maxlength="4000" rows="3"></textarea>
<label for="brief-context"><span data-en>Existing project and relevant facts</span><span data-ru hidden>Существующий проект и важные факты</span></label><textarea id="brief-context" maxlength="4000" rows="3"></textarea>
<label for="brief-limits"><span data-en>Constraints and permissions</span><span data-ru hidden>Ограничения и разрешения</span></label><textarea id="brief-limits" maxlength="4000" rows="3"></textarea>
<label for="brief-checks"><span data-en>Acceptance criteria and tests</span><span data-ru hidden>Критерии приёмки и тесты</span></label><textarea id="brief-checks" maxlength="4000" rows="3"></textarea>
<label for="brief-skill"><span data-en>Optional skill</span><span data-ru hidden>Дополнительный навык</span></label><select id="brief-skill"><option value="">None / Нет</option>__SKILL_OPTIONS__</select>
<div class="brief-actions"><button type="button" id="brief-generate"><span data-en>Generate brief</span><span data-ru hidden>Сформировать задание</span></button><button type="button" id="brief-reset"><span data-en>Clear fields</span><span data-ru hidden>Очистить поля</span></button></div>
<label for="brief-output"><span data-en>Generated brief</span><span data-ru hidden>Готовое задание</span></label><textarea id="brief-output" rows="12" readonly></textarea><button type="button" id="brief-copy"><span data-en>Copy brief</span><span data-ru hidden>Копировать задание</span></button><p id="brief-status" role="status" aria-live="polite" class="muted"></p></div></section>'''

CSS = '''textarea{font:inherit;width:100%;resize:vertical;min-height:84px;border:1px solid var(--line);border-radius:8px;padding:10px 12px;color:var(--text);background:var(--surface);margin-bottom:12px}#brief-output{font:13px/1.6 ui-monospace,monospace}.brief-actions{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}#brief-panel{max-width:760px}'''

JS = r'''
const briefIds=['goal','context','limits','checks'];
const briefEl=k=>document.getElementById('brief-'+k);
function generateBrief(){
 const ru=language==='ru', status=briefEl('status');
 const vals=briefIds.map(k=>briefEl(k).value.trim());
 if(!vals[0]){briefEl('output').value='';status.textContent=ru?'Укажите цель.':'Enter a goal.';briefEl('goal').focus();return;}
 const labels=ru?['Цель','Контекст','Ограничения и разрешения','Критерии приёмки']:['Goal','Context','Constraints and permissions','Acceptance criteria'];
 const missing=ru?'Не указано; не додумывай факты.':'Not provided; do not invent facts.';
 let out=labels.map((l,i)=>'## '+l+'\n'+(vals[i]||missing)).join('\n\n');
 out+='\n\n## '+(ru?'Порядок работы':'Working rules')+'\n'+(ru?'Продолжай существующую работу. Проверяй факты, делай минимальные изменения, запускай доступные тесты. Не публикуй, не трать деньги и не меняй данные без необходимых разрешений. Сообщи результаты, ошибки и непроверенные допущения.':'Continue existing work. Verify facts, make scoped changes and run available tests. Do not publish, spend money or change data without required authorization. Report results, errors and unverified assumptions.');
 const skill=briefEl('skill').value;
 if(skill){const node=document.getElementById('source-'+skill+(ru?'-ru':''));if(node)out+='\n\n## '+(ru?'Инструкция навыка':'Skill instructions')+'\n'+node.textContent;}
 briefEl('output').value=out;status.textContent=ru?'Задание готово. Проверьте его перед отправкой.':'Brief ready. Review before sharing.';
}
for(const k of [...briefIds,'skill'])briefEl(k).addEventListener('input',()=>{briefEl('output').value='';briefEl('status').textContent='';});
briefEl('generate').addEventListener('click',generateBrief);
briefEl('reset').addEventListener('click',()=>{for(const k of [...briefIds,'skill','output'])briefEl(k).value='';briefEl('status').textContent='';briefEl('goal').focus();});
briefEl('copy').addEventListener('click',async()=>{const out=briefEl('output'),ru=language==='ru';if(!out.value){briefEl('status').textContent=ru?'Сначала сформируйте задание.':'Generate a brief first.';return;}try{if(!navigator.clipboard||!navigator.clipboard.writeText)throw Error();await navigator.clipboard.writeText(out.value);briefEl('status').textContent=ru?'Скопировано.':'Copied.';}catch{out.focus();out.select();briefEl('status').textContent=ru?'Скопируйте выделенный текст вручную.':'Copy the selected text manually.';}});
for(const b of document.querySelectorAll('[data-language]'))b.addEventListener('click',()=>{if(briefEl('output').value)generateBrief();});
briefEl('panel').hidden=false;
'''
