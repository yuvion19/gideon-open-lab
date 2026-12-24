"""Validate pinned public root-license observations without network or execution."""
import json
import re
from datetime import date
from pathlib import Path

FIELDS = {'name','repo','commit','path','spdx','source','license_sha256','git_blob','checked','review'}
ROOT = Path(__file__).resolve().parents[1]
HEX40 = re.compile(r'[0-9a-f]{40}')
HEX64 = re.compile(r'[0-9a-f]{64}')
REPO = re.compile(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+')
PATH = re.compile(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*')


def validate(rows, catalog):
    if type(rows) is not list or not 1 <= len(rows) <= 512:
        raise ValueError('invalid evidence registry size')
    seen = set()
    for r in rows:
        if type(r) is not dict or set(r) != FIELDS or any(type(v) is not str or not 1 <= len(v) <= 512 for v in r.values()):
            raise ValueError('invalid evidence fields')
        n = r['name']
        if n in seen or n not in catalog:
            raise ValueError('unknown or duplicate evidence name')
        seen.add(n)
        if not REPO.fullmatch(r['repo']) or not PATH.fullmatch(r['path']) or any(x in ('.','..') for x in (r['repo']+'/'+r['path']).split('/')):
            raise ValueError('invalid evidence locator')
        if not HEX40.fullmatch(r['commit']) or not HEX40.fullmatch(r['git_blob']) or not HEX64.fullmatch(r['license_sha256']):
            raise ValueError('invalid evidence digest')
        if date.fromisoformat(r['checked']).isoformat() != r['checked']:
            raise ValueError('invalid evidence date')
        url = 'https://github.com/'+r['repo']
        expected = url+'/blob/'+r['commit']+'/'+r['path']
        c = catalog[n]
        if r['source'] != expected or c['url'].casefold() != url.casefold() or c['license_review'] != r['review']:
            raise ValueError('evidence and catalog mismatch')
        if r['review'] == 'source-reviewed':
            if r['spdx'] == 'NOASSERTION' or (c['license_id'],c['license_source'],c['license_checked']) != (r['spdx'],r['source'],r['checked']):
                raise ValueError('invalid reviewed evidence')
        elif r['review'] != 'pending' or r['spdx'] != 'NOASSERTION':
            raise ValueError('invalid pending evidence')


def load(root=ROOT):
    def read(name):
        return json.loads((root/'catalog'/name).read_text(encoding='utf-8'))
    rows = read('upstream-license-evidence.json')
    catalog = {x['name']: x for x in read('tools.json')}
    validate(rows,catalog)
    return {r['name']:r for r in rows}
