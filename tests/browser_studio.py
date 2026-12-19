"""Optional Chromium integration checks using Playwright and Python graph oracle."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.project_plan import plan
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]

def cases():
    return [
        [{'id':'a','title':'А'}],
        [{'id':'a','title':'A','status':'done','evidence':'fixture'}, {'id':'b','title':'B','depends_on':['a'],'approval_required':True}],
        [{'id':'a','title':'A','status':'done','evidence':'fixture'}, {'id':'b','title':'B','depends_on':['a'],'approval_required':True,'approved':True}],
        [{'id':'a','title':'A','status':'failed'}, {'id':'b','title':'B','depends_on':['a']}],
        [{'id':'__proto__','title':'bad'}],
        [{'id':'constructor','title':'valid'}, {'id':'b','title':'B','depends_on':['constructor']}],
        [{'id':'a','title':'A','depends_on':['b']},{'id':'b','title':'B','depends_on':['a']}],
        [{'id':'a','title':'A','status':'done'}],
        [{'id':'a','title':'A','depends_on':['missing']}],
        [{'id':'a','title':'A','approved':1}],
        [{'id':'a','title':'A','status':None}],
        [{'id':'a','title':'A','depends_on':None}],
        [{'id':'a','title':'A'},{'id':'a','title':'B'}],
        [{'id':'a','title':'A','status':'running','approval_required':True}],
        [{'id':'a','title':'😀'*500}],
        [{'id':'a','title':'😀'*501}],
        [{'id':'a','title':'A','status':'running','depends_on':['b']},{'id':'b','title':'B'}],
        [{'id':'a\u2028','title':'A'}],
        [{'id':'a','title':'\u001c'}],
        [{'id':'a','title':'\ufeff'}],
        []]

def main():
    p=argparse.ArgumentParser();p.add_argument('--chromium',default=None);a=p.parse_args();count=0
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=a.chromium,headless=True)
        for width in (390,1440):
            context=browser.new_context(viewport={'width':width,'height':900},accept_downloads=True)
            page=context.new_page(); errors=[]; requests=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url));page.set_content((ROOT/'docs/studio.html').read_text(encoding='utf-8'))
            assert page.locator('#app').is_visible();assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            for tasks in cases():
                try: expected={'valid':True,'plan':plan(tasks)}
                except (ValueError,TypeError):expected={'valid':False}
                actual=page.evaluate('(v)=>{try{return {valid:true,plan:plan(v)}}catch(e){return {valid:false}}}',tasks)
                assert actual==expected,(tasks,actual,expected);count+=1
            sample=[{'id':'a','title':'<img src=x onerror=alert(1)>','status':'done','evidence':'manual ref'},{'id':'b','title':'Release','depends_on':['a'],'approval_required':True}]
            page.locator('#input').fill(json.dumps(sample));page.locator('#import').click();assert page.locator('#task-0-title').input_value()==sample[0]['title'];assert page.locator('img').count()==0
            assert '"b"' in page.locator('#details').inner_text();page.locator('#en').click();assert page.locator('#status').inner_text().startswith('Graph valid')
            page.locator('#input').fill('[{"id":"bad","title":"invalid","depends_on":["missing"]}]');page.locator('#import').click();assert 'Import rejected' in page.locator('#status').inner_text();assert page.locator('#task-0-id').input_value()=='a'
            page.locator('#validate').click();page.locator('#export').click();assert json.loads(page.locator('#input').input_value())==sample
            with page.expect_download() as download:page.locator('#download').click()
            assert json.loads(Path(download.value.path()).read_text(encoding='utf-8'))==sample
            page.locator('#task-1-title').fill('');assert page.locator('#download').is_disabled();page.locator('#task-1-title').fill('Release');assert page.locator('#download').is_enabled()
            page.locator('#add').click();assert page.locator('fieldset').count()==3
            assert not errors,errors;assert not requests,requests
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            context.close()
        browser.close()
    print(f'PASS: {count} Python/Chromium graph cases; bilingual UI, invalid import, safe text, download, mobile layout, no network')
if __name__=='__main__':main()
