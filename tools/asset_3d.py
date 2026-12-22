"""Inspect GLB 2.0 files and compact duplicate embedded texture bytes to a new file."""
import argparse
from bisect import bisect_right
import hashlib
import json
from pathlib import Path
import struct
import math
if __package__:
    from .gltf_audit import audit
    from .model_router import _object
else:
    from gltf_audit import audit
    from model_router import _object

LIMIT=64*1024*1024
JSON_CHUNK=0x4E4F534A
BIN_CHUNK=0x004E4942


def check(ok):
    if not ok:
        raise ValueError('unsupported or invalid GLB 2.0 structure')


def chunk(data, kind, pad):
    data+=pad*((-len(data))%4)
    return struct.pack('<II',len(data),kind)+data


def encode(doc, body):
    meta=json.dumps(doc,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
    chunks=chunk(meta,JSON_CHUNK,b' ')
    if body:
        chunks+=chunk(body,BIN_CHUNK,b'\0')
    return struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks


def parse(raw):
    check(20<=len(raw)<=LIMIT and struct.unpack_from('<4sII',raw)==(b'glTF',2,len(raw)))
    pos=12
    parts=[]
    while pos<len(raw):
        check(len(parts)<2 and pos+8<=len(raw))
        size,kind=struct.unpack_from('<II',raw,pos)
        pos+=8
        check(kind==(BIN_CHUNK if parts else JSON_CHUNK) and size>0 and size%4==0 and pos+size<=len(raw))
        if not parts:
            check(size<=5_000_000)
        parts.append(raw[pos:pos+size])
        pos+=size
    doc=json.loads(parts[0].decode('utf-8'),object_pairs_hook=_object)
    check(audit(doc)['subset_passed'])
    buffers=doc.get('buffers',[])
    body=parts[1] if len(parts)==2 else b''
    if body:
        check(len(buffers)==1 and 'uri' not in buffers[0])
        n=buffers[0]['byteLength']
        check(0<n<=len(body)<=n+3 and not any(body[n:]))
        body=body[:n]
    else:
        check(not buffers)
    images=doc.get('images',[])
    views=doc.get('bufferViews',[])
    check(type(images) is list and len(images)<=10000)
    for im in images:
        check(type(im) is dict and ('uri' in im) != ('bufferView' in im))
        if 'bufferView' in im:
            i=im['bufferView']
            check(type(i) is int and 0<=i<len(views) and type(im.get('mimeType')) is str)
    for tex in doc.get('textures',[]):
        check(type(tex) is dict)
        if 'source' in tex:
            check(type(tex['source']) is int and 0<=tex['source']<len(images))
    return doc,body


def safe_tree(value):
    if type(value) is list:
        return all(safe_tree(x) for x in value)
    if type(value) is dict:
        return not set(value).intersection(('extensions','extensionsUsed','extensionsRequired')) and all(safe_tree(x) for x in value.values())
    return type(value) is not float or math.isfinite(value)


def compact(raw):
    doc,body=parse(raw)
    check(safe_tree(doc))
    views=doc.get('bufferViews',[])
    images=doc.get('images',[])
    # External image paths could resolve differently when saving a new file.
    check(all('bufferView' in im or str(im.get('uri','')).startswith('data:') for im in images))
    image_ids={im['bufferView'] for im in images if 'bufferView' in im}
    bounds=sorted((v.get('byteOffset',0),v['byteLength'],i) for i,v in enumerate(views))
    previous=0
    shared={}
    spans=[]
    remap={}
    removed=[0]
    ends=[]
    for start,length,i in bounds:
        # Keep all view indices, geometry and accessor data. Only remove whole,
        # four-byte-aligned ranges of exact duplicate embedded images.
        check(start>=previous and length>0)
        previous=start+length
        if i not in image_ids or start%4:
            continue
        data=body[start:start+length]
        first=shared.setdefault(data,start)
        if first==start:
            continue
        remap[i]=first
        count=length-(length%4)
        if count:
            spans.append((start,start+count))
            removed.append(removed[-1]+count)
            ends.append(start+count)
    pieces=[]
    cursor=0
    for start,end in spans:
        pieces.append(body[cursor:start])
        cursor=end
    pieces.append(body[cursor:])
    packed=b''.join(pieces)
    for start,length,i in bounds:
        v=views[i]
        offset=remap.get(i,start)
        new=offset-removed[bisect_right(ends,offset)]
        if new!=start:
            v['byteOffset']=new
        check(packed[new:new+length]==body[start:start+length])
    if packed:
        doc['buffers'][0]['byteLength']=len(packed)
    output=encode(doc,packed)
    check(parse(output)==(doc,packed))
    if len(output)>=len(raw):
        return raw,0
    return output,len(remap)


def inspect(raw):
    doc,body=parse(raw)
    return dict(audit(doc),images=len(doc.get('images',[])),textures=len(doc.get('textures',[])),
                embedded_bytes=len(body),input_bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path)
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    try:
        check(a.file.suffix.lower()=='.glb' and not a.file.is_symlink() and a.file.is_file() and a.file.stat().st_size<=LIMIT)
        with a.file.open('rb') as f:
            raw=f.read(LIMIT+1)
        result=inspect(raw)
        if a.output:
            check(a.output.suffix.lower()=='.glb')
            data,shared=compact(raw)
            result.update(output_bytes=len(data),bytes_saved=len(raw)-len(data),shared_views=shared,
                          output_sha256=hashlib.sha256(data).hexdigest())
            with a.output.open('xb') as f:
                f.write(data)
        print(json.dumps(result,indent=2))
    except (OSError,ValueError,TypeError,KeyError,RecursionError,OverflowError,struct.error):
        p.exit(2,'Invalid or unsupported GLB, or destination unavailable. Source preserved.\n')


if __name__=='__main__':
    main()
