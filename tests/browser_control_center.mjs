import assert from 'node:assert/strict';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';
const [pw,chrome,out]=process.argv.slice(2);
assert(pw&&chrome&&out);
const {chromium}=createRequire(import.meta.url)(path.resolve(pw));
const browser=await chromium.launch({executablePath:chrome,headless:true,args:['--disable-background-networking']});
const results=[];
try{
 for(const width of [320,390,1440]){
  for(const colorScheme of ['light','dark']){
   const context=await browser.newContext({viewport:{width,height:900},colorScheme,offline:true,reducedMotion:'reduce'});
   const page=await context.newPage(),errors=[],remote=[];
   page.on('pageerror',e=>errors.push(String(e)));
   page.on('request',r=>{if(/^https?:/.test(r.url()))remote.push(r.url())});
   await page.goto(pathToFileURL(path.resolve('docs/control-center.html')).href);
   assert.equal(await page.locator('#metrics .metric').count(),4);
   assert.equal(await page.locator('#profile option').count(),7);
   assert.equal(await page.locator('#recipe option').count(),12);
   await page.locator('#profile').selectOption('mcp');
   await page.locator('#recipe').selectOption('mcp');
   assert((await page.locator('#prompt-command').inputValue()).includes('--recipe mcp --profile mcp'));
   const data=JSON.parse(await page.locator('#data').textContent());
   assert.equal(await page.locator('#reference-list li').count(),data.recipes.mcp.tools.length);
   assert.deepEqual(JSON.parse(await page.locator('#reference-evidence').textContent()),data.recipes.mcp.tools.map(n=>data.reference_evidence[n]));
   assert.deepEqual(JSON.parse(await page.locator('#reference-approvals').textContent()),data.approvals);
   assert((await page.locator('#reference-counts').textContent()).includes('26 reviewed'));
   await page.locator('#mcp-tool').selectOption('plan_tasks');
   assert.equal(JSON.parse(await page.locator('#mcp-info').textContent()).name,'plan_tasks');
   await page.locator('#workers').selectOption('1');
   await page.locator('#approved').check();
   assert.equal(JSON.parse(await page.locator('#wave-info').textContent()).waves.length,3);
   await page.locator('#workers').selectOption('2');
   assert.equal(JSON.parse(await page.locator('#wave-info').textContent()).waves.length,2);
   await page.locator('#ru').click();
   assert.equal(await page.locator('html').getAttribute('lang'),'ru');
   await page.locator('#preset').selectOption('orbit-motion');
   await page.locator('#theme').selectOption('amber');
   const frame=page.frameLocator('#preview');
   await frame.locator('h1').waitFor();
   assert.equal(await frame.locator('html').getAttribute('lang'),'ru');
   assert.equal(await frame.locator('.orb').evaluate(e=>getComputedStyle(e).animationName),'none');
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   assert.deepEqual(errors,[]);assert.deepEqual(remote,[]);
   if(width===1440)await page.screenshot({path:path.join(out,'control-'+colorScheme+'.png'),fullPage:true});
   results.push({width,colorScheme,pass:true});await context.close();
  }
 }
 console.log(JSON.stringify({browser:browser.version(),checks:results.length,results}));
}finally{await browser.close()}
