/* Optional GIDEON Open Lab DOM verification through Chrome DevTools Protocol.
 * Node >=22, no npm dependencies. This is not the Playwright test suite.
 * Usage: node browser_cdp.mjs --browser /path/to/chrome --html index.html --fixtures fixtures.json
 * Fixture hashes/character counts must come independently from Python sources.
 * Only a newly spawned browser and its temporary profile are owned by this script.
 * References: https://chromedevtools.github.io/devtools-protocol/
 * https://nodejs.org/api/globals.html#class-websocket
 */
import * as fs from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {spawn} from 'node:child_process';

const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const hash = text => createHash('sha256').update(text, 'utf8').digest('hex');
const check = (condition, message) => { if (!condition) throw new Error(message); };
const normalize = value => Array.isArray(value) ? value.map(normalize) :
  value && typeof value === 'object' ? Object.fromEntries(Object.keys(value).sort().map(key => [key, normalize(value[key])])) : value;
const equal = (actual, expected, label) => check(JSON.stringify(normalize(actual)) === JSON.stringify(normalize(expected)), label);
const exited = child => !child || !child.pid || child.exitCode !== null || child.signalCode !== null;

function parseArgs(argv) {
  const options = {};
  for (let i=0; i<argv.length; i+=2) {
    check(['--browser','--html','--fixtures'].includes(argv[i]) && argv[i+1] && !options[argv[i]], 'Expected --browser PATH --html PATH --fixtures PATH');
    options[argv[i]] = argv[i+1];
  }
  check(Object.keys(options).length === 3, 'Required: --browser PATH --html PATH --fixtures PATH');
  return options;
}

async function boundedRead(file) {
  const stat = await fs.lstat(file);
  check(stat.isFile() && !stat.isSymbolicLink() && stat.size <= 25*1024*1024, 'Invalid or oversized input file: '+file);
  return fs.readFile(file);
}

function validateFixture(f) {
  check(f && Array.isArray(f.skills) && f.skills.length > 0 && Array.isArray(f.pack_names) && f.pack_names.length > 0, 'Empty fixture catalog');
  for (const names of [f.skills,f.pack_names]) check(new Set(names).size===names.length && names.every(x=>typeof x==='string' && /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(x)), 'Invalid fixture names');
  check(f.sources && Array.isArray(f.routes) && f.routes.length > 0 && Array.isArray(f.exports), 'Missing fixture sections');
  equal(Object.keys(f.sources).sort(), f.skills.flatMap(n=>['source-'+n,'source-'+n+'-ru']).sort(), 'Fixture source coverage differs from catalog');
  for (const row of [...Object.values(f.sources),...f.exports]) check(/^[a-f0-9]{64}$/.test(row.sha256) && Number.isSafeInteger(row.chars) && row.chars>0, 'Invalid expected SHA256/character count');
  const expectedExports=['en','ru'].flatMap(lang=>[...f.skills.map(skill=>lang+':skill:'+skill),...f.pack_names.map(pack=>lang+':pack:'+pack)]).sort();
  const exportKeys=f.exports.map(row=>{check((typeof row.skill==='string') !== (typeof row.pack==='string'),'Export needs one selection');return row.lang+':'+(row.skill?'skill:'+row.skill:'pack:'+row.pack);}).sort();
  equal(exportKeys,expectedExports,'Fixture must cover every skill and pack in both languages exactly once');
  check(f.routes.every(row=>typeof row.query==='string' && row.expected && Array.isArray(row.expected.ranked)), 'Invalid route fixture');
  check(/^[a-f0-9]{64}$/.test(f.html_sha256), 'Invalid HTML SHA256');
}

