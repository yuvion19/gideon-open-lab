"""Move one explicit project between local SQLite databases via a private snapshot."""
import argparse
from contextlib import closing
from datetime import datetime
import json
import os
from pathlib import Path
import sqlite3

if __package__:
    from .local_memory import Memory, valid_name
    from .benchmark_suite import load, MAX_FILE
else:
    from local_memory import Memory, valid_name
    from benchmark_suite import load, MAX_FILE

MAX_ROWS = 1000


def validate(data, project):
    if type(data) is not dict or set(data)!={'version','project','notes'} or data['project']!=valid_name(project):
        raise ValueError('project mismatch')
    rows=data['notes']
    if type(data['version']) is not int or data['version']!=1 or type(rows) is not list or len(rows)>MAX_ROWS:
        raise ValueError('invalid snapshot')
    seen=set()
    for row in rows:
        if type(row) is not dict or set(row)!={'id','text','source','created_at'}:
            raise ValueError('invalid note')
        for k,size in [('source',1000),('text',16000),('created_at',64)]:
            v=row[k]
            if type(v) is not str or not v.strip() or len(v)>size:
                raise ValueError('invalid field')
            v.encode('utf-8')
        if datetime.fromisoformat(row['created_at']).tzinfo is None:
            raise ValueError('timezone required')
        if valid_name(row['id']) in seen:
            raise ValueError('duplicate note')
        seen.add(row['id'])
    return rows


def export_notes(database,project,target):
    db=Memory(database)
    valid_name(project)
    if not db.path.is_file():
        raise ValueError('missing source DB')
    with closing(sqlite3.connect(db.path.as_uri()+'?mode=ro',uri=True)) as conn:
        conn.row_factory=sqlite3.Row
        rows=[dict(r) for r in conn.execute(
            'SELECT id,text,source,created_at FROM notes WHERE project=? ORDER BY id LIMIT ?',
            (project,MAX_ROWS+1))]
    data={'version':1,'project':project,'notes':rows}
    validate(data,project)
    raw=(json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode()
    if len(raw)>MAX_FILE:
        raise ValueError('snapshot too large')
    path=Memory(target).path
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_BINARY',0),0o600)
    with os.fdopen(fd,'wb') as stream:
        stream.write(raw)
    return {'exported':len(rows),'plaintext':True}


def import_notes(database,project,source,apply=False):
    db=Memory(database)
    rows=validate(load(source),project)
    if not apply:
        return {'validated':len(rows),'applied':False,'conflicts_checked':False}
    with closing(db.connect()) as conn, conn:
        conn.executemany('INSERT INTO notes(project,id,text,source,created_at) VALUES(?,?,?,?,?)',
                         [(project,r['id'],r['text'],r['source'],r['created_at']) for r in rows])
    return {'imported':len(rows),'applied':True}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['export','import'])
    p.add_argument('snapshot',type=Path)
    p.add_argument('--db',type=Path,required=True)
    p.add_argument('--project',required=True)
    p.add_argument('--apply',action='store_true')
    a=p.parse_args()
    try:
        if a.mode=='export':
            if a.apply:
                p.error('export takes a new filename only')
            result=export_notes(a.db,a.project,a.snapshot)
        else:
            result=import_notes(a.db,a.project,a.snapshot,a.apply)
        print(json.dumps(result))
    except (ValueError,OSError,sqlite3.Error,RecursionError,TypeError):
        p.exit(2,'Invalid snapshot, storage problem or duplicate note. No existing note replaced.\n')


if __name__=='__main__':
    main()
