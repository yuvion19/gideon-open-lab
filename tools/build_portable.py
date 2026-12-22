"""Bundle the catalog and both companion pages in one offline HTML file."""
import argparse
import json
from pathlib import Path
if __package__:
    from .build_site import render, ROOT
else:
    from build_site import render, ROOT


def portable(root=ROOT,lang='en'):
    if lang not in ('en','ru'):
        raise ValueError('unknown language')
    page=render(root)
    pages={}
    for name in ('starter','studio'):
        path=root/'docs'/(name+'.html')
        if path.is_symlink() or not path.is_file():
            raise ValueError('missing source page')
        pages[name]=path.read_text(encoding='utf-8').replace('href="index.html"',
            'href="#return" onclick="window.parent.postMessage(\'lab:close\',\'*\');return false"')
        page=page.replace('href="'+name+'.html"','href="#'+name+'-tool" data-open="'+name+'"')
    data=json.dumps(pages,ensure_ascii=True).replace('<',r'\u003c').replace('>',r'\u003e')
    extras="""<dialog id="companion" style="width:97vw;max-width:1450px;padding:8px;border:0;border-radius:12px">
<button type="button" id="close-window">← GIDEON Open Lab</button>
<iframe title="GIDEON Studio" style="display:block;width:100%;height:80vh;border:none" sandbox="allow-scripts allow-downloads"></iframe>
</dialog><script>
(()=>{const pages=DATA, popup=document.getElementById('companion'), frame=popup.querySelector('iframe');
for(const a of document.querySelectorAll('[data-open]')){
 a.onclick=e=>{e.preventDefault();frame.srcdoc=pages[a.dataset.open];popup.showModal();
 };
}
document.getElementById('close-window').onclick=()=>popup.close();
window.addEventListener('message',e=>{if(e.source===frame.contentWindow&&e.data==='lab:close')popup.close();});
popup.onclose=()=>{frame.removeAttribute('srcdoc');};
if('LANGUAGE'==='ru')document.querySelector('[data-language=ru]').click();
})();</script>""".replace("'LANGUAGE'",json.dumps(lang)).replace('DATA',data)
    return page.replace('</body></html>',extras+'</body></html>')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--lang',choices=['en','ru'],default='en')
    a=parser.parse_args()
    if a.output.suffix.lower()!='.html' or a.output.resolve().is_relative_to(ROOT.resolve()):
        parser.error('choose a new HTML file outside the source tree')
    html=portable(lang=a.lang)
    with a.output.open('x',encoding='utf-8',newline='\n') as stream:
        stream.write(html)


if __name__=='__main__':
    main()
