"""Copy one bundled skill, dry-run by default; refuses existing destination."""
from pathlib import Path
import argparse, re, shutil, sys
ROOT = Path(__file__).resolve().parents[1]
# macOS exposes two standard system directories through root-owned aliases.
# Only rewrite these exact, direct links; never resolve arbitrary target symlinks.
DARWIN_PATH_ALIASES = {Path('/var'): Path('/private/var'), Path('/tmp'): Path('/private/tmp')}


def checked_target(path: Path) -> Path:
    target = Path(path).expanduser().absolute()
    if sys.platform == 'darwin':
        for alias, canonical in DARWIN_PATH_ALIASES.items():
            if target == alias or alias in target.parents:
                if alias.is_symlink() and alias.parent / alias.readlink() == canonical:
                    target = canonical / target.relative_to(alias)
                break
    if any(p.is_symlink() or (p.exists() and not p.is_dir()) for p in (target, *target.parents)):
        raise ValueError('invalid target ancestor')
    return target

def install(name: str, target: Path, apply: bool=False, root: Path=ROOT, lang: str="en") -> Path:
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',name) or len(name)>64: raise ValueError('invalid skill name')
    if lang not in ('en','ru'): raise ValueError('unsupported language')
    source=root/'skills'/name
    if (root/'skills').is_symlink() or source.is_symlink() or not (source/'SKILL.md').is_file(): raise ValueError('unknown skill')
    if lang=='ru' and not (source/'SKILL.ru.md').is_file(): raise ValueError('missing Russian translation')
    if any(p.is_symlink() for p in source.rglob('*')): raise ValueError('skill contains a symlink')
    target=checked_target(target)
    dest=target/name
    if dest.exists() or dest.is_symlink() or (target.is_dir() and any(p.name.casefold()==name.casefold() for p in target.iterdir())): raise FileExistsError('destination already exists; refusing overwrite')
    for filename in ('LICENSE','NOTICE'):
        license_file=root/filename
        if not license_file.is_file() or license_file.is_symlink(): raise ValueError('missing or unsafe license file')
        if (source/filename).exists(): raise ValueError('unexpected license file in skill source')
    if apply:
        target.mkdir(parents=True,exist_ok=True)
        # Exclusive directory creation prevents overwriting an existing installation.
        dest.mkdir(exist_ok=False)
        try:
            shutil.copyfile(source/('SKILL.ru.md' if lang=='ru' else 'SKILL.md'),dest/'SKILL.md')
            for filename in ('LICENSE','NOTICE'):
                shutil.copyfile(root/filename,dest/filename)
        except OSError:
            # Keep incomplete output for inspection rather than deleting user data.
            raise
    return dest

PROFILES = {'codex': Path('.agents/skills'), 'claude-code': Path('.claude/skills')}

def project_target(client: str, project: Path) -> Path:
    if client not in PROFILES: raise ValueError('unknown client')
    project=checked_target(project)
    if not project.is_dir():
        raise ValueError('project must be an existing non-symlink directory')
    return project / PROFILES[client]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('name'); group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--target',type=Path);group.add_argument('--client',choices=sorted(PROFILES))
    p.add_argument('--project',type=Path);p.add_argument('--lang',choices=['en','ru'],default='en');p.add_argument('--apply',action='store_true'); a=p.parse_args()
    if bool(a.client)!=bool(a.project): p.error('--client and --project must be used together')
    try:
        target=project_target(a.client,a.project) if a.client else a.target
        dest=install(a.name,target,a.apply,lang=a.lang)
    except (ValueError,OSError) as exc: p.exit(1,f'Error: {exc}\n')
    print(('Installed: ' if a.apply else 'Dry run; would install: ')+str(dest)); return 0
if __name__=='__main__': sys.exit(main())
