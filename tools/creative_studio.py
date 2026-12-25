"""Build original offline creative examples, with no external runtime."""
import argparse
import hashlib
from itertools import islice
from html import escape
import json
from pathlib import Path
import struct
import sys
if __package__:
    from . import asset_3d, workflow_recipe
else:
    import asset_3d, workflow_recipe

PRESETS={'editorial-grid':'design','orbit-motion':'motion','cube-glb':'3d'}
THEMES={
    'mint':('#101e25','#20323a','#ebf9f5','#9aebc8',(0.32,0.83,0.58,1)),
    'amber':('#25201a','#383027','#fff5e3','#ffd68a',(0.88,0.57,0.24,1)),
}
TEXT={
'en':{'design':('Design field notes','A responsive editorial layout','Observe','Compose','Verify'),
      'motion':('Orbit study','A controlled motion example','Play animation','Motion is off by default.'),
      '3d':('Cube study','Schematic preview, not GLB rendering','A six-face mesh with flat normals.')},
'ru':{'design':('Заметки о дизайне','Адаптивная редакционная сетка','Наблюдай','Создавай','Проверяй'),
      'motion':('Орбитальное движение','Управляемая анимация','Включить анимацию','По умолчанию движение выключено.'),
      '3d':('Исследование куба','Схематический вид, не рендер GLB','Шесть граней с плоскими нормалями.')},
}
CSS="""*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 system-ui,sans-serif}
main{width:min(68rem,100%);margin:auto;padding:clamp(1rem,5vw,4rem)}
h1{font-size:clamp(2rem,7vw,4.5rem);line-height:1.04;margin:.4em 0;letter-spacing:-.04em}
small{letter-spacing:.15em;text-transform:uppercase;color:var(--accent)}
.panel{padding:clamp(1.25rem,4vw,2.4rem);background:var(--panel);border-radius:1.4rem}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr));gap:1rem;margin-top:1rem}
.card{min-height:12rem;border-radius:1rem;background:var(--panel);padding:1.2rem;overflow-wrap:anywhere}
.card span{font-size:2rem;color:var(--accent)}svg{display:block;width:100%;height:auto}
input:focus-visible{outline:3px solid var(--accent);outline-offset:4px}label{cursor:pointer}"""
def page(preset,theme,lang,body,extra=''):
    bg,panel,fg,accent,_=THEMES[theme]
    title=TEXT[lang][PRESETS[preset]][0]
    vars=f':root{{--bg:{bg};--panel:{panel};--fg:{fg};--accent:{accent}}}'
    return ('<!doctype html>\n<html lang="'+lang+'"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">'
            '<title>'+escape(title)+'</title><style>'+vars+CSS+extra+'</style></head>'
            '<body><main>'+body+'</main></body></html>\n').encode('utf-8')


def design_page(theme,lang):
    t=TEXT[lang]['design']
    cards=''.join(f'<article class="card"><span>{i:02}</span><h2>{escape(s)}</h2><svg aria-hidden="true" viewBox="0 0 220 70"><rect x="{8+i*12}" y="12" width="{172-i*22}" height="44" rx="8" fill="var(--accent)" opacity=".8"/><circle cx="{178-i*9}" cy="34" r="20" fill="var(--fg)" opacity=".35"/></svg></article>' for i,s in enumerate(t[2:],1))
    body='<section class="panel"><small>GIDEON / 01</small><h1>'+escape(t[0])+'</h1><p>'+escape(t[1])+'</p></section><section class="grid" aria-label="'+escape(t[1],quote=True)+'">'+cards+'</section>'
    return page('editorial-grid',theme,lang,body)


