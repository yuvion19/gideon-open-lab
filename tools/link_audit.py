"""Offline HTML link/anchor checker for a local static site (no URL fetching)."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit, unquote

MAX_HTML = 1_000_000
MAX_PAGES = 1000


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set(); self.duplicates = set(); self.links = []; self.has_base = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for anchor in {a.get('id'), a.get('name') if tag == 'a' else None} - {None, ''}:
            if anchor in self.ids:
                self.duplicates.add(anchor)
            self.ids.add(anchor)
        if tag == 'base' and 'href' in a:
            self.has_base = True
        if tag in ('a', 'area', 'link') and a.get('href'):
            self.links.append(a['href'])
        if tag in ('img', 'script', 'iframe', 'source', 'audio', 'video') and a.get('src'):
            self.links.append(a['src'])


def audit(root: Path) -> dict:
    if root.is_symlink() or not root.is_dir():
        raise ValueError('expected local site directory')
    root = root.resolve()
    pages = {}; issues = []; external = 0; checked = 0; skipped = 0
    def rel(p): return p.relative_to(root).as_posix()
    def issue(p, kind): issues.append({'file': rel(p), 'kind': kind})
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            issue(path, 'symlink-not-followed'); continue
        if not path.is_file() or path.suffix.lower() not in ('.html', '.htm'):
            continue
        if len(pages) >= MAX_PAGES: raise ValueError('page limit exceeded')
        with path.open('rb') as stream: raw = stream.read(MAX_HTML + 1)
        if len(raw) > MAX_HTML: raise ValueError('HTML size limit exceeded')
        parsed = Page(); parsed.feed(raw.decode('utf-8-sig')); parsed.close(); pages[path] = parsed
        for _ in parsed.duplicates: issue(path, 'duplicate-anchor')
        if parsed.has_base: issue(path, 'base-href-unsupported')
    for path, page in pages.items():
        if page.has_base: continue
        for href in page.links:
            try:
                u = urlsplit(href)
                if u.scheme or u.netloc:
                    if u.scheme in ('http', 'https') or u.netloc: external += 1
                    else: skipped += 1
                    continue
                if '\\' in href or '\x00' in unquote(href): issue(path, 'unsafe-link'); continue
                decoded = unquote(u.path)
                if '\\' in decoded: issue(path, 'unsafe-link'); continue
                candidate = (root / decoded.lstrip('/')) if decoded.startswith('/') else (path.parent / decoded if decoded else path)
                target = candidate.resolve()
                if not target.is_relative_to(root): issue(path, 'outside-root'); continue
                # Reject symlinks even when their target stays inside the root.
                cur = candidate.absolute()
                if any(p.is_symlink() for p in (cur, *cur.parents) if p.is_relative_to(root)):
                    issue(path, 'symlink-target'); continue
                if target.is_dir(): target = target / 'index.html'
                checked += 1
                if not target.is_file() or target.is_symlink(): issue(path, 'missing-target'); continue
                if u.fragment and target in pages and unquote(u.fragment) not in pages[target].ids:
                    issue(path, 'missing-anchor')
            except (ValueError, OSError, RuntimeError): issue(path, 'invalid-link')
    return {'html_pages': len(pages), 'local_links_checked': checked, 'external_links_not_fetched': external,
            'other_schemes_skipped': skipped, 'issues': issues, 'pass': bool(pages) and not issues}


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('root', type=Path); a = p.parse_args()
    try: result = audit(a.root)
    except (OSError, ValueError, UnicodeError) as e:
        print('ERROR: invalid site or input limit exceeded', file=sys.stderr); return 2
    print(json.dumps(result, indent=2)); return 0 if result['pass'] else 1

if __name__ == '__main__': sys.exit(main())
