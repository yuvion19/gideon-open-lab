"""Validate the public kit; basic pattern screening is not a full secret scan."""
from pathlib import Path
import json
from datetime import date
import re
import sys
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
NAME = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')
SKIP = {'.git','__pycache__','.venv','local-skills','build','dist'}
SECRET_PATTERNS = [re.compile('-----BEGIN ' + r'(?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----'),
                   re.compile(r'\bgh[pousr]_' + r'[A-Za-z0-9]{30,}\b'),
                   re.compile(r'\bgithub_pat_' + r'[A-Za-z0-9_]{40,}\b'),
                   re.compile(r'\b(?:AKIA|ASIA)' + r'[A-Z0-9]{16}\b'),
                   re.compile(r'\bsk-' + r'[A-Za-z0-9_-]{30,}\b')]


def read_json(path: Path):
    if path.is_symlink():
        raise ValueError('symlink not allowed')
    return json.loads(path.read_text(encoding='utf-8'))


def safe_url(value):
    if not isinstance(value,str) or any(c.isspace() or ord(c)<33 or c=='\\' for c in value):
        return False
    try:
        p = urlparse(value)
        return p.scheme == 'https' and bool(p.hostname) and p.username is None and p.password is None
    except ValueError:
        return False


def check(root: Path) -> list[str]:
    errors = []
    for required in ('VERSION','README.md','README.ru.md','LICENSE','NOTICE','SECURITY.md','CONTRIBUTING.md','catalog/tools.json','catalog/skills.json','docs/index.html'):
        f=root/required
        if not f.is_file() or f.is_symlink():
            errors.append('missing or invalid '+required)
    skill_root = root / 'skills'
    dirs = sorted(skill_root.iterdir()) if skill_root.is_dir() and not skill_root.is_symlink() else []
    if not dirs:
        errors.append('no skills')
    names=set()
    for directory in dirs:
        f = directory / 'SKILL.md'
        if not directory.is_dir() or directory.is_symlink() or not f.is_file() or f.is_symlink():
            errors.append(f'invalid skill directory {directory.name}'); continue
        try:
            content=f.read_text(encoding='utf-8')
            lines=content.splitlines()
            if not lines or lines[0]!='---':
                raise ValueError('missing frontmatter')
            end=lines.index('---',1)
            fields={}
            # Intentional subset: this kit uses simple scalar frontmatter only.
            for line in lines[1:end]:
                key,sep,value=line.partition(': ')
                if not sep or key not in ('name','description','license') or key in fields:
                    raise ValueError('unexpected or duplicate metadata field')
                fields[key]=value.strip().strip('"')
            name,desc=fields.get('name',''),fields.get('description','')
            if name!=directory.name or len(name)>64 or not NAME.fullmatch(name):
                raise ValueError('invalid name')
            if not 1<=len(desc)<=1024 or fields.get('license')!='Apache-2.0':
                raise ValueError('invalid description or license')
            if len('\n'.join(lines[end+1:]).strip())<80 or len(lines)>500:
                raise ValueError('invalid instruction length')
            ru=directory/'SKILL.ru.md'
            if not ru.is_file() or ru.is_symlink():
                raise ValueError('missing or unsafe Russian skill')
            rl=ru.read_text(encoding='utf-8').splitlines()
            if not rl or rl[0]!='---': raise ValueError('invalid Russian frontmatter')
            rend=rl.index('---',1)
            if len(rl[1:rend])!=3 or f'name: {name}' not in rl[1:rend] or 'license: Apache-2.0' not in rl[1:rend]:
                raise ValueError('invalid Russian metadata')
            d=[x for x in rl[1:rend] if x.startswith('description: ')]
            if len(d)!=1 or not 1<=len(d[0].removeprefix('description: ').strip('"'))<=1024:
                raise ValueError('invalid Russian description')
            if len(rl)>500 or len(re.findall(r'[А-Яа-яЁё]', '\n'.join(rl[rend+1:])))<80:
                raise ValueError('incomplete Russian skill')
            names.add(name)
        except (OSError,UnicodeError,ValueError) as e:
            errors.append(f'invalid skill {directory.name}: {e}')
    try:
        entries=read_json(root/'catalog/tools.json')
        if not isinstance(entries,list) or not entries:
            raise ValueError('catalog must be a nonempty array')
        seen=set()
        for entry in entries:
            if not isinstance(entry,dict):
                errors.append('invalid catalog row'); continue
            n=entry.get('name')
            if not isinstance(n,str) or not n.strip():
                errors.append('invalid catalog name'); continue
            if n.casefold() in seen or not safe_url(entry.get('url')):
                errors.append('invalid or duplicate catalog entry: '+n)
            seen.add(n.casefold())
            if not isinstance(entry.get('category'),str) or not entry['category'].strip():
                errors.append('invalid catalog category: '+n)
            if entry.get('status')!='catalog-only' or entry.get('runtime_test')!='not-run':
                errors.append('unexpected unverified status: '+n)
            review=entry.get('license_review')
            fields=('license_id','license_source','license_checked','license_scope')
            if review=='source-reviewed':
                if any(not isinstance(entry.get(k),str) or not entry[k].strip() for k in fields) or not safe_url(entry.get('license_source')):
                    errors.append('missing license evidence: '+n)
                else:
                    try:
                        if date.fromisoformat(entry['license_checked']).isoformat()!=entry['license_checked']:
                            raise ValueError('date format')
                    except ValueError:
                        errors.append('invalid license review date: '+n)
            elif review!='pending' or any(k in entry for k in fields):
                errors.append('unexpected license status: '+n)
    except (OSError,ValueError,TypeError) as e:
        errors.append('catalog: '+str(e))
    try:
        entries=read_json(root/'catalog/skills.json')
        if not isinstance(entries,list) or not entries:
            raise ValueError('registry must be a nonempty array')
        seen=set()
        for e in entries:
            if not isinstance(e,dict) or any(not isinstance(e.get(k),str) or not e[k].strip() for k in ('name','title','title_ru','summary_ru','category')):
                errors.append('invalid registry row'); continue
            n=e['name']
            if n in seen:
                errors.append('duplicate registry skill: '+n)
            seen.add(n)
            keywords=e.get('keywords')
            if not isinstance(keywords,list) or not keywords or any(not isinstance(k,str) or not k.strip() for k in keywords):
                errors.append('invalid keywords: '+n)
        if seen!=names:
            errors.append('registry and skill directories differ')
    except (OSError,ValueError,TypeError) as e:
        errors.append('registry: '+str(e))
    try:
        if __package__:
            from .skill_router import validate_rules
        else:
            from skill_router import validate_rules
        validate_rules(read_json(root/'catalog/router-rules.json'),read_json(root/'catalog/skills.json'))
    except (OSError,ValueError,TypeError,KeyError) as e:
        errors.append('router rules: '+str(e))
    try:
        if __package__:
            from .install_pack import validate_packs
        else:
            from install_pack import validate_packs
        validate_packs(read_json(root/'catalog/packs.json'),names)
    except (OSError,ValueError,TypeError,KeyError) as e:
        errors.append('packs: '+str(e))
    try:
        if __package__:
            from .workflow_recipe import load as load_recipes
        else:
            from workflow_recipe import load as load_recipes
        load_recipes(root)
    except (OSError,ValueError,TypeError,KeyError) as e:
        errors.append('workflow recipes: '+str(e))
    try:
        if __package__:
            from .source_evidence import load as load_sources
        else:
            from source_evidence import load as load_sources
        load_sources(root)
    except (OSError,ValueError,TypeError,KeyError) as e:
        errors.append('upstream source evidence: '+str(e))
    for f in root.rglob('*'):
        rel=f.relative_to(root)
        if any(p in SKIP for p in rel.parts):
            continue
        if f.is_symlink():
            errors.append('symlink: '+str(rel)); continue
        if not f.is_file():
            continue
        filename=f.name.lower()
        if filename=='.env' or (filename.startswith('.env.') and filename!='.env.example') or f.suffix.lower() in ('.key','.pem','.p12','.pfx'):
            errors.append('sensitive filename: '+str(rel))
        if f.stat().st_size>1_000_000:
            errors.append('oversized file needs review: '+str(rel)); continue
        try:
            content=f.read_text(encoding='utf-8')
        except (OSError,UnicodeError):
            errors.append('unreadable or binary file needs review: '+str(rel)); continue
        if any(p.search(content) for p in SECRET_PATTERNS):
            errors.append('possible secret: '+str(rel))
    return errors


def main():
    errors=check(ROOT)
    print('\n'.join(errors) if errors else 'PASS: repository structure, registry, catalog and basic secret patterns')
    return int(bool(errors))


if __name__=='__main__':
    sys.exit(main())