class CDP {
  constructor(socket) {
    this.socket=socket; this.serial=0; this.pending=new Map(); this.listeners=new Set();
    socket.addEventListener('message', event=>{
      try {
        const message=JSON.parse(String(event.data));
        if (message.id) {
          const task=this.pending.get(message.id); if(!task)return;
          this.pending.delete(message.id); clearTimeout(task.timer);
          if(message.error)task.reject(new Error(task.method+': '+message.error.message)); else task.resolve(message.result||{});
        } else for(const listener of this.listeners)listener(message);
      } catch(error) { this.rejectAll(error); }
    });
    socket.addEventListener('close',()=>this.rejectAll(new Error('Owned browser CDP connection closed')));
    socket.addEventListener('error',()=>this.rejectAll(new Error('Owned browser CDP connection error')));
  }
  rejectAll(error) {for(const task of this.pending.values()){clearTimeout(task.timer);task.reject(error);}this.pending.clear();}
  send(method, params={}, sessionId, timeout=10000) {
    return new Promise((resolve,reject)=>{
      const id=++this.serial;
      const timer=setTimeout(()=>{this.pending.delete(id);reject(new Error('CDP timeout: '+method));},timeout);
      this.pending.set(id,{resolve,reject,timer,method});
      try{this.socket.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}));}
      catch(error){clearTimeout(timer);this.pending.delete(id);reject(error);}
    });
  }
  async evaluate(sessionId,expression) {
    const result=await this.send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true},sessionId,20000);
    if(result.exceptionDetails)throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text || 'Page evaluation failed');
    return result.result?.value;
  }
}

async function connect(endpoint) {
  const address=new URL(endpoint);
  check(address.protocol==='ws:' && ['127.0.0.1','[::1]','localhost'].includes(address.hostname) && address.port, 'Refusing non-loopback CDP endpoint');
  const socket=new WebSocket(endpoint);
  await new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>{socket.close();reject(new Error('CDP connect timeout'));},10000);
    socket.addEventListener('open',()=>{clearTimeout(timer);resolve();},{once:true});
    socket.addEventListener('error',()=>{clearTimeout(timer);reject(new Error('CDP connect failed'));},{once:true});
  });
  return new CDP(socket);
}

async function startBrowser(browser,profile,state) {
  const args=['--headless=new','--remote-debugging-address=127.0.0.1','--remote-debugging-port=0',
    '--user-data-dir='+profile,'--no-first-run','--no-default-browser-check','--disable-background-networking',
    '--disable-component-update','--disable-default-apps','--disable-sync','--disable-extensions','about:blank'];
  const child=spawn(browser,args,{stdio:['ignore','pipe','pipe'],windowsHide:true,shell:false});
  state.child=child; let log='',startError;
  child.on('error',error=>{startError=error;});
  for(const stream of [child.stdout,child.stderr])stream.on('data',data=>{log=(log+data.toString()).slice(-8000);});
  const deadline=Date.now()+20000;
  while(Date.now()<deadline) {
    if(startError)throw startError;
    const match=log.match(/DevTools listening on (ws:\/\/[^\s]+)/);
    if(match)return connect(match[1]);
    try{
      const lines=(await fs.readFile(profile+'/DevToolsActivePort','utf8')).trim().split(/\r?\n/);
      if(/^\d+$/.test(lines[0]) && /^\/devtools\/browser\/[a-zA-Z0-9-]+$/.test(lines[1]))return connect('ws://127.0.0.1:'+lines[0]+lines[1]);
    }catch(error){if(error.code!=='ENOENT')throw error;}
    if(exited(child))throw new Error('Owned browser exited during launch: '+log.slice(-1200));
    await sleep(100);
  }
  throw new Error('Owned browser startup timeout: '+log.slice(-1200));
}

async function newPage(cdp,html,width,height,noJS=false) {
  const {targetId}=await cdp.send('Target.createTarget',{url:'about:blank'});
  const {sessionId}=await cdp.send('Target.attachToTarget',{targetId,flatten:true});
  const observed={errors:[],outbound:[]};
  const listener=message=>{
    if(message.sessionId!==sessionId)return;
    if(message.method==='Runtime.exceptionThrown')observed.errors.push(message.params.exceptionDetails.exception?.description || message.params.exceptionDetails.text);
    if(message.method==='Network.requestWillBeSent' && /^https?:/.test(message.params.request.url))observed.outbound.push(message.params.request.url);
    if(message.method==='Network.webSocketCreated' && /^wss?:/.test(message.params.url))observed.outbound.push(message.params.url);
  };
  cdp.listeners.add(listener);
  for(const method of ['Runtime.enable','Page.enable','Network.enable'])await cdp.send(method,{},sessionId);
  await cdp.send('Network.setBlockedURLs',{urls:['http://*','https://*','ws://*','wss://*']},sessionId);
  await cdp.send('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0},sessionId);
  await cdp.send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false},sessionId);
  if(noJS)await cdp.send('Emulation.setScriptExecutionDisabled',{value:true},sessionId);
  const tree=await cdp.send('Page.getFrameTree',{},sessionId);
  await cdp.send('Page.setDocumentContent',{frameId:tree.frameTree.frame.id,html},sessionId);
  return {targetId,sessionId,observed,listener};
}

