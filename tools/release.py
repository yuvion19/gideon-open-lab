"""Build and verify deterministic, allowlisted release archives without extraction."""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import stat
import re
import unicodedata
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'gideon-open-lab/'
MANIFEST = 'MANIFEST.sha256.json'
MAX_FILE = 1_000_000
MAX_TOTAL = 20_000_000
MAX_FILES = 1000
ROOT_FILES = {'VERSION','README.md','README.ru.md','LICENSE','NOTICE','CHANGELOG.md','CONTRIBUTING.md','SECURITY.md','CODE_OF_CONDUCT.md','.gitignore'}
DIR_SUFFIXES = {'.github': {'.yml','.yaml','.md'},'catalog': {'.json','.md'},'docs': {'.html','.md'},'examples': {'.md','.json','.py'},'skills': {'.md'},'tests': {'.py','.mjs'},'tools': {'.py'},'sdk': {'.toml','.txt'}}


def portable_component(part: str) -> bool:
    # Portable ASCII paths avoid ambiguous Windows extraction and Unicode aliases.
    if not re.fullmatch(r'[A-Za-z0-9._-]{1,120}', part) or part.endswith('.'):
        return False
    stem = part.split('.')[0].upper()
    return stem not in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(10)),*(f'LPT{i}' for i in range(10))}


def portable_key(name: str) -> str:
    return unicodedata.normalize('NFKC', name).casefold()


def check_portable_paths(names):
    # Detect case-only collisions at both file and directory level, and file/dir conflicts.
    seen = {}; files = set()
    for name in names:
        parts = name.split('/')
        for i in range(1, len(parts)+1):
            prefix = '/'.join(parts[:i]); key = portable_key(prefix)
            if key in seen and seen[key] != prefix:
                raise ValueError('case-insensitive path collision: '+prefix)
            if i < len(parts) and key in files:
                raise ValueError('file/directory path collision: '+prefix)
            if i == len(parts):
                if key in seen and key not in files:
                    raise ValueError('file/directory path collision: '+prefix)
                files.add(key)
            seen[key] = prefix


def allowed(name: str) -> bool:
    p = PurePosixPath(name)
    if not name or '\\' in name or ':' in name or p.is_absolute() or any(part in ('','.','..') for part in name.split('/')):
        return False
    if len(name)>220 or not all(portable_component(part) for part in p.parts):
        return False
    if len(p.parts) == 1:
        return name in ROOT_FILES or name in {'AGENTS.md','.gitattributes','ROADMAP.md'}
    return p.parts[0] in DIR_SUFFIXES and p.suffix in DIR_SUFFIXES[p.parts[0]] and all(not x.startswith('.') for x in p.parts[1:])


def gather(root: Path) -> dict[str, bytes]:
    from tools.check import check  # available when run as a module or from tests
    from tools.build_site import render
    from tools.control_center import render as render_center
    errors = check(root)
    if not errors and (root/'docs/index.html').read_text(encoding='utf-8') != render(root):
        errors.append('generated site is stale')
    center=root/"docs/control-center.html"
    if not errors and (not center.is_file() or center.read_text(encoding="utf-8") != render_center(root)):
        errors.append("generated control center is stale")
    if errors:
        raise ValueError('release checks failed: ' + '; '.join(errors))
    data = {}
    for path in sorted(root.rglob('*')):
        name = path.relative_to(root).as_posix()
        if name == MANIFEST and path.is_file() and not path.is_symlink():
            continue  # rebuild a fresh manifest when starting from an extracted release
        if any(p in {'.git','__pycache__','.venv','local-skills','build','dist'} for p in path.relative_to(root).parts):
            continue
        if path.is_symlink():
            raise ValueError('symlink not allowed: ' + name)
        if path.is_dir():
            continue
        if not path.is_file() or not allowed(name):
            raise ValueError('unapproved path: ' + name)
        if path.stat().st_size > MAX_FILE:
            raise ValueError('oversize file: ' + name)
        data[name] = path.read_bytes()
    if len(data) > MAX_FILES or sum(map(len, data.values())) > MAX_TOTAL:
        raise ValueError('release exceeds limits')
    check_portable_paths([*data, MANIFEST])
    return data


def manifest(data: dict[str, bytes]) -> bytes:
    return (json.dumps({name: hashlib.sha256(raw).hexdigest() for name, raw in sorted(data.items())},indent=2,sort_keys=True)+'\n').encode('utf-8')


def build(root: Path, dest: Path) -> None:
    if dest.exists() or dest.is_symlink():
        raise FileExistsError('refusing to overwrite an existing archive')
    if dest.absolute().resolve().is_relative_to(root.resolve()):
        raise ValueError('output must be outside source tree')
    data = gather(root)
    data[MANIFEST] = manifest(data)
    # ZIP_STORED avoids compressor-version drift; normalized order and metadata.
    created = False
    try:
        with dest.open('xb') as stream:
            created = True
            with zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_STORED) as z:
                for name, raw in sorted(data.items()):
                    info = zipfile.ZipInfo(PREFIX+name, date_time=(2020,1,1,0,0,0))
                    info.create_system = 3
                    info.external_attr = (stat.S_IFREG | 0o644) << 16
                    z.writestr(info, raw)
        verify(dest)
    except BaseException:
        if created:
            dest.unlink(missing_ok=True)
        raise


def verify(path: Path) -> int:
    data = {}
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        if not infos or len(infos) > MAX_FILES+1 or sum(i.file_size for i in infos)>MAX_TOTAL+MAX_FILE:
            raise ValueError('invalid ZIP size or entry count')
        for info in infos:
            name = info.filename
            if not name.startswith(PREFIX):
                raise ValueError('unexpected archive prefix')
            name = name[len(PREFIX):]
            if name in data or (name != MANIFEST and not allowed(name)) or info.is_dir():
                raise ValueError('invalid or duplicate archive path: '+name)
            mode=stat.S_IFMT(info.external_attr >> 16)
            if mode not in (0, stat.S_IFREG) or info.file_size>MAX_FILE or info.flag_bits & 1:
                raise ValueError('unsafe archive entry: '+name)
            data[name] = z.read(info)
    check_portable_paths(data)
    saved = data.pop(MANIFEST, None)
    if saved is None or saved != manifest(data):
        raise ValueError('missing or mismatched content manifest')
    if not (ROOT_FILES | {'catalog/tools.json','catalog/skills.json','docs/index.html'}) <= data.keys():
        raise ValueError('required files missing from archive')
    return len(data)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='operation',required=True)
    for op in ('build','verify'):
        sub.add_parser(op).add_argument('archive',type=Path)
    args = p.parse_args()
    try:
        if args.operation == 'build':
            build(ROOT,args.archive)
        n=verify(args.archive)
        print(f'PASS: {n} files verified against archive manifest')
        print('SHA-256:',hashlib.sha256(args.archive.read_bytes()).hexdigest())
    except (OSError,ValueError,RuntimeError,zipfile.BadZipFile) as exc:
        print(f'Error: {exc}',file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    # Support both python -m tools.release and python tools/release.py.
    sys.path.insert(0,str(ROOT))
    sys.exit(main())
