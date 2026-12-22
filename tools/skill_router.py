"""Offline bilingual skill suggestions with explicit evidence and abstention."""
from pathlib import Path
import argparse
import json
import re
import sys
import unicodedata
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[1]
MAX_QUERY = 4000
BROAD = {'code','review','data','model','tool','test','free','research','app','browser','web','site','memory','context','optimize','render','agent','game','проект','код','аудит','данные','модель','инструмент','инструменты','проверка','тест','браузер','приложение','сайт','скорость','качество','контекст','оптимизация','поиск','оценка','доступ','публикация','перенос','сборка','агент','игра'}


def tokens(value: str) -> set[str]:
    return set(re.findall(r'[a-z0-9а-я]+', unicodedata.normalize('NFKC', value).lower().replace('ё','е')))


def legacy_tokens(value):
    return set(re.findall(r'[^\W_]+', unicodedata.normalize('NFKC', value).casefold()))


def legacy_route(query, entries, limit=5):
    """Frozen 0.4.0 algorithm, retained for reproducible comparisons."""
    if not 1 <= limit <= 25:
        raise ValueError('limit must be between 1 and 25')
    query_tokens=legacy_tokens(query); results=[]
    for entry in entries:
        hits=sorted({kw for kw in entry['keywords'] if legacy_tokens(kw) and legacy_tokens(kw)<=query_tokens})
        if hits:
            score=sum(len(legacy_tokens(kw)) for kw in hits)
            if legacy_tokens(entry['name'])<=query_tokens: score+=3
            results.append(dict(name=entry['name'],title=entry['title'],title_ru=entry['title_ru'],score=score,matched=hits))
    return sorted(results,key=lambda x:(-x['score'],x['name']))[:limit]


@lru_cache(maxsize=1)
def load_rules():
    return json.loads((ROOT/'catalog/router-rules.json').read_text(encoding='utf-8'))


def validate_rules(rules, entries):
    if set(rules)!={e['name'] for e in entries}: raise ValueError('rule registry differs from skills')
    for name, patterns in rules.items():
        if not isinstance(patterns,list) or not patterns or len(patterns)!=len(set(patterns)):
            raise ValueError('invalid patterns: '+name)
        for pattern in patterns:
            if not isinstance(pattern,str) or not pattern.strip(): raise ValueError('empty pattern')
            for word in pattern.split():
                if not re.fullmatch(r'[a-z0-9а-яё]+\*?',word) or (word.endswith('*') and len(word)<4):
                    raise ValueError('invalid rule token: '+word)


def matches(pattern, words):
    parts=pattern.replace('ё','е').split()
    return all(any(w.startswith(part[:-1]) for w in words) if part.endswith('*') else part in words for part in parts)


# Only long, reviewed domain words. Do not repair short codes or identifiers.
LEXICON = tuple("""repository repositories readiness dependencies documentation
accessibility performance website browser context tokenization readme hyperflow
репозиторий репозитория репозитории репозиториев зависимости документацию
документации браузер браузера контекста контекст токены токенов релизу готовность
проверь улучшить ускорить проверить нагрузку производительность""".split())


def near(a, b):
    """One insertion, deletion, substitution or neighbouring swap."""
    if abs(len(a)-len(b)) > 1:
        return False
    if len(a) < len(b):
        a,b = b,a
    for i,c in enumerate(b):
        if a[i] == c:
            continue
        if len(a) != len(b):
            return a[i+1:] == b[i:]
        return (a[i+1:] == b[i+1:] or
                (i+1 < len(b) and a[i:i+2] == b[i:i+2][::-1] and a[i+2:] == b[i+2:]))
    return len(a) != len(b)


def repair(words):
    revised, changes = set(), []
    if not 2 <= len(words) <= 48:
        return words, []
    for word in sorted(words):
        if 6 <= len(word) <= 24 and word not in LEXICON:
            options = {c for c in LEXICON if near(word,c)}
            if len(options) == 1:
                word = options.pop()
                changes.append(word)
        revised.add(word)
    return revised, changes


def route(query: str, entries: list[dict], limit: int = 5, rules=None) -> list[dict]:
    """Rank keyword evidence and controlled domain cues; never auto-install a skill."""
    if not 1<=limit<=25: raise ValueError('limit must be between 1 and 25')
    if not isinstance(query,str) or len(query)>MAX_QUERY: raise ValueError('query must be text of at most 4000 characters')
    rules=load_rules() if rules is None else rules
    words=tokens(query)
    result = ranked_words(words, entries, limit, rules)
    if not result or result[0]['score'] < 4:
        revised, changes = repair(words)
        if 0 < len(changes) <= 2:
            second = ranked_words(revised, entries, limit, rules)
            if second and second[0]['score'] >= 4:
                for row in second:
                    row['cues'].extend('≈ '+w for w in changes)
                return second
    return result


def ranked_words(words, entries, limit, rules):
    results=[]
    # Broad single terms are weak evidence. Strong exact keywords and domain rules retain useful specificity.
    broad=BROAD
    for entry in entries:
        exact=sorted({kw for kw in entry['keywords'] if tokens(kw) and tokens(kw)<=words})
        hits=[p for p in rules.get(entry['name'],[]) if matches(p,words)]
        named=tokens(entry['name'])<=words
        if not (exact or hits or named): continue
        # Domain rules use their strongest matching phrase plus small corroboration bonus.
        # Do not let many similar aliases add unlimited points.
        score=sum(1 if kw in broad else (3 if len(tokens(kw))>1 else 2) for kw in exact)
        score=min(score,12)
        if hits: score+=max(4+2*len(p.split()) for p in hits)+min(2,len(hits)-1)
        if named: score+=6
        if score<2: continue
        results.append(dict(name=entry['name'],title=entry['title'],title_ru=entry['title_ru'],score=score,matched=exact,cues=sorted(hits)))
    return sorted(results,key=lambda x:(-x['score'],x['name']))[:limit]


def recommend(query, entries, limit=5, rules=None):
    if not 1<=limit<=25: raise ValueError('limit must be between 1 and 25')
    ranked=route(query,entries,max(2,limit),rules)
    if not ranked: status='no-match'
    elif ranked[0]['score']<4: status='weak'
    elif len(ranked)>1 and ranked[0]['score']-ranked[1]['score']<=2: status='ambiguous'
    else: status='suggested'
    return {'status':status,'ranked':ranked[:limit],'automatic_action':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('query');p.add_argument('--limit',type=int,default=5);p.add_argument('--json',action='store_true');p.add_argument('--legacy',action='store_true');a=p.parse_args()
    try:
        if not 1<=a.limit<=25: raise ValueError('limit must be between 1 and 25')
        entries=json.loads((ROOT/'catalog/skills.json').read_text(encoding='utf-8'))
        if a.legacy: result={'status':'legacy','ranked':legacy_route(a.query,entries,a.limit),'automatic_action':False}
        else: result=recommend(a.query,entries,a.limit)
    except (OSError,ValueError,TypeError,KeyError) as e:
        print(f'Error: {e}',file=sys.stderr);return 2
    if a.json: print(json.dumps(result,ensure_ascii=False,indent=2))
    else:
        print('Status:',result['status'],'(review before use)')
        for item in result['ranked']: print(f"{item['name']} | score={item['score']} | {', '.join(item['matched']+item.get('cues',[]))}")
    return 0

if __name__=='__main__': sys.exit(main())
