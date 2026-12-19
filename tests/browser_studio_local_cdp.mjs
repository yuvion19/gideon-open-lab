/* Studio task + local job DOM checks through an owned headless Chrome.
 * Node >=22, no npm dependencies; browser must already be installed.
 * Generate fixtures first with tests/studio_local_fixtures.py.
 * Usage: node tests/browser_studio_local_cdp.mjs --browser /path/to/chrome
 *   --html docs/studio.html --fixtures /tmp/studio-local-fixtures.json
 * Does not connect to Ollama or execute models. No personal browser profile.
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

function inspectStudio(f) {
  const assert=(ok,label)=>{if(!ok)throw new Error(label);};
  const get=id=>{const el=document.getElementById(id);assert(el,'Missing #'+id);return el;};
  const change=(id,value,event='input')=>{get(id).value=value;get(id).dispatchEvent(new Event(event,{bubbles:true}));};
  const click=id=>get(id).click();
  assert(!get('app').hidden,'Studio did not initialize');
  assert(get('local-download').disabled && get('local-preview').disabled,'Unverified defaults enabled export');
  for(const key of ['model-name','model-digest','model-context','model-output','model-ram','model-vram','available-ram','available-vram'])assert(get('local-'+key).value==='','Unknown field was defaulted: '+key);
  assert(document.documentElement.scrollWidth<=innerWidth,'Initial horizontal overflow');
  const jobs=f.local.map(row=>{try{return {valid:true,job:buildLocalJob(row.values)}}catch(e){return {valid:false}}});
  const graphs=f.graphs.map(row=>{try{return {valid:true,plan:plan(row.tasks)}}catch(e){return {valid:false}}});
  for(const [key,value] of Object.entries(f.sample_values))change('local-'+key,value);
  assert(!get('local-download').disabled,'Valid job blocked');click('local-preview');
  const localJob=JSON.parse(get('local-json').textContent);
  assert(document.querySelectorAll('img').length===0,'Prompt became HTML');
  change('local-model-digest','bad');
  assert(get('local-download').disabled && get('local-preview').disabled && get('local-json').textContent==='','Invalid edit retained stale export');
  change('local-model-digest',f.sample_values['model-digest']);click('en');
  assert(get('local-status').textContent.startsWith('Job passes'),'EN status');
  assert(get('local-prompt').value===f.sample_values.prompt,'Language switch changed prompt');
  change('local-model-ram','');assert(get('local-download').disabled,'Blank memory treated as zero');
  change('local-model-ram','512');assert(!get('local-download').disabled,'Restored memory blocked');
  click('ru');assert(get('local-status').textContent.startsWith('Задание прошло'),'RU status');
  assert(get('local-prompt').value===f.sample_values.prompt,'RU switch changed prompt');
  change('input',JSON.stringify(f.sample_graph));click('import');
  assert(get('task-0-title').value===f.sample_graph[0].title,'Graph import lost literal title');
  assert(document.querySelectorAll('img').length===0,'Graph title became HTML');
  change('input','[{"id":"bad","title":"invalid","depends_on":["missing"]}]');click('import');
  assert(get('task-0-id').value==='a','Invalid graph import replaced graph');
  click('validate');click('export');const taskGraph=JSON.parse(get('input').value);
  change('task-1-title','');assert(get('download').disabled,'Invalid graph retained download');
  change('task-1-title','Release');assert(!get('download').disabled,'Corrected graph blocked');
  click('en');assert(get('status').textContent.startsWith('Graph valid'),'Graph language regression');
  assert(get('local-prompt').value===f.sample_values.prompt,'Graph language render changed local form');
  assert(document.documentElement.scrollWidth<=innerWidth,'Final horizontal overflow');
  const commands=Array.from(document.querySelectorAll('#local-run .steps pre'),el=>el.textContent);
  assert(commands.length===3 && commands.every(s=>s.startsWith('gideon-local-infer local-job.json')),'Commands do not use fixed filename');
  assert(commands.every(s=>!s.includes(f.sample_values.prompt) && !s.includes(f.sample_values['model-name'])),'User values reached command text');
  return {jobs,graphs,localJob,taskGraph,viewport:{width:innerWidth,height:innerHeight},checks:['literal text','blank metadata','form invalidation','RU/EN preserve values','graph import/export retained','fixed CLI commands','no horizontal overflow']};
}

async function download(cdp,sid,id,expectedName,downloadDir) {
  let done,fail,record;
  const completed=new Promise((resolve,reject)=>{done=resolve;fail=reject;});
  completed.catch(()=>{}); // Attach immediately; the awaited result still propagates failure.
  const timer=setTimeout(()=>fail(new Error('Actual download timed out: '+id)),10000);
  const listener=message=>{
    const p=message.params;
    if(message.method==='Browser.downloadWillBegin'){
      record=p;
      if(p.suggestedFilename!==expectedName || !/^blob:/.test(p.url) || !/^[a-zA-Z0-9-]{1,100}$/.test(p.guid))fail(new Error('Unexpected download identity'));
    }
    if(message.method==='Browser.downloadProgress' && record && p.guid===record.guid){
      if(p.state==='completed')done(record);
      else if(p.state==='canceled')fail(new Error('Browser canceled download'));
    }
  };
  cdp.listeners.add(listener);
  try{
    await cdp.evaluate(sid,'document.getElementById('+JSON.stringify(id)+').click()');
    const result=await completed;
    const bytes=await boundedRead(downloadDir+'/'+result.guid);
    check(bytes.length<1000000,'Oversized downloaded job');
    return {json:JSON.parse(bytes.toString('utf8')),filename:result.suggestedFilename,bytes:bytes.length,sha256:createHash('sha256').update(bytes).digest('hex')};
  }finally{clearTimeout(timer);cdp.listeners.delete(listener);}
}

const state={};let report;
try{
  check(Number(process.versions.node.split('.')[0])>=22 && typeof WebSocket==='function','Node >=22 with built-in WebSocket required');
  const options=parseArgs(process.argv.slice(2));
  const [htmlBytes,fixtureBytes]=await Promise.all([boundedRead(options['--html']),boundedRead(options['--fixtures'])]);
  const html=htmlBytes.toString('utf8'),fixture=JSON.parse(fixtureBytes.toString('utf8'));
  check(createHash('sha256').update(htmlBytes).digest('hex')===fixture.html_sha256,'Fixture HTML digest mismatch');
  check(Buffer.from(html,'utf8').equals(htmlBytes),'HTML is not exact UTF-8');
  check(Array.isArray(fixture.local)&&fixture.local.length>0&&Array.isArray(fixture.graphs)&&fixture.graphs.length>0,'Missing fixtures');
  const tempRoot=process.env.TEMP || process.env.TMPDIR || process.env.TMP || '/tmp';
  state.profile=await fs.mkdtemp(tempRoot.replace(/[\\/]+$/,'')+'/gideon-studio-cdp-');
  const downloadDir=state.profile+'/verified-downloads';await fs.mkdir(downloadDir);
  state.cdp=await startBrowser(options['--browser'],state.profile,state);
  const cdp=state.cdp,version=await cdp.send('Browser.getVersion');
  await cdp.send('Browser.setDownloadBehavior',{behavior:'allowAndName',downloadPath:downloadDir,eventsEnabled:true});
  report={status:'pass',method:'Owned Chromium CDP DOM events and actual file downloads',node:process.version,browser:version.product,html_sha256:fixture.html_sha256,
    viewports:[],untested:['Safari','physical mobile device','actual Ollama or model execution','native clipboard'],network_scope:'Page HTTP(S)/WebSocket URLs blocked and page offline; browser background traffic is not audited'};
  for(const [width,height] of [[1440,900],[390,844]]){
    const page=await newPage(cdp,html,width,height);
    try{
      const deadline=Date.now()+5000;let ready=false;
      while(Date.now()<deadline){ready=await cdp.evaluate(page.sessionId,"Boolean(document.getElementById('app') && !document.getElementById('app').hidden)");if(ready)break;await sleep(50);}
      check(ready,'Studio did not initialize');
      const result=await cdp.evaluate(page.sessionId,'('+inspectStudio.toString()+')('+JSON.stringify(fixture)+')');
      equal(result.jobs,fixture.local.map(row=>row.expected),'Local builder differs from Python');
      equal(result.graphs,fixture.graphs.map(row=>row.expected),'Planner differs from Python');
      equal(result.localJob,fixture.sample_job,'Local JSON preview');
      equal(result.taskGraph,fixture.sample_graph,'Graph export');
      equal(result.viewport,{width,height},'Viewport');
      const localFile=await download(cdp,page.sessionId,'local-download','local-job.json',downloadDir);
      equal(localFile.json,fixture.sample_job,'Actual local job download');
      const graphFile=await download(cdp,page.sessionId,'download','gideon-tasks.json',downloadDir);
      equal(graphFile.json,fixture.sample_graph,'Actual graph download');
      check(page.observed.errors.length===0,'Page errors: '+page.observed.errors.join('; '));
      check(page.observed.outbound.length===0,'Page attempted outbound requests: '+page.observed.outbound.join('; '));
      const compact=({json,...rest})=>rest;
      report.viewports.push({...result.viewport,status:'pass',local_job_cases:result.jobs.length,graph_cases:result.graphs.length,checks:result.checks,downloads:[compact(localFile),compact(graphFile)],page_errors:0,outbound_attempts:0});
    }finally{cdp.listeners.delete(page.listener);await cdp.send('Target.closeTarget',{targetId:page.targetId}).catch(()=>{});}
  }
}catch(error){report={...(report||{}),status:'fail',error:error.stack||String(error)};process.exitCode=1;}
finally{
  const cleaned=await cleanup(state);report={...(report||{status:'fail'}),cleanup:cleaned};
  if(state.profile && (!cleaned.owned_browser_closed || !cleaned.temporary_profile_removed)){report.status='fail';process.exitCode=1;}
  process.stdout.write(JSON.stringify(report,null,2)+'\n');
}
