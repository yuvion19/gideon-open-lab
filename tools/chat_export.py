"""Export selected bundled skills as a portable, size-bounded chat prompt."""
from pathlib import Path
import argparse
import json
import re
import sys

if __package__:
    from .install_pack import load_packs
else:
    from install_pack import load_packs

ROOT = Path(__file__).resolve().parents[1]
NAME = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')
MAX_CHARS = 100_000
DEFAULT_CHARS = 16_000

INTRO = {
    'en': 'Use the selected GIDEON workflows only where relevant. Follow the actual tool permissions, protect private data, and distinguish verified results from proposed steps. Never claim actions or tests that were not performed.',
    'ru': 'Применяй выбранные инструкции GIDEON только по задаче. Соблюдай реальные права доступа, защищай закрытые данные и отличай проверенные результаты от предложений. Не утверждай, что действия или тесты выполнены, если это не так.',
}
TASK = {
    'en': '\n# My task\nGoal:\nAvailable tools and allowed scope:\nConstraints:\nAcceptance checks:\n',
    'ru': '\n# Моя задача\nЦель:\nДоступные инструменты и разрешённые действия:\nОграничения:\nКритерии проверки:\n',
}


def export_prompt(skills=(), pack=None, lang='en', max_chars=DEFAULT_CHARS, root=ROOT):
    """Return text without writing files or reading user projects."""
    if lang not in INTRO or not isinstance(max_chars, int) or not 1 <= max_chars <= MAX_CHARS:
        raise ValueError('invalid language or character budget')
    selected = list(skills)
    if bool(selected) == (pack is not None):
        raise ValueError('select individual skills OR one pack')
    registry = root / 'catalog' / 'skills.json'
    if registry.is_symlink() or registry.parent.is_symlink() or not registry.is_file():
        raise ValueError('invalid skill registry')
    known = {row['name'] for row in json.loads(registry.read_text(encoding='utf-8'))}
    if pack is not None:
        selected = next((p['skills'] for p in load_packs(root) if p['name'] == pack), None)
        if selected is None:
            raise ValueError('unknown pack')
    if any(not isinstance(n, str) or not NAME.fullmatch(n) or len(n) > 64 or n not in known for n in selected):
        raise ValueError('unknown or invalid skill')
    if len(set(selected)) != len(selected):
        raise ValueError('duplicate skill selection')
    output = ['# GIDEON Open Lab', 'Apache-2.0 | https://github.com/yuvion19/gideon-open-lab', INTRO[lang]]
    folder = root / 'skills'
    for name in selected:
        source = folder / name / ('SKILL.ru.md' if lang == 'ru' else 'SKILL.md')
        if any(p.is_symlink() for p in (folder, source.parent, source)) or not source.is_file():
            raise ValueError('missing or unsafe bundled skill')
        if source.stat().st_size > MAX_CHARS * 4:
            raise ValueError('skill exceeds size limit')
        output.extend((f'## {name}', source.read_text(encoding='utf-8').strip()))
    result = '\n\n'.join(output) + '\n' + TASK[lang]
    if len(result) > max_chars:
        raise ValueError(f'character budget exceeded: {len(result)} > {max_chars}; choose fewer skills')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--skill', action='append', default=[])
    group.add_argument('--pack')
    parser.add_argument('--lang', choices=sorted(INTRO), default='en')
    parser.add_argument('--max-chars', type=int, default=DEFAULT_CHARS)
    args = parser.parse_args()
    try:
        result = export_prompt(args.skill, args.pack, args.lang, args.max_chars)
    except (OSError, ValueError, UnicodeError) as exc:
        parser.exit(1, f'Error: {exc}\n')
    # UTF-8 output even when redirected by Windows shells. Diagnostics stay separate.
    sys.stdout.buffer.write(result.encode('utf-8'))
    print(f'{len(result)} characters; not model tokens. Review before sharing.', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
