"""Validate data-only extension descriptors and explicitly provided local artifacts.

A matching digest is not a signature, safety review, or license verification.
No network access, extraction, import, installation or execution.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

MAX_BYTES = 20_000_000
ID = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*/[a-z0-9]+(?:-[a-z0-9]+)*\Z')
VERSION = re.compile(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-rc\.(0|[1-9][0-9]*))?\Z')
FIELDS = {'schema_version', 'id', 'version', 'kind', 'license', 'source', 'size_bytes', 'sha256'}


def validate_extension(value):
    if not isinstance(value, dict) or set(value) != FIELDS:
        raise ValueError('unexpected or missing extension fields')
    if type(value['schema_version']) is not int or value['schema_version'] != 1:
        raise ValueError('unsupported schema version')
    ident, ver = value['id'], value['version']
    if not isinstance(ident, str) or len(ident) > 129 or not ID.fullmatch(ident) or any(len(x)>64 for x in ident.split('/')):
        raise ValueError('invalid extension id')
    if not isinstance(ver, str) or len(ver) > 64 or not VERSION.fullmatch(ver):
        raise ValueError('invalid version')
    if value['kind'] not in ('skill-pack', 'workflow', 'reference-data'):
        raise ValueError('unsupported extension kind')
    lic = value['license']
    if not isinstance(lic, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.+-]{0,63}', lic):
        raise ValueError('expected one declared SPDX-style license identifier')
    source = value['source']
    if not isinstance(source, str) or len(source)>2048 or any(c.isspace() or ord(c)<33 or c=='\\' for c in source):
        raise ValueError('invalid source URL')
    url = urlsplit(source)
    _ = url.port  # reject malformed ports; reachability is never checked
    if url.scheme != 'https' or not url.hostname or url.username is not None or url.password is not None or url.query or url.fragment:
        raise ValueError('expected HTTPS source URL without credentials, query or fragment')
    if type(value['size_bytes']) is not int or not 1<=value['size_bytes']<=MAX_BYTES:
        raise ValueError('invalid artifact size')
    if not isinstance(value['sha256'], str) or not re.fullmatch(r'[a-f0-9]{64}', value['sha256']):
        raise ValueError('invalid SHA-256')
    return dict(value)


def verify_extension(value, artifact):
    entry = validate_extension(value)
    path = Path(artifact).absolute()
    if path.is_symlink() or any(p.is_symlink() for p in path.parents) or not path.is_file():
        raise ValueError('expected regular file without symbolic links')
    if path.stat().st_size != entry['size_bytes']:
        raise ValueError('artifact size mismatch')
    with path.open('rb') as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) != entry['size_bytes'] or hashlib.sha256(data).hexdigest() != entry['sha256']:
        raise ValueError('artifact SHA-256 mismatch')
    return {'id':entry['id'], 'version':entry['version'], 'integrity_verified':True,
            'bytes':len(data), 'sha256':entry['sha256'], 'publisher_verified':False,
            'license_verified':False, 'runtime_tested':False, 'executed':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path); p.add_argument('--artifact',type=Path)
    a=p.parse_args()
    try:
        if a.manifest.is_symlink() or not a.manifest.is_file() or a.manifest.stat().st_size>32768:
            raise ValueError('invalid manifest file')
        value=json.loads(a.manifest.read_text(encoding='utf-8'))
        result=verify_extension(value,a.artifact) if a.artifact else {'descriptor':validate_extension(value),'integrity_verified':False,'executed':False}
        print(json.dumps(result,ensure_ascii=True,indent=2))
    except (OSError,ValueError,TypeError) as exc:
        p.exit(2, f'Error: {exc}\n')
    return 0

if __name__=='__main__':raise SystemExit(main())
