"""Offline MCP inventory, descriptor drift and explicit review pins."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
if __package__:
    from .mcp_local import _decode
    from .mcp_schemas import TOOLS
else:
    from mcp_local import _decode
    from mcp_schemas import TOOLS

MAX_BYTES = 1_000_000
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}')
SHA = re.compile(r'[0-9a-f]{64}')
HINTS = ('readOnlyHint','destructiveHint','idempotentHint','openWorldHint')


def fingerprint(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=True,
                     separators=(',', ':'), allow_nan=False).encode('ascii')
    return hashlib.sha256(raw).hexdigest()


def read(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError('regular input file required')
    with path.open('rb') as f:
        raw = f.read(MAX_BYTES+1)
    if len(raw) > MAX_BYTES:
        raise ValueError('input too large')
    return _decode(raw)


def inventory(server, result):
    if type(server) is not str or not NAME.fullmatch(server):
        raise ValueError('invalid server alias')
    if type(result) is not dict or set(result)-{'tools','nextCursor','_meta'} or 'tools' not in result:
        raise ValueError('expected tools/list result object')
    if 'nextCursor' in result:
        raise ValueError('incomplete or paginated result: collect a complete inventory first')
    tools = result['tools']
    if type(tools) is not list or len(tools)>256:
        raise ValueError('invalid tool count')
    rows = {}
    for tool in tools:
        if type(tool) is not dict:
            raise ValueError('invalid descriptor')
        name = tool.get('name')
        schema = tool.get('inputSchema')
        if type(name) is not str or not NAME.fullmatch(name) or name in rows:
            raise ValueError('invalid or duplicate tool name')
        if type(schema) is not dict or schema.get('type')!='object':
            raise ValueError('invalid input schema')
        hints = tool.get('annotations',{})
        if type(hints) is not dict or any(k in hints and type(hints[k]) is not bool for k in HINTS):
            raise ValueError('invalid tool annotations')
        h = {k:hints.get(k) for k in HINTS}
        rows[name] = dict(name=name,descriptor_sha256=fingerprint(tool),input_sha256=fingerprint(schema),hints=h)
    return dict(schema_version=1,server=server,tools=[rows[n] for n in sorted(rows)])


def compare(server, before, after):
    a = {x['name']: x for x in inventory(server,before)['tools']}
    b = {x['name']: x for x in inventory(server,after)['tools']}
    shared = sorted(a.keys() & b.keys())
    changed = [dict(name=n,input_changed=a[n]['input_sha256']!=b[n]['input_sha256'],
                    hints_changed=a[n]['hints']!=b[n]['hints'])
               for n in shared if a[n]['descriptor_sha256']!=b[n]['descriptor_sha256']]
    return dict(server=server,added=sorted(b.keys()-a.keys()),
                removed=sorted(a.keys()-b.keys()),changed=changed,
                unchanged=[n for n in shared if a[n]==b[n]])


def review(server, result, policy):
    rows = inventory(server,result)['tools']
    if (type(policy) is not dict or set(policy)!={'schema_version','server','pins'}
            or type(policy['schema_version']) is not int or policy['schema_version']!=1
            or policy['server']!=server or type(policy['pins']) is not list
            or len(policy['pins'])>256):
        raise ValueError('invalid review policy')
    pins = {}
    for p in policy['pins']:
        if (type(p) is not dict or set(p)!={'name','descriptor_sha256'}
                or type(p['name']) is not str or not NAME.fullmatch(p['name'])
                or p['name'] in pins or type(p['descriptor_sha256']) is not str
                or not SHA.fullmatch(p['descriptor_sha256'])):
            raise ValueError('invalid or duplicate review pin')
        pins[p['name']] = p['descriptor_sha256']
    checks = []
    for r in rows:
        n,h = r['name'],r['hints']
        if n not in pins:
            state = 'unreviewed'
        elif pins[n]!=r['descriptor_sha256']:
            state = 'descriptor-changed'
        elif not (h['readOnlyHint'] is True and h['destructiveHint'] is False
                  and h['openWorldHint'] is False):
            state = 'effects-require-review'
        else:
            state = 'pin-matches'
        checks.append(dict(name=n,status=state))
    missing = sorted(pins.keys()-{r['name'] for r in rows})
    return dict(server=server,mode='offline-review-only',checks=checks,
                missing_pins=missing,all_pins_match=bool(checks) and not missing and all(
                    c['status']=='pin-matches' for c in checks))


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--server',required=True)
    s=p.add_subparsers(dest='operation',required=True)
    inv=s.add_parser('inventory')
    group=inv.add_mutually_exclusive_group(required=True)
    group.add_argument('--builtin',action='store_true')
    group.add_argument('--file',type=Path)
    cmp=s.add_parser('compare')
    cmp.add_argument('before',type=Path)
    cmp.add_argument('after',type=Path)
    rev=s.add_parser('review')
    rev.add_argument('file',type=Path)
    rev.add_argument('policy',type=Path)
    a=p.parse_args(argv)
    try:
        if a.operation=='inventory':
            result=inventory(a.server,{'tools':TOOLS} if a.builtin else read(a.file))
            result['source']='bundled-descriptors' if a.builtin else 'supplied-result'
        elif a.operation=='compare':
            result=compare(a.server,read(a.before),read(a.after))
        else:
            result=review(a.server,read(a.file),read(a.policy))
    except (OSError,ValueError,TypeError,RecursionError):
        print('Invalid MCP inventory input; review file format and limits.',file=sys.stderr)
        return 2
    print(json.dumps(result,ensure_ascii=True,indent=2))
    return 0 if a.operation!='review' or result['all_pins_match'] else 1


if __name__=='__main__':
    sys.exit(main())
