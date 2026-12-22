"""Small offline workbench layered on top of the original skill catalog."""
import json

# English and Russian examples use the same local command. Answers are zero-based.
LESSONS=[
 ("Smart Router","Подбор навыка","Review a repository with a typo in the request. Inspect the matching words, then read the skill.","Введите запрос с опечаткой. Посмотрите, какие слова сработали, и прочитайте предложенную инструкцию.",
  'route "Review this repositroy" --json',"What did the router do?","Что сделал подборщик?",["Ran the review","Suggested a skill"],["Провёл проверку","Предложил навык"],1),
 ("Installer","Установка","Preview two skills. Review both destinations before adding --apply to copy files.","Проверьте пути установки двух навыков. Для копирования добавьте --apply после проверки.",
  'install hyperflow code-review --target ./local-skills --lang ru',"What happens without --apply?","Что произойдёт без --apply?",["Preview only","Replace old files"],["Только просмотр","Замена старых файлов"],0),
 ("Token costs","Расходы на ИИ","Compare two supplied runs. Input counts include cached tokens. Subtract the cached part before calculating the full rate.","Сравните запуски. Кэш входит во входные токены. Вычтите его перед расчётом по полной ставке.",
  'measure examples/measurements.json',"One input count is missing. What is the correct comparison?","Нет одного счётчика. Как сравнивать?",["Assume zero","Show complete pairs and coverage"],["Подставить ноль","Показать полные пары и охват"],1),
 ("Project Doctor","Проверка проекта","Scan a trusted folder for Python syntax, JSON, local Markdown links and 3D issues. Inspect proposed changes privately.","Проверьте синтаксис Python, JSON, локальные ссылки Markdown и файлы 3D в доверенной папке. Просматривайте изменения локально.",
  'doctor .',"Does this run the project?","Запустится ли проверяемый проект?",["No","Yes"],["Нет","Да"],0),
 ("Agent OS","Задачи команды","Preview the graph. Use --run to run the local tools. Add --approve evaluate only after inspecting that step.","Посмотрите граф. Добавьте --run для запуска локальных утилит. Подтвердите проверенный шаг через --approve evaluate.",
  'team examples/team.json --workers 2',"What if a prerequisite fails?","Что будет при сбое обязательного шага?",["Skip the dependency","Block the dependent job"],["Пропустить зависимость","Заблокировать зависимую задачу"],1),
 ("Memory","Память проекта","Create a fictional decision in a private folder. Export a copy with memory-transfer export and keep it outside version control.","Создайте вымышленную запись в личной папке. Сохраните копию через memory-transfer export за пределами репозитория.",
  'memory --db ../demo.sqlite --project demo add choice "Offline HTML" --source demo',"Can this hold secret keys?","Можно хранить здесь ключи?",["No, the database is plaintext","Yes, by project"],["Нет, база без шифрования","Да, по проектам"],0),
 ("Model Hub","Подбор модели","Try the fictional inventory. Add --observe for local memory checks. The command excludes paid and remote choices.","Проверьте учебный каталог. Добавьте --observe для замера памяти. Платные и удалённые модели исключены.",
  'hub examples/model-routing.json',"What does selection prove?","Что означает выбор?",["Model is installed","Declared limits fit"],["Модель установлена","Указанные условия выполнены"],1),
 ("Benchmark","Сравнение ответов","Freeze a task set. Retain the digest outside the results. Use the same tasks for both alternatives.","Зафиксируйте набор заданий. Храните контрольную сумму отдельно. Сравните оба варианта на одних заданиях.",
  'suite freeze examples/benchmark-suite.json',"How do you count missing answers?","Как учитывать пропуски?",["Keep them in the denominator","Discard the tasks"],["Оставить в общем числе задач","Удалить задачи"],0),
 ("3D Toolkit","Проверка 3D","Inspect a local GLB 2.0 file. To compact supported embedded textures use --output with a new filename. Check the result in your viewer.","Выберите свой файл GLB 2.0. Для устранения повторов встроенных текстур задайте --output с новым именем. Сравните результат в просмотрщике.",
  'glb scene.glb --output scene-small.glb',"What still needs a visual check?","Что нужно проверить визуально?",["Nothing","Materials, shape and animation"],["Ничего","Материалы, форму и анимацию"],1),
 ("Release review","Подготовка выпуска","Check the local package. Before distribution compare the commit in all CI jobs, check the archive and confirm permissions.","Проверьте пакет. Перед распространением сверьте коммит во всех проверках CI, проверьте архив и разрешения.",
  'check',"Do local tests publish a release?","Опубликуют ли локальные тесты релиз?",["Yes","No"],["Да","Нет"],1)
]

