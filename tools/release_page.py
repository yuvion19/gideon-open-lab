"""Build a standalone, hash-verifying download page from a reviewed release ZIP."""
import argparse
import base64
import hashlib
import io
from pathlib import Path
import re
import sys
import zipfile

if __package__:
    from .release import MAX_TOTAL, PREFIX, verify
else:
    from release import MAX_TOTAL, PREFIX, verify

MAX_ARCHIVE_BYTES = MAX_TOTAL + 4_000_000
VERSION = re.compile(r'[0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*)?\Z')


def inspect_archive(archive: Path):
    # Verify a single bounded snapshot, not one read followed by a different file read.
    if not archive.is_file() or archive.is_symlink():
        raise ValueError('archive must be a regular, non-symlink file')
    with archive.open('rb') as stream:
        raw = stream.read(MAX_ARCHIVE_BYTES + 1)
    if len(raw) > MAX_ARCHIVE_BYTES:
        raise ValueError('archive exceeds download-page size limit')
    count = verify(io.BytesIO(raw))
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        version = z.read(PREFIX + 'VERSION').decode('utf-8').strip()
    if len(version) > 48 or not VERSION.fullmatch(version):
        raise ValueError('invalid release version')
    return raw, version, count, hashlib.sha256(raw).hexdigest()


def render_page(archive: Path) -> str:
    raw, version, count, digest = inspect_archive(archive)
    encoded = base64.b64encode(raw).decode('ascii')
    encoded = '\n'.join(encoded[i:i + 120] for i in range(0, len(encoded), 120))
    # All substitutions are constrained to digits, safe version text, hex or base64.
    return '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark"><title>GIDEON Open Lab — Verified ZIP</title>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<style>
:root{color-scheme:light dark;--bg:#f4f6fa;--surface:#fff;--text:#14213a;--line:#cbd5e1;--accent:#1555a8}@media(prefers-color-scheme:dark){:root{--bg:#0e1522;--surface:#172236;--text:#edf4ff;--line:#43536d;--accent:#9accff}}*{box-sizing:border-box}[hidden]{display:none!important}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.6 system-ui,sans-serif}main{max-width:760px;margin:auto;padding:clamp(20px,5vw,48px)}h1{font-size:clamp(2rem,7vw,3rem);line-height:1.15;overflow-wrap:anywhere}p{margin:10px 0 16px}.panel{padding:20px;border:1px solid var(--line);border-radius:16px;background:var(--surface)}a,button{color:var(--accent)}button,.download{font:inherit;font-weight:650;display:inline-block;padding:10px 14px;min-height:44px;background:var(--surface);border:1px solid var(--line);border-radius:8px;cursor:pointer}button[aria-pressed=true]{border:2px solid var(--accent)}:focus-visible{outline:3px solid var(--accent);outline-offset:3px}code{overflow-wrap:anywhere;white-space:normal}.actions{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:16px 0}
</style></head><body><main>
<div class="actions" aria-label="Language"><button type="button" data-lang="en" aria-pressed="true">EN</button><button type="button" data-lang="ru" aria-pressed="false" lang="ru">RU</button></div>
<h1>GIDEON Open Lab ''' + version + '''</h1>
<p data-en>Manifest-verified source archive. No account or API required.</p><p data-ru hidden>Архив исходников, проверенный по манифесту. Без аккаунта и API.</p>
<div class="panel" id="archive-panel" data-bytes="''' + str(len(raw)) + '''" data-sha="''' + digest + '''">
<p data-en>''' + str(count) + ''' source files · ''' + str(len(raw)) + ''' bytes</p><p data-ru hidden>''' + str(count) + ''' файлов исходников · ''' + str(len(raw)) + ''' байт</p>
<p>SHA-256: <code>''' + digest + '''</code></p>
<div class="actions"><a class="download" id="archive-download" download="GIDEON-Open-Lab-v''' + version + '''.zip" hidden><span data-en>Download ZIP</span><span data-ru hidden>Скачать ZIP</span></a><span id="verify-status" role="status" aria-live="polite">Checking SHA-256…</span></div>
<noscript>JavaScript required for verification and download. / Для проверки и скачивания нужен JavaScript.</noscript>
<p data-en>A matching checksum verifies integrity, not the publisher's identity, safety or code provenance. Review the source before running it.</p><p data-ru hidden>Совпадение контрольной суммы подтверждает целостность, но не личность издателя, безопасность или происхождение кода. Проверьте исходники перед запуском.</p></div>
<p><a href="https://github.com/yuvion19/gideon-open-lab">GitHub · GIDEON Open Lab</a></p></main>
<script id="archive-data" type="application/octet-stream">
''' + encoded + '''
</script><script>
'use strict';
const panel=document.getElementById('archive-panel'), link=document.getElementById('archive-download'), status=document.getElementById('verify-status');
let language='en', state='checking', blobUrl=null;
const messages={checking:['Checking SHA-256…','Проверка SHA-256…'],ready:['Integrity verified.','Целостность подтверждена.'],failed:['Verification failed or unavailable. Download disabled.','Проверка не пройдена или недоступна. Скачивание отключено.']};
function show(){status.textContent=messages[state][language==='ru'?1:0];link.hidden=state!=='ready';}
function changeLanguage(lang){language=lang;document.documentElement.lang=lang;for(const e of document.querySelectorAll('[data-en],[data-ru]'))e.hidden=!e.hasAttribute('data-'+lang);for(const b of document.querySelectorAll('[data-lang]'))b.setAttribute('aria-pressed',String(b.dataset.lang===lang));show();}
for(const b of document.querySelectorAll('[data-lang]'))b.addEventListener('click',()=>changeLanguage(b.dataset.lang));
async function verifyArchive(){try{if(!window.crypto||!crypto.subtle)throw Error('Web Crypto unavailable');const bytes=Uint8Array.from(atob(document.getElementById('archive-data').textContent.replace(/\\s/g,'')),c=>c.charCodeAt(0));if(bytes.length!==Number(panel.dataset.bytes))throw Error('length');const actual=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');if(actual!==panel.dataset.sha)throw Error('hash');blobUrl=URL.createObjectURL(new Blob([bytes],{type:'application/zip'}));link.href=blobUrl;state='ready';}catch{state='failed';link.removeAttribute('href');}finally{show();}}
window.addEventListener('pagehide',e=>{if(!e.persisted&&blobUrl)URL.revokeObjectURL(blobUrl);});verifyArchive();
</script></body></html>
'''


def build_page(archive: Path, destination: Path) -> None:
    html = render_page(archive).encode('utf-8')
    # Do not publish, overwrite, or execute the supplied archive.
    if destination.suffix.lower() != '.html':
        raise ValueError('output must have an .html extension')
    created = False
    try:
        with destination.open('xb') as stream:
            created = True
            stream.write(html)
    except BaseException:
        if created:
            destination.unlink(missing_ok=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    try:
        build_page(args.archive, args.destination)
        print('PASS: standalone download page written; publish separately after review')
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
