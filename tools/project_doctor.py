"""Read-only local project checks. Report relative paths and counts, never source by default."""
import argparse
from pathlib import Path
import json
import re
import tokenize
if __package__:
    from .asset_3d import inspect
    from .gltf_audit import audit
    from .python_diagnostics import diagnose
    from .model_router import _object
else:
    from asset_3d import inspect
    from gltf_audit import audit
    from python_diagnostics import diagnose
    from model_router import _object

LIMIT=2000
SUFFIX={'.py','.json','.md','.gltf','.glb'}
SKIP={'node_modules','build','dist','__pycache__','venv','local-skills','vendor'}


def visit(root):
    count=0
    todo=[root]
    while todo:
        folder=todo.pop()
        for file in folder.iterdir():
            count+=1
            if count>LIMIT:
                raise ValueError('project entry limit exceeded')
            if file.is_symlink() or file.name.startswith('.') or file.name in SKIP or getattr(file,'is_junction',lambda:False)():
                continue
            if file.is_dir():
                todo.append(file)
            elif file.is_file() and file.suffix.lower() in SUFFIX:
                yield file


def examine(root,patches=False):
    root=Path(root).absolute()
    if not root.is_dir() or root.is_symlink():
        raise ValueError('invalid root')
    files=sorted(visit(root))
    stats,issues,previews={},[],[]
    consumed=0
    for path in files:
        key=path.relative_to(root).as_posix()
        suffix=path.suffix.lower()
        cap={'.glb':64*1024*1024,'.py':200_000}.get(suffix,1_000_000)
        def issue(kind,line=None):
            issues.append({'file':key,'issue':kind,'line':line})
        if path.stat().st_size>cap or consumed+path.stat().st_size>96*1024*1024:
            issue('skipped_size_limit')
            continue
        try:
            with path.open('rb') as f:
                raw=f.read(cap+1)
            consumed+=len(raw)
            if len(raw)>cap:
                issue('skipped_size_limit')
                continue
            stats[suffix]=stats.get(suffix,0)+1
            if suffix=='.glb':
                inspect(raw)
                continue
            text=raw.decode('utf-8-sig')
            if suffix=='.py':
                result=diagnose(text)
                if not result['syntax_ok']:
                    issue('python_syntax',result['line'])
                elif result['patch']:
                    issue('comment_whitespace')
                    if patches and len(previews)<16 and len(result['patch'])<=32000:
                        previews.append({'file':key,'preview':result['patch']})
            elif suffix in ('.json','.gltf'):
                doc=json.loads(text,object_pairs_hook=_object,parse_constant=reject)
                if suffix=='.gltf' and not audit(doc)['subset_passed']:
                    issue('gltf_structure')
            else:
                for link in re.findall(r'\]\(([^ )\n]{1,512})\)',text)[:256]:
                    target=link.split('#')[0].split('?')[0]
                    if not target or ':' in target or target.startswith(('/','\\')):
                        continue
                    dest=path.parent/target
                    if not dest.resolve().is_relative_to(root) or not dest.exists():
                        issue('local_link_needs_review')
                        break
        except json.JSONDecodeError as err:
            issue('invalid_json',err.lineno)
        except (ValueError,OSError,RecursionError,TypeError,KeyError,OverflowError,RuntimeError,tokenize.TokenError):
            issue('invalid_or_unsupported')
    if not files:
        issues.append({'file':'.','issue':'no_supported_files','line':None})
    return {'counts':stats,'issues':issues,'passed':not issues,'patches':previews,
            'source_executed':False,'files_changed':False,'bytes_read':consumed}


def reject(_):
    raise ValueError('nonfinite JSON value')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--patches',action='store_true',help='show local diff excerpts that may contain private source')
    a=p.parse_args()
    try:
        result=examine(a.directory,a.patches)
        print(json.dumps(result,indent=2))
        return int(not result['passed'])
    except (OSError,ValueError):
        p.exit(2,'Unreadable or oversized project. Select a smaller directory.\n')


if __name__=='__main__':
    raise SystemExit(main())
