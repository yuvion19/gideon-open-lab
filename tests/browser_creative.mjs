/* Optional smoke test: node tests/browser_creative.mjs PLAYWRIGHT_DIR CHROME_EXE PACKAGE_ROOT */
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';
const [pw,chrome,root]=process.argv.slice(2);
assert(pw&&chrome&&root,'Supply installed Playwright path, browser path and package root');
const {chromium}=createRequire(import.meta.url)(path.resolve(pw));
const browser=await chromium.launch({executablePath:chrome,headless:true,args:['--disable-background-networking']});
const results=[];
try{
 for(const preset of ['editorial-grid','orbit-motion','cube-glb']){
  for(const theme of ['mint','amber'])for(const lang of ['en','ru']){
   for(const width of [320,1440]){
    const context=await browser.newContext({viewport:{width,height:900},reducedMotion:'no-preference',offline:true});
    const page=await context.newPage();
    const remote=[],errors=[];
    page.on('request',r=>{if(/^https?:/.test(r.url()))remote.push(r.url())});
    page.on('pageerror',e=>errors.push(String(e)));
    const folder=path.join(root,[preset,theme,lang].join('-'));
    await page.goto(pathToFileURL(path.join(folder,'preview.html')).href);
    assert.equal(await page.locator('html').getAttribute('lang'),lang);
    assert.equal(await page.locator('h1').count(),1);
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    if(preset==='orbit-motion'){
     const state=()=>page.locator('.orb').evaluate(e=>getComputedStyle(e).animationPlayState);
     assert.equal(await state(),'paused');
     await page.locator('#play').focus();
     await page.keyboard.press('Space');
     assert.equal(await state(),'running');
     await page.keyboard.press('Space');
     assert.equal(await state(),'paused');
     await page.emulateMedia({reducedMotion:'reduce'});
     await page.locator('#play').check();
     assert.equal(await page.locator('.orb').evaluate(e=>getComputedStyle(e).animationName),'none');
    }
    assert.deepEqual(remote,[]);assert.deepEqual(errors,[]);
    if(width===1440&&lang==='en'&&theme==='mint'){
     await page.screenshot({path:path.join(root,preset+'.png'),fullPage:true});
    }
    results.push({preset,theme,lang,width,pass:true});
    await context.close();
   }
  }
 }
 console.log(JSON.stringify({browser:browser.version(),checks:results.length,results}));
}finally{await browser.close()}
