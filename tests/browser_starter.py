"""Optional offline Chromium smoke test of the starter, using Playwright."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'),headless=True,args=['--no-sandbox'])
    for w,h in [(390,844),(1440,900)]:
        page=b.new_page(viewport={'width':w,'height':h});errors=[];net=[]
        page.on('pageerror',lambda e: errors.append(str(e)));page.on('request',lambda r:net.append(r.url))
        page.set_content((ROOT/'docs/starter.html').read_text(encoding='utf-8'))
        page.fill('#task','<img src=x onerror=alert(1)>');page.locator('#task').press('Enter')
        assert page.locator('#tasks li').count()==1 and page.locator('#tasks img').count()==0
        page.locator('#tasks input').check();page.locator('#tasks button').click();assert page.locator('#tasks li').count()==0
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth') and not errors and not net
        page.close();print(f'PASS starter {w}x{h}: add, check, remove, literal HTML input, no JS errors or requests')
    b.close()