def motion_page(theme,lang):
    t=TEXT[lang]['motion']
    body=('<section class="panel"><small>GIDEON / 02</small><h1>'+escape(t[0])+'</h1><p>'+escape(t[1])+'</p>'
          '<input type="checkbox" id="play"><label for="play"> '+escape(t[2])+'</label><p>'+escape(t[3])+'</p>'
          '<div class="stage"><svg viewBox="0 0 400 240" role="img" aria-labelledby="orbit-title"><title id="orbit-title">'+escape(t[0])+'</title>'
          '<circle cx="200" cy="120" r="84" fill="none" stroke="var(--fg)" opacity=".3" stroke-width="1"/>'
          '<circle cx="200" cy="120" r="31" fill="var(--accent)" opacity=".35"/>'
          '<g class="orb"><circle cx="284" cy="120" r="16" fill="var(--accent)"/><circle cx="284" cy="120" r="24" fill="none" stroke="var(--accent)" opacity=".5"/></g></svg></div></section>')
    extra=('.orb{transform-origin:200px 120px;animation:orbit 4s linear infinite;animation-play-state:paused}'
           '#play:checked~.stage .orb{animation-play-state:running}@keyframes orbit{to{transform:rotate(360deg)}}'
           '@media(prefers-reduced-motion:reduce){.orb{animation:none!important}}')
    return page('orbit-motion',theme,lang,body,extra)


def cube_page(theme,lang,size):
    t=TEXT[lang]['3d']
    body=('<section class="panel"><small>GIDEON / 03</small><h1>'+escape(t[0])+'</h1><p>'+escape(t[1])+'</p>'
          '<svg viewBox="0 0 400 270" role="img" aria-labelledby="cube-title"><title id="cube-title">'+escape(t[0])+'</title>'
          '<g stroke="var(--bg)" stroke-width="2" fill="var(--accent)"><path d="M200 25 330 94 200 163 70 94Z" opacity=".92"/>'
          '<path d="M70 94 200 163 200 250 70 181Z" opacity=".55"/>'
          '<path d="M200 163 330 94 330 181 200 250Z" opacity=".75"/></g></svg>'
          '<p>'+escape(t[2])+f' {size} m × {size} m × {size} m</p></section>')
    return page('cube-glb',theme,lang,body)


def cube(theme,size):
    h=size/2
    faces=[
        ((1,0,0),(0,1,0),(0,0,1)),((-1,0,0),(0,-1,0),(0,0,1)),
        ((0,1,0),(0,0,1),(1,0,0)),((0,-1,0),(0,0,-1),(1,0,0)),
        ((0,0,1),(1,0,0),(0,1,0)),((0,0,-1),(-1,0,0),(0,1,0))]
    vertices=[]; normals=[]; indices=[]
    for n,u,v in faces:
        start=len(vertices)
        for a,b in ((-1,-1),(1,-1),(1,1),(-1,1)):
            vertices.append(tuple(h*(n[i]+a*u[i]+b*v[i]) for i in range(3)))
            normals.append(n)
        indices.extend(start+i for i in (0,1,2,0,2,3))
    parts=[struct.pack('<72f',*(c for p in vertices for c in p)),
           struct.pack('<72f',*(c for n in normals for c in n)),
           struct.pack('<36H',*indices)]
    body=b''.join(parts)
    doc={'asset':{'version':'2.0','generator':'GIDEON Open Lab Creative Studio'},
         'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],
         'meshes':[{'primitives':[{'attributes':{'POSITION':0,'NORMAL':1},'indices':2,'material':0,'mode':4}]}],
         'materials':[{'pbrMetallicRoughness':{'baseColorFactor':list(THEMES[theme][4]),'metallicFactor':0,'roughnessFactor':0.65}}],
         'buffers':[{'byteLength':len(body)}],
         'bufferViews':[{'buffer':0,'byteOffset':0,'byteLength':288,'target':34962},
                        {'buffer':0,'byteOffset':288,'byteLength':288,'target':34962},
                        {'buffer':0,'byteOffset':576,'byteLength':72,'target':34963}],
         'accessors':[{'bufferView':0,'componentType':5126,'count':24,'type':'VEC3','min':[-h]*3,'max':[h]*3},
                      {'bufferView':1,'componentType':5126,'count':24,'type':'VEC3'},
                      {'bufferView':2,'componentType':5123,'count':36,'type':'SCALAR','min':[0],'max':[23]}]}
    data=asset_3d.encode(doc,body)
    if not asset_3d.inspect(data)['subset_passed']:
        raise ValueError('generated GLB did not pass bundled inspector')
    return data