CSS = """
:root{--bg:#f4f6f3;--surface:#fff;--line:#cdd8d3;--text:#142f30;--muted:#4a6364;--accent:#075e56;--tag:#dcf4ea}
@media(prefers-color-scheme:dark){:root{--bg:#0e1e21;--surface:#162c30;--line:#355052;--text:#edf8f4;--muted:#aed1cb;--accent:#a1f3ce;--tag:#194943}}
body{font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
header{padding-top:22px;padding-bottom:0}header h1{font-size:clamp(1.16rem,3vw,1.56rem);margin:0;letter-spacing:-.035em}
#lab-top{display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap}
#lab-top .brand{display:flex;align-items:center;gap:10px}
#lab-top svg{width:36px;height:36px;flex:none}
#lab-top .lang{gap:4px}#lab-top .lang button{padding:5px 10px;font-size:.86rem}
header nav{margin:18px 0 0;padding:14px 0;gap:9px 14px;border-top:1px solid var(--line);font-size:.875rem;font-weight:600}
header nav a{text-decoration:none}header nav a:hover{text-decoration:underline}
section{scroll-margin:20px}main{padding-top:8px}
#launch{color:#f5fff9;background:#093938;position:relative;overflow:hidden;border-radius:22px;padding:clamp(20px,4vw,48px)}
#launch::before{content:"";position:absolute;inset:0;pointer-events:none;background:radial-gradient(ellipse at 90% 30%,#156b5a,transparent 58%)}
#launch>*{position:relative}#launch .stamp{color:#a7f9d2;letter-spacing:.13em;text-transform:uppercase;font:600 .75rem ui-monospace,monospace}
#launch h2{margin:14px 0;font-size:clamp(2rem,4.4vw,3.55rem);line-height:1.04;letter-spacing:-.045em;font-weight:650}
#launch p{color:#cdeae4;max-width:62ch}
#launch input{color:#133534;background:#fff;border:0;min-width:0;flex:1}
#launch .ask{padding:6px;display:flex;gap:8px;background:#fff;border-radius:12px;margin:22px 0 16px}
#launch button:focus-visible,#launch input:focus-visible{outline:3px solid #ee9f63;outline-offset:2px}
#launch button{background:#b4ffca;color:#0b3730;border:1px solid transparent;font-weight:650}
#launch button:hover{background:#eaffb8}
#launch .samples{display:flex;flex-wrap:wrap;gap:8px}
#launch .samples button{min-height:40px;padding:6px 11px;background:transparent;color:#fff;border-color:#76a9a0;font-size:.88rem;font-weight:500;border-radius:24px}
#launch .samples button:hover{background:#175953}
#suggestions{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,235px),1fr));gap:10px}
#suggestions button{text-align:left;overflow-wrap:anywhere;white-space:pre-line}
#launch #intro-status{margin:0;font-size:.92rem}
#launch #intro-status:not(:empty){margin:14px 0}
#prompt-area textarea{background:#fff;color:#123735;max-height:36vh;font-size:1rem}
#prompt-area a{color:white}#prompt-area .actions{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
#academy{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:18px;margin-top:18px}
#academy h2{font-size:1.4rem;margin:0 0 10px;letter-spacing:-.025em}
#academy .panel{padding:clamp(16px,2.4vw,26px)}
#academy pre{margin:12px 0}#academy select{min-width:0;max-width:100%;text-overflow:ellipsis}
#quiz{display:flex;gap:8px;flex-wrap:wrap}#quiz button{font-size:.92rem}
#quiz button[aria-pressed=true]{border:2px solid var(--accent)}
#lesson-score{font-variant-numeric:tabular-nums;font-weight:bold;color:var(--accent)}
#academy .pricegrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px 10px}
.pricegrid label{font-size:.85rem;font-weight:500}.pricegrid input{margin-top:3px;font-size:1rem}
#price-total{font-weight:bold;font-variant-numeric:tabular-nums;font-size:1.33rem;overflow-wrap:anywhere;color:var(--accent)}
#brief-generate,#chat-generate,#router-recommend,#next-lesson{background:var(--accent);color:var(--surface);border-color:transparent}
#next-lesson{margin-top:8px}#academy .bar{align-items:center}#academy progress{width:100%;accent-color:var(--accent);height:10px}
@media(max-width:760px){#academy{grid-template-columns:minmax(0,1fr)}#launch .ask{flex-direction:column}#launch h2{font-size:2rem}#launch .ask input{flex:auto}#lab-top svg{width:28px;height:28px}#lab-top .lang button{padding:4px 8px}header nav{gap:6px 16px;font-size:.9rem;flex-wrap:nowrap;overflow-x:auto;white-space:nowrap;margin-top:8px}header nav a{padding:5px 0}#launch{padding:20px 16px}header{padding-top:10px}}
"""