// Test public DOM controls with normal click/input/change events. No app logic,
// clipboard, download, routing or export implementation is replaced or mocked.
function inspectUI(f) {
  const assert=(ok,label)=>{if(!ok)throw new Error(label);};
  const get=id=>{const el=document.getElementById(id);assert(el,'Missing #'+id);return el;};
  const visible=el=>Boolean(el.getClientRects().length);
  const values=selector=>Array.from(document.querySelectorAll(selector),el=>el.value).filter(Boolean);
  const same=(a,b,label)=>assert(JSON.stringify(a)===JSON.stringify(b),label);
  const change=(id,value,event='change')=>{get(id).value=value;get(id).dispatchEvent(new Event(event,{bubbles:true}));};
  const click=id=>get(id).click();
  const uiLang=lang=>document.querySelector('[data-language="'+lang+'"]').click();
  const names=f.skills.slice().sort(), boxes=Array.from(document.querySelectorAll('[data-chat-skill]'));
  const skillIds=Array.from(document.querySelectorAll('.skill'),el=>el.id);
  same(skillIds,names.map(n=>'skill-'+n),'Catalog card identities/order');
  assert(document.querySelectorAll('.skill pre').length===2*names.length,'Source pane count');
  same(values('#brief-skill option'),names,'Task builder options');
  same(boxes.map(el=>el.value),names,'Export checkbox identities/order');
  same(values('#chat-pack option'),f.pack_names,'Export pack identities/order');
  same(Array.from(document.querySelectorAll('.pack-card pre'),el=>el.textContent),f.pack_names.map(n=>'python tools/install_pack.py '+n+' --target ./local-skills'),'Pack command identities/order');
  assert(visible(get('filters')) && visible(get('chat-panel')),'Inline app scripts did not initialize');
  const sources=Object.fromEntries(Array.from(document.querySelectorAll('.skill pre'),el=>[el.id,el.textContent]));
  assert(Object.keys(sources).length===2*names.length,'Duplicate source identities');
  assert(document.documentElement.scrollWidth<=innerWidth,'Initial horizontal overflow');
  change('search','контекст','input');assert(visible(get('skill-hyperflow')),'Bilingual skill search');
  change('category','agents');assert(visible(get('skill-hyperflow')),'Category intersection');
  change('search','zzq-no-such-skill-98172','input');assert(visible(get('no-results')),'Search no-results state');
  click('clear');assert(Array.from(document.querySelectorAll('.skill')).every(visible),'Reset must restore every skill');
  for(const lang of ['ru','en']){uiLang(lang);assert(document.documentElement.lang===lang,'Page language');assert(get('count').textContent.includes(names.length+(lang==='ru'?' из ':' of ')+names.length),'Language-specific count');}
  const detail=get('skill-hyperflow').querySelector('details');detail.querySelector('summary').click();
  assert(visible(get('source-hyperflow'))&&!visible(get('source-hyperflow-ru')),'English source visibility');
  uiLang('ru');assert(visible(get('source-hyperflow-ru'))&&!visible(get('source-hyperflow')),'Russian source visibility');uiLang('en');
  if(document.getElementById('launch')){
    assert(visible(get('launch')) && visible(get('academy')),'Workbench hidden');
    change('intent','Review the repositroy','input');get('ask').requestSubmit();
    const proposal=get('suggestions').querySelector('[data-pick="repository-onboarding"]');
    assert(proposal&&!visible(get('prompt-area')),'Check explicit selection');
    proposal.click();assert(get('quick-text').value.includes('Review the repositroy'),'Missing goal');
    change('intent','','input');assert(!get('quick-text').value,'Stale quick prompt');
    click('demo-price');assert(get('price-total').textContent==='$0.003625','Cost sample');
    click('clear-price');assert(!get('cost-0').value,'Cost reset');
    get('quiz').children[1].click();assert(get('learn-progress').value===1,'Academy progress');
    click('next-lesson');assert(get('lesson').selectedIndex===1,'Lesson navigation');
  }
  const routes=f.routes.map(row=>rankSkills(row.query,3));
  const exports=[];
  for(const row of f.exports){
    click('chat-reset');change('chat-lang',row.lang);
    assert(get('chat-budget').value==='16000','Unexpected default character budget');
    if(row.pack)change('chat-pack',row.pack);else {const box=boxes.find(el=>el.value===row.skill);assert(box,'Missing selected skill');box.click();}
    click('chat-generate');const text=get('chat-output').value;
    assert(text && !get('chat-copy').disabled && !get('chat-save').disabled,'Export failed at default budget: '+(row.skill||row.pack)+'/'+row.lang+' '+get('chat-status').textContent);
    exports.push(text);
  }
  click('chat-reset');change('chat-lang','ru');const chosen='hyperflow';const box=boxes.find(el=>el.value===chosen);box.click();
  change('chat-search','zzq-no-such-skill-98172','input');
  assert(box.checked && visible(get('chat-no-results')),'Filtering changed selection or empty state');
  assert(Array.from(document.querySelectorAll('[data-chat-search]')).every(el=>!visible(el)),'Empty filter left visible rows');
  assert(get('chat-selection-count').textContent.includes('1 selected'),'Hidden selection counter');
  click('chat-generate');const retained=get('chat-output').value;assert(retained,'Hidden selected skill did not export');
  uiLang('ru');assert(get('chat-selection-count').textContent.includes('выбрано 1'),'RU hidden selection counter');uiLang('en');
  click('chat-search-clear');assert(Array.from(document.querySelectorAll('[data-chat-search]')).every(visible),'Search reset did not reveal all choices');
  change('chat-search','клавиатура','input');assert(visible(boxes.find(el=>el.value==='accessibility-audit')),'Russian export search');click('chat-search-clear');
  const expected=f.exports.find(row=>row.skill===chosen && row.lang==='ru');assert(expected,'Missing budget fixture');
  change('chat-budget',String(expected.chars-1),'input');assert(!get('chat-output').value,'Changed budget retained stale output');click('chat-generate');
  assert(!get('chat-output').value && get('chat-copy').disabled && get('chat-save').disabled && /exceeded/.test(get('chat-status').textContent),'Overflow must fail without truncated output');
  change('chat-budget',String(expected.chars),'input');click('chat-generate');const boundary=get('chat-output').value;
  assert(Array.from(boundary).length===expected.chars,'Exact Unicode boundary');
  click('chat-reset');for(const item of boxes)item.click();click('chat-generate');
  assert(get('chat-budget').value==='16000' && !get('chat-output').value && get('chat-copy').disabled && /exceeded/.test(get('chat-status').textContent),'Default budget must reject oversized full catalog');
  click('chat-reset');assert(!get('chat-output').value && boxes.every(el=>!el.checked),'Exporter reset');
  click('brief-reset');const example=f.routes.find(row=>row.expected.ranked.length);assert(example,'No route choice fixture');
  change('brief-goal',example.query,'input');click('router-recommend');assert(!get('brief-skill').value,'Router auto-selected a skill');
  const first=get('router-results').querySelector('button');assert(first && first.dataset.skill===example.expected.ranked[0].name,'Route result button');first.click();
  assert(get('brief-skill').value===example.expected.ranked[0].name,'Manual router selection');
  change('brief-goal','zzq-no-known-route-98172','input');assert(!get('router-results').children.length,'Stale route results');click('brief-reset');
  assert(document.documentElement.scrollWidth<=innerWidth,'Final horizontal overflow');
  return {sources,routes,exports,retained,boundary,viewport:{width:innerWidth,height:innerHeight},version_label:document.querySelector('.eyebrow,.stamp').innerText,
    checks:['exact catalog controls','EN/RU source visibility and counters','search/filter/reset','selection retained through filter','default and exact Unicode budgets','no partial export','manual router selection','no horizontal overflow']};
}

