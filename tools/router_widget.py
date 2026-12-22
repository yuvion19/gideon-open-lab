"""Offline browser implementation of the Python router with shared rule data."""
import json
if __package__:
    from .skill_router import BROAD, validate_rules, LEXICON
else:
    from skill_router import BROAD, validate_rules, LEXICON

HTML = '''<div id="router-panel" class="router-panel" hidden>
<button type="button" id="router-recommend"><span data-en>Suggest skills from goal</span><span data-ru hidden>Подобрать навыки по цели</span></button>
<p class="muted" data-en>Rule-based suggestions, not AI or calibrated confidence. Review a skill before selecting it.</p><p class="muted" data-ru hidden>Подбор по правилам, не нейросеть и не оценка вероятности. Проверьте навык перед выбором.</p>
<p id="router-status" class="muted" role="status" aria-live="polite"></p><div id="router-results"></div></div>'''
CSS = '''.router-panel{padding:12px;border:1px solid var(--line);border-radius:8px;margin:12px 0}.router-result{border-top:1px solid var(--line);padding:10px 0}.router-result p{overflow-wrap:anywhere;margin:3px 0 8px}.router-result button{max-width:100%;text-align:left}'''


def script(entries, rules):
    validate_rules(rules,entries)
    payload=json.dumps({'entries':entries,'rules':rules,'broad':sorted(BROAD),'lexicon':LEXICON},ensure_ascii=True,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    return 'const routerData='+payload+';\n'+JS

JS=r'''
const routerBroad=new Set(routerData.broad);
const routerTokens=s=>new Set(s.normalize('NFKC').toLowerCase().replace(/ё/g,'е').match(/[a-z0-9а-я]+/g)||[]);
const routerSubset=(a,b)=>a.size>0&&[...a].every(x=>b.has(x));
function routerMatch(p,words){return p.replace(/ё/g,'е').split(' ').every(t=>t.endsWith('*')?[...words].some(w=>w.startsWith(t.slice(0,-1))):words.has(t));}
function rankSkills(query,limit=5){
 if(typeof query!=='string'||Array.from(query).length>4000||!Number.isInteger(limit)||limit<1||limit>25)throw Error('invalid query or limit');
 const words=routerTokens(query), first=rankWords(words,limit);
 if(!['weak','no-match'].includes(first.status)||words.size<2||words.size>48)return first;
 const revised=new Set(), changes=[];
 for(let word of [...words].sort()){
  if(word.length>=6&&word.length<=24&&!routerData.lexicon.includes(word)){
   const options=routerData.lexicon.filter(c=>nearTerm(word,c));
   if(options.length===1){word=options[0];changes.push(word);}
  }
  revised.add(word);
 }
 if(!changes.length||changes.length>2)return first;
 const second=rankWords(revised,limit);
 if(!second.ranked.length||second.ranked[0].score<4)return first;
 for(const row of second.ranked)row.cues.push(...changes.map(w=>'≈ '+w));
 return second;
}
function nearTerm(a,b){
 if(Math.abs(a.length-b.length)>1)return false;
 if(a.length<b.length)[a,b]=[b,a];
 for(let i=0;i<b.length;i++){
  if(a[i]===b[i])continue;
  if(a.length!==b.length)return a.slice(i+1)===b.slice(i);
  return a.slice(i+1)===b.slice(i+1)||(i+1<b.length&&a[i]===b[i+1]&&a[i+1]===b[i]&&a.slice(i+2)===b.slice(i+2));
 }
 return a.length!==b.length;
}
function rankWords(words,limit){
 const ranked=[];
 for(const e of routerData.entries){
  const matched=[...new Set(e.keywords.filter(k=>routerSubset(routerTokens(k),words)))].sort();
  const cues=(routerData.rules[e.name]||[]).filter(p=>routerMatch(p,words)).sort();
  const named=routerSubset(routerTokens(e.name),words);
  if(!matched.length&&!cues.length&&!named)continue;
  let score=Math.min(12,matched.reduce((n,k)=>n+(routerBroad.has(k)?1:routerTokens(k).size>1?3:2),0));
  if(cues.length)score+=Math.max(...cues.map(p=>4+2*p.split(' ').length))+Math.min(2,cues.length-1);
  if(named)score+=6;
  if(score>=2)ranked.push({name:e.name,title:e.title,title_ru:e.title_ru,score,matched,cues});
 }
 ranked.sort((a,b)=>b.score-a.score||(a.name<b.name?-1:a.name>b.name?1:0));
 const status=!ranked.length?'no-match':ranked[0].score<4?'weak':ranked.length>1&&ranked[0].score-ranked[1].score<=2?'ambiguous':'suggested';
 return {status,ranked:ranked.slice(0,limit),automatic_action:false};
}
const routerEl=id=>document.getElementById('router-'+id);
let routerActive=null;
function showRouter(){
 const ru=language==='ru', out=routerEl('results');out.replaceChildren();
 if(!routerActive){routerEl('status').textContent='';return;}
 const msgs=ru?{'no-match':'Нет подходящих признаков. Выберите навык вручную.','weak':'Слабое совпадение. Проверьте вручную.','ambiguous':'Несколько близких вариантов. Сравните их.','suggested':'Возможные навыки. Подтвердите выбор вручную.'}:{'no-match':'No matching cues. Browse skills manually.','weak':'Weak match. Review manually.','ambiguous':'Several close matches. Compare before choosing.','suggested':'Possible skills. Confirm your selection manually.'};
 routerEl('status').textContent=msgs[routerActive.status];
 for(const item of routerActive.ranked){
  const row=document.createElement('div');row.className='router-result';const button=document.createElement('button');button.type='button';button.textContent=(ru?'Выбрать: ':'Choose: ')+(ru?item.title_ru:item.title);button.dataset.skill=item.name;
  button.addEventListener('click',()=>{briefEl('skill').value=item.name;briefEl('skill').dispatchEvent(new Event('input',{bubbles:true}));routerEl('status').textContent=ru?'Навык выбран. Сформируйте задание после проверки.':'Skill selected. Generate the brief after review.';});
  const evidence=document.createElement('p');evidence.className='muted';evidence.textContent=(ru?'Признаки: ':'Evidence: ')+[...item.matched,...item.cues].join(', ')+(ru?' · Баллы: ':' · Score: ')+item.score;
  row.append(button,evidence);out.append(row);
 }
}
routerEl('recommend').addEventListener('click',()=>{routerActive=rankSkills(briefEl('goal').value,3);showRouter();});
briefEl('goal').addEventListener('input',()=>{routerActive=null;showRouter();});
briefEl('reset').addEventListener('click',()=>{routerActive=null;showRouter();});
for(const b of document.querySelectorAll('[data-language]'))b.addEventListener('click',showRouter);
routerEl('panel').hidden=false;
'''
