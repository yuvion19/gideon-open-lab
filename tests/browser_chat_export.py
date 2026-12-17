"""Optional browser parity smoke test; requires Playwright and Chromium."""
import sys,json,os
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from tools.chat_export import export_prompt
from tools.install_pack import load_packs
skills=sorted(x['name'] for x in json.loads((root/'catalog/skills.json').read_text()));packs=load_packs();errors=[];requests=[];count=0
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'),headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':390,'height':844},accept_downloads=True)
    page.on('pageerror',lambda e: errors.append(str(e)));page.on('request',lambda r:requests.append(r.url));page.set_content((root/'docs/index.html').read_text(),wait_until='load')
    assert page.locator('#chat-panel').is_visible();assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    for lang in ['en','ru']:
        page.select_option('#chat-lang',lang)
        for skill in skills:
            page.locator(f'[data-chat-skill][value="{skill}"]').check();page.locator('#chat-generate').click();assert page.locator('#chat-output').input_value()==export_prompt([skill],lang=lang),skill;page.locator(f'[data-chat-skill][value="{skill}"]').uncheck();count+=1
        for pack in packs:
            page.select_option('#chat-pack',pack['name']);page.locator('#chat-generate').click();assert page.locator('#chat-output').input_value()==export_prompt(pack=pack['name'],lang=lang),pack['name'];count+=1
        page.select_option('#chat-pack','')
    page.locator('[data-chat-skill][value="hyperflow"]').check();page.locator('#chat-generate').click();out=page.locator('#chat-output').input_value();assert out
    page.fill('#chat-budget',str(len(out)-1));assert page.locator('#chat-output').input_value()=='';page.locator('#chat-generate').click();assert 'exceeded' in page.locator('#chat-status').inner_text();assert page.locator('#chat-copy').is_disabled()
    page.fill('#chat-budget',str(len(out)));page.locator('#chat-generate').click();assert page.locator('#chat-output').input_value()==out
    page.locator('[data-language="ru"]').click();assert 'символов' in page.locator('#chat-status').inner_text()
    with page.expect_download() as dl:page.locator('#chat-save').click()
    assert dl.value.path().read_bytes()==out.encode('utf-8');assert dl.value.suggested_filename=='gideon-chat-ru.txt'
    page.locator('#chat-copy').click();assert page.locator('#chat-status').inner_text() in ['Скопировано.','Скопируйте выделенный текст вручную.']
    page.locator('#chat-reset').click();assert page.locator('#chat-output').input_value()=='' and page.locator('#chat-copy').is_disabled()
    page.locator('#chat-generate').click();assert 'Выберите' in page.locator('#chat-status').inner_text()
    # Search is a view filter only, and must never silently remove chosen skills.
    page.locator('#chat-search').fill('hyperflow');assert page.locator('[data-chat-search]:visible').count()>=1
    page.locator('[data-chat-skill][value="hyperflow"]').check()
    assert 'выбрано 1' in page.locator('#chat-selection-count').inner_text()
    page.locator('#chat-search').fill('not-a-real-skill-1234567')
    assert page.locator('#chat-no-results').is_visible();assert page.locator('[data-chat-search]:visible').count()==0
    assert page.locator('[data-chat-skill][value="hyperflow"]').is_checked()
    page.locator('#chat-generate').click();assert page.locator('#chat-output').input_value()==export_prompt(['hyperflow'],lang='ru')
    page.locator('#chat-search-clear').click();assert page.locator('[data-chat-search]:visible').count()==len(skills)
    page.locator('#chat-search').fill('клавиатура');assert page.locator('[data-chat-skill][value="accessibility-audit"]').is_visible()
    page.locator('[data-language="en"]').click();assert '1 selected' in page.locator('#chat-selection-count').inner_text()
    page.locator('#chat-reset').click();assert page.locator('#chat-search').input_value()=='' and '0 selected' in page.locator('#chat-selection-count').inner_text()
    assert page.locator('[data-chat-search]:visible').count()==len(skills)
    page.set_viewport_size({'width':1440,'height':900});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors,errors;assert not requests,requests
    browser.close()
print(f'PASS: {count} exact browser/Python comparisons; budget, clear, download, clipboard, RU/EN, selection-preserving bilingual search, mobile/desktop layout, no network requests or JS errors.')
