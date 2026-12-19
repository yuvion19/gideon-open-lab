"""Optional real-browser checks for the local job builder; requires Playwright.

No dependency download is performed. Example: python tests/browser_studio_local.py
--chromium /path/to/an/already-installed/chromium. These are synthetic job tests,
not Ollama/model execution or physical-device compatibility evidence.
"""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.local_inference import plan_local, load_job
from tests.test_studio_local import values, python_job
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--chromium',default=None)
    args=parser.parse_args();count=0
    fixtures=[values(),values(prompt='😀'*20),values(prompt='\ufeff'),
        values(prompt=''),values(**{'model-name':'model:cloud'}),
        values(**{'model-digest':''}),values(**{'model-vram':''}),
        values(**{'available-ram':'1'}),values(**{'model-context':'255'}),
        values(**{'context':'32769'}),values(**{'output':'2049'}),
        values(**{'input-reserve':'1'})]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=args.chromium,headless=True)
        for width in (390,1440):
            context=browser.new_context(viewport={'width':width,'height':900},accept_downloads=True)
            page=context.new_page();errors=[];requests=[]
            page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url))
            page.set_content((ROOT/'docs/studio.html').read_text(encoding='utf-8'))
            assert page.locator('#app').is_visible()
            assert page.locator('#local-download').is_disabled()
            for field in ('model-name','model-digest','model-ram','model-vram','available-ram','available-vram'):
                assert page.locator('#local-'+field).input_value()==''
            for fixture in fixtures:
                try:
                    expected=python_job(fixture)
                    valid=plan_local(expected)['status']=='ready'
                except (ValueError,TypeError):valid=False
                actual=page.evaluate('(v)=>{try{return {job:buildLocalJob(v)}}catch(e){return {error:true}}}',fixture)
                assert ('job' in actual)==valid,(fixture,actual)
                if valid:assert actual['job']==expected
                count+=1
            sample=values(prompt='<img src=x onerror=alert(1)> Тест 😀')
            for key,value in sample.items():page.locator('#local-'+key).fill(value)
            assert page.locator('#local-download').is_enabled()
            page.locator('#local-preview').click()
            expected=python_job(sample)
            assert json.loads(page.locator('#local-json').inner_text())==expected
            assert page.locator('img').count()==0
            with page.expect_download() as downloaded:page.locator('#local-download').click()
            assert downloaded.value.suggested_filename=='local-job.json'
            actual=load_job(Path(downloaded.value.path()))
            assert actual==expected and plan_local(actual)['status']=='ready'
            page.locator('#local-model-digest').fill('bad')
            assert page.locator('#local-download').is_disabled()
            assert page.locator('#local-preview').is_disabled()
            assert page.locator('#local-json').inner_text()==''
            page.locator('#local-model-digest').fill(sample['model-digest'])
            page.locator('#en').click()
            assert page.locator('#local-status').inner_text().startswith('Job passes')
            assert page.locator('#local-prompt').input_value()==sample['prompt']
            page.locator('#local-model-ram').fill('')
            assert page.locator('#local-download').is_disabled()
            page.locator('#local-model-ram').fill('512')
            assert page.locator('#local-download').is_enabled()
            page.locator('#ru').click()
            assert page.locator('#local-status').inner_text().startswith('Задание прошло')
            assert page.locator('#local-prompt').input_value()==sample['prompt']
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert not errors,errors
            assert not requests,requests
            context.close()
        browser.close()
    print(f'PASS: {count} local-job Python/browser parity cases; RU/EN, unknown fields, safe text, real JSON downloads, invalidation and two widths, no network')


if __name__=='__main__':main()