function checkText(text,expected,label) {
  check(typeof text==='string',label+': missing text');
  check(Array.from(text).length===expected.chars,label+': Unicode character count differs');
  check(hash(text)===expected.sha256,label+': SHA256 differs');
}

async function noJavaScript(cdp,html,names) {
  const page=await newPage(cdp,html,390,844,true),sid=page.sessionId;
  try{
    const {root}=await cdp.send('DOM.getDocument',{depth:1},sid);
    const query=async selector=>(await cdp.send('DOM.querySelector',{nodeId:root.nodeId,selector},sid)).nodeId;
    const attrs=async nodeId=>(await cdp.send('DOM.getAttributes',{nodeId},sid)).attributes;
    const {nodeIds}=await cdp.send('DOM.querySelectorAll',{nodeId:root.nodeId,selector:'.skill'},sid);
    const ids=[];for(const nodeId of nodeIds){const a=await attrs(nodeId);ids.push(a[a.indexOf('id')+1]);}
    equal(ids,names.slice().sort().map(name=>'skill-'+name),'No-JavaScript skill identities/order');
    for(const selector of ['#filters','#chat-panel','#languages'])check((await attrs(await query(selector))).includes('hidden'),'App script ran with JavaScript disabled: '+selector);
    const summary=await query('#skill-hyperflow summary');await cdp.send('DOM.scrollIntoViewIfNeeded',{nodeId:summary},sid);
    const {model}=await cdp.send('DOM.getBoxModel',{nodeId:summary},sid);
    const x=(model.content[0]+model.content[2])/2,y=(model.content[1]+model.content[5])/2;
    await cdp.send('Input.dispatchMouseEvent',{type:'mousePressed',x,y,button:'left',clickCount:1},sid);
    await cdp.send('Input.dispatchMouseEvent',{type:'mouseReleased',x,y,button:'left',clickCount:1},sid);
    check((await attrs(await query('#skill-hyperflow details'))).includes('open'),'Native details failed with JavaScript disabled');
    const english=await query('#source-hyperflow');check(!(await attrs(english)).includes('hidden'),'English fallback hidden');
    const body=await cdp.send('DOM.getBoxModel',{nodeId:english},sid);check(body.model.width>0 && body.model.height>0,'English fallback has no rendered box');
    check(page.observed.errors.length===0,'No-JavaScript page errors');check(page.observed.outbound.length===0,'No-JavaScript outbound request attempted');
    return {status:'pass',skills:ids.length,native_details:'verified',inspection:'CDP DOM; application scripts disabled',page_errors:0,outbound_attempts:0};
  }finally{cdp.listeners.delete(page.listener);await cdp.send('Target.closeTarget',{targetId:page.targetId}).catch(()=>{});}
}