def pair(en,ru):
    return '<span data-en>'+en+'</span><span data-ru hidden>'+ru+'</span>'


def intro(version):
    fields=''.join('<label>'+pair(a,b)+'<input type="text" inputmode="decimal" autocomplete="off" placeholder="'+x+'" id="cost-'+str(i)+'"></label>' for i,(a,b,x) in enumerate([
        ('Input incl. cache','Вход с кэшем','1100'),('USD / 1M input','$ / 1 млн входных','2.00'),
        ('Cached input','Из них в кэше','100'),('USD / 1M cached','$ / 1 млн из кэша','0.25'),
        ('Output','Выход','200'),('USD / 1M output','$ / 1 млн выходных','8.00')]))
    return f"""
<section id="launch" hidden>
<div class="stamp">Open Lab · {version} &nbsp; / &nbsp; {pair('Offline','Автономно')}</div>
<h2>{pair('What are you working on?', 'Что хотите сделать?')}</h2>
<p>{pair('Describe your goal and choose a skill. Review your prompt before copying it into a chat.','Опишите цель и выберите навык. Проверьте готовое задание перед тем, как скопировать его в чат.')}</p>
<form class="ask" id="ask"><input id="intent" maxlength="4000" autocomplete="off" aria-label="Goal / Цель" placeholder="Review my repository"><button type="submit">{pair('Find a skill →','Подобрать навык →')}</button></form>
<div class="samples" id="samples"></div>
<p role="status" id="intro-status"></p><div id="suggestions"></div>
<div id="prompt-area" hidden><label for="quick-text">{pair('Your editable prompt','Ваше задание можно отредактировать')}</label>
<textarea id="quick-text" rows="9"></textarea>
<div class="actions"><button id="quick-copy">{pair('Copy','Копировать')}</button>
<button id="quick-save">{pair('Save TXT','Сохранить TXT')}</button>
<a href="#task-builder">{pair('Detailed task builder','Подробное задание')}</a></div>
<p role="status" id="quick-msg"></p></div>
</section>
<section id="academy" hidden>
<div class="panel"><div class="bar"><h2>GIDEON Academy</h2><span id="lesson-score"></span></div>
<progress id="learn-progress" max="10" value="0" aria-label="Course progress / Прогресс"></progress>
<label for="lesson">{pair('Practice in the source folder','Практика в папке исходников')}</label><select id="lesson"></select>
<p id="lesson-body"></p><pre id="lesson-command"></pre><strong id="lesson-ask"></strong><div id="quiz"></div><div role="status" id="lesson-result"></div>
<button id="next-lesson">{pair('Next lesson →','Следующий урок →')}</button></div>
<div class="panel"><h2>{pair('Token cost','Стоимость токенов')}</h2>
<p class="muted">{pair('Enter measured counts and your own rates in USD. Use 0 for no cache.','Введите измеренные значения и свои тарифы в долларах. Если кэша нет, укажите 0.')}</p>
<div class="pricegrid">{fields}</div>
<div class="bar"><button id="demo-price">{pair('Example','Пример')}</button><button id="clear-price">{pair('Clear','Очистить')}</button></div>
<p id="price-total" role="status"></p><span id="sample-mark" class="muted"></span></div>
</section>"""


