"""Read-only workflow recipes; external tools are references, never executed."""
import argparse
import json
from pathlib import Path
import re
if __package__:
    from .source_evidence import load as load_sources
else:
    from source_evidence import load as load_sources

ROOT = Path(__file__).resolve().parents[1]
TOKEN = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
APPROVALS = ('external-install', 'network', 'remote-access', 'file-write', 'paid-use', 'publication')


def validate(rows, skills, tools):
    if type(rows) is not list or not 1 <= len(rows) <= 64:
        raise ValueError('invalid recipe registry size')
    seen = set()
    for row in rows:
        if type(row) is not dict or set(row) != {'id', 'skills', 'tools', 'evidence'}:
            raise ValueError('invalid recipe fields')
        i = row['id']
        if type(i) is not str or len(i) > 64 or not TOKEN.fullmatch(i) or i in seen:
            raise ValueError('invalid or duplicate recipe ID')
        seen.add(i)
        for key in ('skills', 'tools', 'evidence'):
            v = row[key]
            if type(v) is not list or not 1 <= len(v) <= 16 or any(type(x) is not str or not x or len(x) > 128 for x in v) or len(set(v)) != len(v):
                raise ValueError('invalid recipe items: ' + key)
        if set(row['skills']) - skills or set(row['tools']) - tools:
            raise ValueError('unknown recipe reference')
        if any(not TOKEN.fullmatch(x) for x in row['evidence']):
            raise ValueError('invalid evidence identifier')


def load(root=ROOT):
    def read(name):
        return json.loads((root / 'catalog' / name).read_text(encoding='utf-8'))
    rows, skills, tools = read('workflow-recipes.json'), read('skills.json'), read('tools.json')
    tools = {x['name']: x for x in tools}
    validate(rows, {s['name'] for s in skills}, set(tools))
    return {r['id']: r for r in rows}, tools


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('id', nargs='?')
    a = parser.parse_args()
    rows, tools = load()
    if a.id is None:
        result = sorted(rows)
    elif a.id in rows:
        row = rows[a.id]
        evidence = load_sources()
        result = dict(row, references=[tools[n] for n in row['tools']], source_evidence=[evidence[n] for n in row['tools'] if n in evidence], mode='preview-only', approval_required=APPROVALS)
    else:
        parser.error('unknown recipe ID')
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
