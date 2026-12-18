"""Read-only subset of glTF 2.0 structural checks; no buffers or URIs are opened."""
import argparse
import json
from pathlib import Path


def audit(doc):
    if not isinstance(doc,dict):raise ValueError('glTF must be an object')
    issues=[]
    def issue(where,msg):issues.append({'path':where,'message':msg})
    def arr(key):
        a=doc.get(key,[])
        if not isinstance(a,list) or len(a)>100000:raise ValueError('invalid array: '+key)
        return a
    def idx(n,a):return type(n) is int and 0<=n<len(a)
    def length(n):return type(n) is int and n>=0
    asset=doc.get('asset')
    if not isinstance(asset,dict) or asset.get('version')!='2.0':issue('asset.version','expected glTF 2.0')
    bufs,views,acs,nodes,meshes,materials,scenes=[arr(x) for x in ('buffers','bufferViews','accessors','nodes','meshes','materials','scenes')]
    for i,b in enumerate(bufs):
        if not isinstance(b,dict) or not length(b.get('byteLength')):issue(f'buffers/{i}','invalid byteLength')
    for i,v in enumerate(views):
        if not isinstance(v,dict) or not idx(v.get('buffer'),bufs) or not length(v.get('byteLength')) or not length(v.get('byteOffset',0)):
            issue(f'bufferViews/{i}','invalid buffer reference or bounds');continue
        b=bufs[v['buffer']]
        if isinstance(b,dict) and length(b.get('byteLength')) and v.get('byteOffset',0)+v['byteLength']>b['byteLength']:issue(f'bufferViews/{i}','outside declared buffer')
    types={'SCALAR','VEC2','VEC3','VEC4','MAT2','MAT3','MAT4'}
    for i,a in enumerate(acs):
        if not isinstance(a,dict):issue(f'accessors/{i}','invalid accessor');continue
        if 'bufferView' in a and not idx(a['bufferView'],views):issue(f'accessors/{i}','invalid bufferView')
        if a.get('type') not in types or a.get('componentType') not in (5120,5121,5122,5123,5125,5126) or not length(a.get('count')) or a['count']==0:issue(f'accessors/{i}','invalid type, component type or count')
    for i,n in enumerate(nodes):
        if not isinstance(n,dict):issue(f'nodes/{i}','invalid node');continue
        if 'mesh' in n and not idx(n['mesh'],meshes):issue(f'nodes/{i}','invalid mesh')
        ch=n.get('children',[])
        if not isinstance(ch,list) or any(not idx(x,nodes) or x==i for x in ch):issue(f'nodes/{i}','invalid child reference')
    for i,m in enumerate(meshes):
        ps=m.get('primitives') if isinstance(m,dict) else None
        if not isinstance(ps,list) or not ps:issue(f'meshes/{i}','missing primitives');continue
        for j,p in enumerate(ps):
            w=f'meshes/{i}/primitives/{j}';attrs=p.get('attributes') if isinstance(p,dict) else None
            if not isinstance(attrs,dict) or any(not idx(x,acs) for x in attrs.values()):issue(w,'invalid attributes');continue
            if 'indices' in p and not idx(p['indices'],acs):issue(w,'invalid indices')
            if 'material' in p and not idx(p['material'],materials):issue(w,'invalid material')
    for i,s in enumerate(scenes):
        ns=s.get('nodes',[]) if isinstance(s,dict) else None
        if not isinstance(ns,list) or any(not idx(n,nodes) for n in ns):issue(f'scenes/{i}','invalid root nodes')
    if 'scene' in doc and not idx(doc['scene'],scenes):issue('scene','invalid default scene')
    return {'issues':issues,'counts':{'nodes':len(nodes),'meshes':len(meshes),'materials':len(materials),'accessors':len(acs)},'subset_passed':not issues,'external_resources_read':False,'renderer_tested':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('file',type=Path);a=p.parse_args()
    try:
        if a.file.suffix.lower()!='.gltf' or a.file.stat().st_size>5_000_000:raise ValueError('choose a small JSON .gltf file')
        r=audit(json.loads(a.file.read_text(encoding='utf-8')));print(json.dumps(r,indent=2,ensure_ascii=True));return int(not r['subset_passed'])
    except (OSError,ValueError,TypeError) as e:p.exit(2,f'Error: {e}\n')

if __name__=='__main__':raise SystemExit(main())