def payloads(preset,theme='mint',lang='en',size=1):
    if (preset not in PRESETS or theme not in THEMES or lang not in TEXT
            or type(size) is not int or not 1<=size<=4 or (preset!='cube-glb' and size!=1)):
        raise ValueError('invalid preset settings')
    root=Path(__file__).resolve().parents[1]
    files={'LICENSE.txt':(root/'LICENSE').read_bytes(), 'NOTICE.txt':(root/'NOTICE').read_bytes()}
    if preset=='editorial-grid':
        files['preview.html']=design_page(theme,lang)
    elif preset=='orbit-motion':
        files['preview.html']=motion_page(theme,lang)
    else:
        files.update({'preview.html':cube_page(theme,lang,size),'model.glb':cube(theme,size)})
    return files


def manifest(preset,theme,lang,size,files):
    return {'schema_version':1,'preset':preset,'theme':theme,'lang':lang,'size':size,
            'recipe':PRESETS[preset],'license':'Apache-2.0',
            'files':{name:{'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
                     for name,raw in sorted(files.items())},
            'scope':'original synthetic example; visual review separate'}


def manifest_bytes(report):
    return (json.dumps(report,ensure_ascii=True,sort_keys=True,indent=2)+'\n').encode('utf-8')


def build(dest,preset,theme='mint',lang='en',size=1):
    files=payloads(preset,theme,lang,size)
    report=manifest(preset,theme,lang,size,files)
    dest=Path(dest)
    dest.mkdir(exist_ok=False)
    for name,raw in files.items():
        with (dest/name).open('xb') as f:
            f.write(raw)
    with (dest/'manifest.json').open('xb') as f:
        f.write(manifest_bytes(report))
    return report


def verify(dest):
    dest=Path(dest)
    if dest.is_symlink() or not dest.is_dir():
        raise ValueError('invalid package directory')
    def read(name):
        p=dest/name
        if p.is_symlink() or not p.is_file():
            raise ValueError('invalid package file')
        with p.open('rb') as f:
            raw=f.read(200001)
        if len(raw)>200000:
            raise ValueError('package file exceeds limit')
        return raw
    raw_manifest=read('manifest.json')
    report=json.loads(raw_manifest)
    settings=[report[k] for k in ('preset','theme','lang','size')]
    files=payloads(*settings)
    expected=manifest(*settings,files)
    names={p.name for p in islice(dest.iterdir(),len(files)+2)}
    if raw_manifest!=manifest_bytes(expected) or names!={*files,'manifest.json'}:
        raise ValueError('manifest or package contents differ')
    if any(read(n)!=raw for n,raw in files.items()):
        raise ValueError('generated asset differs from expected bytes')
    return {'verified':True,'preset':settings[0],'files':len(files),'authenticity_verified':False}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='operation',required=True)
    sub.add_parser('list')
    b=sub.add_parser('build')
    b.add_argument('preset',choices=sorted(PRESETS))
    b.add_argument('--output',type=Path,required=True)
    b.add_argument('--theme',choices=sorted(THEMES),default='mint')
    b.add_argument('--lang',choices=sorted(TEXT),default='en')
    b.add_argument('--size',type=int,default=1)
    v=sub.add_parser('verify'); v.add_argument('folder',type=Path)
    a=p.parse_args(argv)
    try:
        if a.operation=='list':
            rows,_=workflow_recipe.load()
            result=[dict(id=k,recipe=r,skills=rows[r]['skills'],tools=rows[r]['tools']) for k,r in PRESETS.items()]
        elif a.operation=='build':
            result=build(a.output,a.preset,a.theme,a.lang,a.size)
        else:
            result=verify(a.folder)
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        p.exit(2,'Invalid settings, package or destination. Existing files are not overwritten.\n')
    print(json.dumps(result,ensure_ascii=True,indent=2))
    return 0


if __name__=='__main__':
    sys.exit(main())