def script():
    return ';(()=>{const lessons='+json.dumps(LESSONS,ensure_ascii=False)+';'+JS+'})();'


JS=r"""
const el=id=>document.getElementById(id), ru=()=>language==='ru', i18=(en,r)=>ru()?r:en;
const ask=el('intent'), area=el('prompt-area'), text=el('quick-text'), status=el('intro-status');
const examples=[['Audit a repo','Аудит проекта','Review my repository','Проверь мой репозиторий'],['Save tokens','Экономия токенов','Save tokens on repeated tasks','Как сэкономить токены при работе над проектом?'],['Web speed','Скорость сайта','Speed up my website','Как ускорить сайт?']];
const btn=(parent,title,fn)=>{const b=document.createElement('button');b.type='button';b.textContent=title;b.onclick=fn;parent.append(b);return b;};
function stale(){el('suggestions').replaceChildren();status.textContent='';area.hidden=true;text.value='';el('quick-msg').textContent='';}
function pick(item){
 const name=item.name, source=el('source-'+name+(ru()?'-ru':''));
 if(!source)return;
 const note=i18('Respect permissions. State what you tested and what remains uncertain.','Учитывай разрешения. Укажи, что проверено и что осталось неизвестным.');
 text.value=['# GIDEON Open Lab · Apache-2.0','https://github.com/yuvion19/gideon-open-lab',i18('Goal','Цель')+'\n'+ask.value.trim(),note,source.textContent].join('\n\n');
 area.hidden=false;el('quick-msg').textContent='';text.focus();text.setSelectionRange(0,0);
}
function suggest(){
 stale();
 if(!ask.value.trim()){status.textContent=i18('Enter a goal.','Введите цель.');return;}
 const result=rankSkills(ask.value,3);
 const messages={'weak':['Weak match. Check the evidence.','Слабое совпадение. Проверьте признаки.'],'ambiguous':['Compare the choices.','Сравните варианты.'],'no-match':['Try a more specific goal or browse all skills.','Уточните цель или откройте каталог навыков.'],'suggested':['Choose a skill to preview your prompt.','Выберите навык для просмотра задания.']};
 status.textContent=i18(...messages[result.status]);
 for(const item of result.ranked){
 const cues=[...item.cues,...item.matched].slice(0,4).join(' · ');
 const b=btn(el('suggestions'),(ru()?item.title_ru:item.title)+'\n'+cues,()=>pick(item));
 b.dataset.pick=item.name;
 }
}
ask.oninput=stale;
el('ask').onsubmit=e=>{e.preventDefault();suggest();};
el('quick-copy').onclick=async()=>{
 if(!text.value)return;
 try{await navigator.clipboard.writeText(text.value);el('quick-msg').textContent=i18('Copied.','Скопировано.');}
 catch{text.focus();text.select();el('quick-msg').textContent=i18('Copy the selection manually.','Скопируйте выделенный текст.');}
};
el('quick-save').onclick=()=>{
 if(!text.value)return;
 const a=document.createElement('a'),u=URL.createObjectURL(new Blob([text.value],{type:'text/plain;charset=utf-8'}));
 a.href=u;a.download='gideon-'+language+'.txt';a.click();setTimeout(()=>URL.revokeObjectURL(u),1500);
};
const learned=new Set(), lesson=el('lesson');
function progress(){el('lesson-score').textContent=learned.size+' / '+lessons.length;el('learn-progress').value=learned.size;}
function teach(){
 const n=lesson.selectedIndex,l=lessons[n],r=Number(ru());
 el('lesson-body').textContent=l[2+r];el('lesson-command').textContent='python tools/lab.py '+l[4];
 el('lesson-ask').textContent=l[5+r];el('quiz').replaceChildren();el('lesson-result').textContent='';
 l[7+r].forEach((opt,k)=>{
 const b=btn(el('quiz'),opt,()=>{
  for(const other of el('quiz').children)other.setAttribute('aria-pressed',String(other===b));
  if(k===l[9]){learned.add(n);progress();el('lesson-result').textContent=i18('Correct.','Верно.');}
  else el('lesson-result').textContent=i18('Try again.','Попробуйте ещё раз.');
 });b.setAttribute('aria-pressed','false');
 });
}
lesson.onchange=teach;
el('next-lesson').onclick=()=>{lesson.selectedIndex=(lesson.selectedIndex+1)%lessons.length;teach();lesson.focus();};
const inputs=[...document.querySelectorAll('.pricegrid input')];
let sample=false;
function cost(){
 const t=el('price-total'), values=inputs.map(x=>x.value.trim().replace(',','.'));
 el('sample-mark').textContent=sample?i18('Synthetic example only','Учебный пример с условными тарифами'):'';
 if(values.some(s=>!s)){t.textContent=i18('Awaiting data','Заполните все поля');return;}
 if(values.some((s,i)=>!(i%2?/^[0-9]{1,7}(?:\.[0-9]{1,8})?$/:/^[0-9]{1,10}$/).test(s))){t.textContent=i18('Check numbers','Проверьте числа');return;}
 const [x,a,c,b,y,d]=values.map((s,i)=>i%2?BigInt(s.split('.')[0]+(s.split('.')[1]||'').padEnd(8,'0')):BigInt(s));
 if(c>x){t.textContent=i18('Cache exceeds input','Кэш больше входа');return;}
 const digits=String((x-c)*a+c*b+y*d).padStart(15,'0');
 t.textContent='$'+digits.slice(0,-14)+'.'+digits.slice(-14).replace(/0{1,12}$/,'').padEnd(2,'0');
}
inputs.forEach(x=>x.oninput=()=>{sample=false;cost();});
el('demo-price').onclick=()=>{inputs.forEach(x=>x.value=x.placeholder);sample=true;cost();};
el('clear-price').onclick=()=>{inputs.forEach(x=>x.value='');sample=false;cost();};
function localize(){
 ask.placeholder=i18('Review my repository','Проверь мой репозиторий');
 el('samples').replaceChildren();
 for(const a of examples)btn(el('samples'),a[Number(ru())],()=>{ask.value=a[2+Number(ru())];suggest();});
 if(area.hidden&&el('suggestions').childElementCount)suggest();
 const n=Math.max(0,lesson.selectedIndex);
 lesson.replaceChildren(...lessons.map((l,i)=>new Option((i+1)+'. '+l[Number(ru())],String(i))));
 lesson.selectedIndex=n;teach();progress();cost();
}
for(const b of document.querySelectorAll('[data-language]'))b.addEventListener('click',localize);
el('launch').hidden=false;el('academy').hidden=false;localize();
"""