async function cleanup(state) {
  const result={owned_browser_closed:false,temporary_profile_removed:false};
  if(state.cdp)await state.cdp.send('Browser.close',{},undefined,3000).catch(()=>{});
  for(let i=0;i<30 && !exited(state.child);i++)await sleep(100);
  if(!exited(state.child)){state.child.kill();for(let i=0;i<30 && !exited(state.child);i++)await sleep(100);}
  result.owned_browser_closed=exited(state.child);
  if(state.cdp)state.cdp.socket.close();
  if(state.profile && result.owned_browser_closed){try{await fs.rm(state.profile,{recursive:true,force:true,maxRetries:5,retryDelay:200});result.temporary_profile_removed=true;}catch(error){result.profile_cleanup_error=error.message;}}
  return result;
}

const state={};let report;
try{
  check(Number(process.versions.node.split('.')[0])>=22 && typeof WebSocket==='function','Node >=22 with built-in WebSocket required');
  const options=parseArgs(process.argv.slice(2));
  const [htmlBytes,fixtureBytes]=await Promise.all([boundedRead(options['--html']),boundedRead(options['--fixtures'])]);
  const html=htmlBytes.toString('utf8'),fixture=JSON.parse(fixtureBytes.toString('utf8'));validateFixture(fixture);
  check(createHash('sha256').update(htmlBytes).digest('hex')===fixture.html_sha256,'Input HTML SHA256 differs from fixture');
  check(Buffer.from(html,'utf8').equals(htmlBytes),'HTML is not exact UTF-8');
  const tempRoot=process.env.TEMP || process.env.TMPDIR || process.env.TMP || '/tmp';
  state.profile=await fs.mkdtemp(tempRoot.replace(/[\\/]+$/,'')+'/gideon-openlab-cdp-');
  state.cdp=await startBrowser(options['--browser'],state.profile,state);
  const cdp=state.cdp,version=await cdp.send('Browser.getVersion');
  report={status:'pass',method:'CDP DOM-event verification; not the Playwright suite',node:process.version,browser:version.product,protocol:version.protocolVersion,html_sha256:fixture.html_sha256,
    fixture_sha256:createHash('sha256').update(fixtureBytes).digest('hex'),viewports:[],untested:['native clipboard','TXT file download','secure download-page WebCrypto','Safari','physical mobile device','real AI-client loading'],network_scope:'Page HTTP(S)/WebSocket URLs blocked and page offline; browser background traffic is not audited'};
  for(const [width,height] of [[1440,900],[390,844]]){
    const page=await newPage(cdp,html,width,height);
    try{
      const deadline=Date.now()+5000;let ready=false;
      while(Date.now()<deadline){ready=await cdp.evaluate(page.sessionId,"Boolean(document.getElementById('filters') && !document.getElementById('filters').hidden)");if(ready)break;await sleep(50);}
      check(ready,'Page controls did not initialize');
      const result=await cdp.evaluate(page.sessionId,'('+inspectUI.toString()+')('+JSON.stringify(fixture)+')');
      equal(Object.keys(result.sources).sort(),Object.keys(fixture.sources).sort(),'Rendered source identities');
      for(const [id,expected] of Object.entries(fixture.sources))checkText(result.sources[id],expected,id);
      check(result.exports.length===fixture.exports.length,'Export comparison count');
      fixture.exports.forEach((expected,index)=>checkText(result.exports[index],expected,'Export '+(expected.skill||expected.pack)+'/'+expected.lang));
      equal(result.routes,fixture.routes.map(row=>row.expected),'Python/browser router parity');
      const single=fixture.exports.find(row=>row.skill==='hyperflow' && row.lang==='ru');
      checkText(result.retained,single,'Hidden selected skill');checkText(result.boundary,single,'Exact budget output');
      equal(result.viewport,{width,height},'Viewport dimensions');
      check(page.observed.errors.length===0,'Page JavaScript errors: '+page.observed.errors.join('; '));
      check(page.observed.outbound.length===0,'Outbound page requests attempted: '+page.observed.outbound.join('; '));
      report.viewports.push({...result.viewport,status:'pass',skills:fixture.skills.length,sources:Object.keys(fixture.sources).length,packs:fixture.pack_names.length,routes:result.routes.length,exports:result.exports.length,checks:result.checks,version_label:result.version_label,page_errors:0,outbound_attempts:0});
    }finally{cdp.listeners.delete(page.listener);await cdp.send('Target.closeTarget',{targetId:page.targetId}).catch(()=>{});}
  }
  report.no_javascript=await noJavaScript(cdp,html,fixture.skills);
}catch(error){report={...(report||{}),status:'fail',error:error.stack||String(error)};process.exitCode=1;}
finally{
  const cleaned=await cleanup(state);report={...(report||{status:'fail'}),cleanup:cleaned};
  if(state.profile && (!cleaned.owned_browser_closed || !cleaned.temporary_profile_removed)){report.status='fail';process.exitCode=1;}
  process.stdout.write(JSON.stringify(report,null,2)+'\n');
}
