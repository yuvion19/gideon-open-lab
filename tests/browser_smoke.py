"""Optional real-browser smoke test: install Playwright separately.
Test the exact generated HTML in a real browser with network offline.
This uses set_content, not file:// navigation (which may be blocked by browser policy).
Run: python tests/browser_smoke.py --chromium /path/to/chromium
"""
from pathlib import Path
import argparse
import tempfile
import shutil
import sys
import json
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.skill_router import recommend

def run(executable):
    entries=json.loads((ROOT/'catalog/skills.json').read_text(encoding='utf-8'))
    names=sorted(entry['name'] for entry in entries)
    assert len(names)==len(set(names)), 'Duplicate skills in registry'
    packs=json.loads((ROOT/'catalog/packs.json').read_text(encoding='utf-8'))
    pack_names=[pack['name'] for pack in packs]
    tools=json.loads((ROOT/'catalog/tools.json').read_text(encoding='utf-8'))
    reviewed=sum(tool['license_review']=='source-reviewed' for tool in tools)
    expected_sources={
        'source-'+name+suffix:(ROOT/'skills'/name/filename).read_text(encoding='utf-8')
        for name in names for suffix,filename in [('', 'SKILL.md'),('-ru', 'SKILL.ru.md')]
    }
    case_files=['router-cases','router-unseen-cases','router-v05-cases','router-v05-holdout-cases','router-v08-cases','router-v10-cases','router-workflows']
    queries=[case['query'] for name in case_files for case in json.loads((ROOT/f'examples/{name}.json').read_text(encoding='utf-8'))]
    expected=[recommend(query,entries,3) for query in queries]
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        # Isolate the deployable folder; no repo files outside docs are available.
        site=Path(tmp)/'index.html'
        shutil.copyfile(ROOT/'docs/index.html',site)
        launch={'headless':True,'args':['--no-sandbox']}
        if executable: launch['executable_path']=executable
        browser=p.chromium.launch(**launch)
        for viewport in [{'width':1440,'height':900},{'width':390,'height':844}]:
            context=browser.new_context(viewport=viewport,offline=True,permissions=['clipboard-read','clipboard-write'])
            page=context.new_page();errors=[];external=[]
            page.on('pageerror',lambda e: errors.append(str(e)))
            page.on('request',lambda r: external.append(r.url) if r.url.startswith(('http://','https://')) else None)
            page.set_content(site.read_text(encoding='utf-8'));page.wait_for_selector('#filters',state='visible')
            assert page.locator('.skill:visible').count()==len(names)
            assert page.locator('.skill').evaluate_all('(cards)=>cards.map(card=>card.id)')==['skill-'+name for name in names]
            assert page.locator('.skill pre').evaluate_all('(sources)=>Object.fromEntries(sources.map(source=>[source.id,source.textContent]))')==expected_sources
            assert page.locator('.skill pre').count()==2*len(names)
            assert page.locator('#brief-skill option').evaluate_all('(options)=>options.map(option=>option.value).filter(Boolean)')==names
            assert page.locator('[data-chat-skill]').evaluate_all('(inputs)=>inputs.map(input=>input.value)')==names
            assert page.locator('#chat-pack option').evaluate_all('(options)=>options.map(option=>option.value).filter(Boolean)')==pack_names
            assert page.locator('#catalog li').count()==len(tools)
            assert page.locator('.pack-card').count()==len(packs)
            assert page.locator('.pack-card pre').all_text_contents()==['python tools/install_pack.py '+name+' --target ./local-skills' for name in pack_names]
            page.locator('#tool-evidence').select_option('true');assert page.locator('.catalog-item:visible').count()==reviewed
            page.locator('#tool-search').fill('llama.cpp');assert page.locator('.catalog-item:visible').count()==1
            assert 'MIT' in page.locator('.catalog-item:visible').inner_text()
            page.locator('#tool-category').select_option('web');assert page.locator('.catalog-item:visible').count()==0
            page.locator('#tool-reset').click();assert page.locator('.catalog-item:visible').count()==len(tools)
            page.locator('#tool-evidence').select_option('false');assert page.locator('.catalog-item:visible').count()==len(tools)-reviewed
            page.locator('#tool-reset').click()
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            page.locator('#search').fill('контекст');assert page.locator('#skill-hyperflow').is_visible()
            page.locator('#category').select_option('agents');assert page.locator('#skill-hyperflow').is_visible()
            page.locator('#search').fill('zzzz123987');assert page.locator('#no-results').is_visible()
            page.locator('#clear').click();assert page.locator('.skill:visible').count()==len(names)
            page.locator('[data-language=ru]').click();assert page.locator('html').get_attribute('lang')=='ru'
            assert f'{len(names)} из {len(names)}' in page.locator('#count').inner_text()
            assert f'{len(tools)} из {len(tools)}' in page.locator('#tool-count').inner_text()
            page.locator('#skill-hyperflow summary').click();assert page.locator('#source-hyperflow-ru').is_visible();assert not page.locator('#source-hyperflow').is_visible()
            page.locator('#skill-hyperflow button.copy').click();page.wait_for_function("document.getElementById('feedback').textContent.length > 0")
            message=page.locator('#feedback').inner_text()
            if 'скопирована' in message:
                assert page.evaluate('navigator.clipboard.readText()')==page.locator('#source-hyperflow-ru').text_content()
                copy_mode='clipboard content verified'
            else:
                assert 'вручную' in message
                assert 'Определи результат' in page.evaluate('window.getSelection().toString()')
                copy_mode='manual copy selection verified'
            page.locator('[data-language=en]').click();assert f'{len(names)} of {len(names)}' in page.locator('#count').inner_text()
            page.locator('#brief-generate').click();assert 'Enter a goal' in page.locator('#brief-status').inner_text()
            actual=page.evaluate('(queries)=>queries.map(q=>rankSkills(q,3))',queries)
            assert actual==expected,'Browser/Python router parity failure'
            page.locator('#brief-goal').fill('Нейросети для видеокарты')
            page.locator('#router-recommend').click()
            assert page.locator('#router-results button').first.get_attribute('data-skill')=='local-ai-fit'
            assert not page.locator('#brief-skill').input_value(), 'Recommendations must not select automatically'
            page.locator('#router-results button').first.click();assert page.locator('#brief-skill').input_value()=='local-ai-fit'
            page.locator('[data-language=ru]').click();assert 'Выбрать' in page.locator('#router-results button').first.inner_text()
            page.locator('#brief-goal').fill('Приготовить ужин');assert page.locator('#router-results button').count()==0
            page.locator('#router-recommend').click();assert 'Нет подходящих' in page.locator('#router-status').inner_text()
            page.locator('#brief-reset').click();assert not page.locator('#brief-skill').input_value()
            page.locator('[data-language=en]').click()
            print(f'PASS: {len(queries)} browser/Python parity cases; manual selection, no match and stale results clearing')
            page.locator('#brief-goal').fill('Fix existing HTML app <script>literal</script>')
            page.locator('#brief-context').fill('Keep the original design')
            page.locator('#brief-limits').fill('No publishing')
            page.locator('#brief-checks').fill('Run offline tests')
            page.locator('#brief-skill').select_option('hyperflow')
            page.locator('#brief-generate').click()
            brief=page.locator('#brief-output').input_value()
            assert '## Goal' in brief and 'name: hyperflow' in brief and '<script>literal</script>' in brief
            page.locator('[data-language=ru]').click();assert '## Цель' in page.locator('#brief-output').input_value()
            page.locator('#brief-copy').click();page.wait_for_function("document.getElementById('brief-status').textContent.includes('Скоп')")
            message=page.locator('#brief-status').inner_text()
            if message=='Скопировано.':assert page.evaluate('navigator.clipboard.readText()')==page.locator('#brief-output').input_value()
            else:assert page.locator('#brief-output').evaluate('(el)=>el.selectionEnd-el.selectionStart')==len(page.locator('#brief-output').input_value())
            page.locator('#brief-goal').fill('New task');assert not page.locator('#brief-output').input_value()
            page.locator('#brief-reset').click();assert not page.locator('#brief-goal').input_value()
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            assert not errors,errors
            assert not external,external
            print(f"PASS: {viewport['width']}x{viewport['height']} offline; search, filter, reset, RU/EN, {copy_mode}, no overflow or JS errors")
            context.close()
        context=browser.new_context(java_script_enabled=False,offline=True,viewport={'width':390,'height':844})
        page=context.new_page();page.set_content(site.read_text(encoding='utf-8'));assert page.locator('.skill:visible').count()==len(names)
        assert page.locator('.skill').evaluate_all('(cards)=>cards.map(card=>card.id)')==['skill-'+name for name in names]
        page.locator('#skill-hyperflow summary').click();assert page.locator('#source-hyperflow').is_visible()
        print(f'PASS: no-JavaScript fallback; all {len(names)} registered skills visible and native details works')
        context.close();browser.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--chromium');a=p.parse_args();run(a.chromium)
