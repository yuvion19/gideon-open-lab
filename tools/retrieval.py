"""Bounded offline lexical retrieval for explicitly supplied UTF-8 documents.
No embedding model, network, automatic file discovery, or generation.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys
import unicodedata

ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z')
MAX_TOTAL = 1_000_000
MAX_LINE = 2400


def tokens(text):
    return re.findall(r'[^\W_]+', unicodedata.normalize('NFKC', text).casefold())


def retrieve(documents, query, *, limit=5, budget=16000):
    """Return ranked source excerpts, with line ranges and an exact JSON context budget.

    Source IDs are caller-provided labels, not paths. Line endings are normalized
    for citations; original case and text are preserved. Scores are lexical only.
    """
    if not isinstance(query, str) or not 1 <= len(query) <= 4000:
        raise ValueError('query must contain 1..4000 characters')
    try: query.encode('utf-8', errors='strict')
    except UnicodeError as exc: raise ValueError('invalid query Unicode') from exc
    terms = set(tokens(query))
    if not terms or len(terms) > 128:
        raise ValueError('query must contain 1..128 distinct terms')
    if type(limit) is not int or not 1 <= limit <= 20 or type(budget) is not int or not 2 <= budget <= 100000:
        raise ValueError('invalid result limit or character budget')
    if not isinstance(documents, list) or not 1 <= len(documents) <= 100:
        raise ValueError('provide 1..100 explicit documents')
    seen = set(); chunks = []; total = 0
    for doc in documents:
        if not isinstance(doc, dict) or set(doc) != {'id', 'text'}:
            raise ValueError('document requires exactly id and text')
        name, raw = doc['id'], doc['text']
        if not isinstance(name, str) or not ID.fullmatch(name) or name in seen:
            raise ValueError('invalid or duplicate document ID')
        if not isinstance(raw, str) or not raw.strip() or len(raw) > 100000:
            raise ValueError('document text must contain 1..100000 characters')
        # Reject invalid Unicode and binary-like NUL data before indexing.
        try: raw.encode('utf-8', errors='strict')
        except UnicodeError as exc: raise ValueError('invalid Unicode text') from exc
        if '\x00' in raw: raise ValueError('NUL is not supported in documents')
        seen.add(name); total += len(raw)
        if total > MAX_TOTAL: raise ValueError('total input too large')
        lines = raw.replace('\r\n', '\n').replace('\r', '\n').split('\n')
        start = 0; group = []; length = 0
        def flush(end):
            excerpt = '\n'.join(group)
            if excerpt.strip():
                counts = Counter(tokens(excerpt))
                if counts:
                    if len(chunks) >= 20000: raise ValueError('chunk limit exceeded')
                    chunks.append((name, start + 1, end, excerpt, counts, sum(counts.values())))
        for i, line in enumerate(lines):
            if len(line) > MAX_LINE: raise ValueError('line exceeds 2400 characters; split explicitly before retrieval')
            if group and (len(group) >= 8 or length + 1 + len(line) > MAX_LINE):
                flush(i); start = i; group = []; length = 0
            length += len(line) + bool(group); group.append(line)
        if group: flush(len(lines))
    n = len(chunks)
    if not n:
        return {'hits': [], 'context': '[]', 'characters': 2, 'matched_chunks': 0, 'indexed_chunks': 0, 'omitted': 0, 'status': 'no_match', 'method': 'bm25-lexical', 'model_executed': False, 'network_used': False, 'source_verified': False}
    avg = sum(c[5] for c in chunks) / n
    # Stable sorted terms eliminate hash-order-dependent floating-point addition.
    words = sorted(terms)
    dfs = {t: sum(t in c[4] for c in chunks) for t in words}
    ranked = []
    for name, first, last, excerpt, freq, size in chunks:
        matches = [t for t in words if t in freq]
        if not matches: continue
        score = sum(math.log1p((n-dfs[t]+0.5)/(dfs[t]+0.5)) * (freq[t]*2.2)/(freq[t]+1.2*(0.25+0.75*size/avg)) for t in matches)
        ranked.append({'source_id': name, 'line_start': first, 'line_end': last, 'text': excerpt, 'score': round(score, 9), 'matched_terms': matches})
    ranked.sort(key=lambda hit: (-hit['score'], hit['source_id'], hit['line_start']))
    hits = []
    def serialize(rows): return json.dumps(rows, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    for hit in ranked:
        if len(hits) >= limit: break
        if len(serialize(hits + [hit])) <= budget: hits.append(hit)
    context = serialize(hits)
    return {'hits': hits, 'context': context, 'characters': len(context), 'matched_chunks': len(ranked), 'indexed_chunks': n, 'omitted': len(ranked)-len(hits), 'status': 'ok' if hits else ('budget_exceeded' if ranked else 'no_match'), 'method': 'bm25-lexical', 'model_executed': False, 'network_used': False, 'source_verified': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('documents', type=Path); p.add_argument('query')
    p.add_argument('--limit', type=int, default=5); p.add_argument('--budget', type=int, default=16000)
    a = p.parse_args()
    try:
        with a.documents.open('rb') as f: raw = f.read(6_000_001)
        if len(raw) > 6_000_000: raise ValueError('JSON input too large')
        result = retrieve(json.loads(raw.decode('utf-8')), a.query, limit=a.limit, budget=a.budget)
        sys.stdout.buffer.write((json.dumps(result, ensure_ascii=True, indent=2)+'\n').encode('utf-8'))
    except (OSError, ValueError, UnicodeError, TypeError, RecursionError) as exc: p.exit(2, f'Error: {exc}\n')
    return 0


if __name__ == '__main__': raise SystemExit(main())
