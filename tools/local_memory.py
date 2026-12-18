"""Explicit project-scoped SQLite notes. No automatic ingestion, network or encryption."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3

NAME=re.compile(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}\Z')


def valid_name(s):
    if not isinstance(s,str) or not NAME.fullmatch(s): raise ValueError('invalid project or note id')
    return s


class Memory:
    def __init__(self,path):
        p=Path(path).absolute()
        if not p.parent.is_dir() or any(q.is_symlink() for q in (p,*p.parents)) or (p.exists() and not p.is_file()): raise ValueError('choose an existing real directory and regular DB path')
        self.path=p

    def connect(self):
        db=sqlite3.connect(self.path,timeout=5)
        db.execute('CREATE TABLE IF NOT EXISTS notes(project TEXT NOT NULL, id TEXT NOT NULL, text TEXT NOT NULL, source TEXT NOT NULL, created_at TEXT NOT NULL, PRIMARY KEY(project,id))')
        return db

    def add(self,project,n,text,source):
        valid_name(project);valid_name(n)
        if not isinstance(text,str) or not text.strip() or len(text)>16000 or not isinstance(source,str) or not source.strip() or len(source)>1000: raise ValueError('invalid note or source')
        with closing(self.connect()) as db,db:
            db.execute('INSERT INTO notes VALUES(?,?,?,?,?)',(project,n,text,source,datetime.now(timezone.utc).isoformat()))

    def search(self,project,query='',limit=20):
        valid_name(project)
        if not isinstance(query,str) or len(query)>500 or type(limit) is not int or not 1<=limit<=100: raise ValueError('invalid query or limit')
        # Escape LIKE metacharacters, parameterize all values, no cross-project retrieval.
        q=query.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')
        with closing(self.connect()) as db:
            rows=db.execute("SELECT id,text,source,created_at FROM notes WHERE project=? AND text LIKE ? ESCAPE '\\' ORDER BY created_at DESC,id LIMIT ?",(project,'%'+q+'%',limit)).fetchall()
        return [dict(zip(('id','text','source','created_at'),r)) for r in rows]

    def delete(self,project,n):
        valid_name(project);valid_name(n)
        with closing(self.connect()) as db,db:
            return db.execute('DELETE FROM notes WHERE project=? AND id=?',(project,n)).rowcount==1


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',type=Path,required=True);p.add_argument('--project',required=True)
    sub=p.add_subparsers(dest='cmd',required=True);a=sub.add_parser('add');a.add_argument('id');a.add_argument('text');a.add_argument('--source',required=True);s=sub.add_parser('search');s.add_argument('query',nargs='?',default='');s.add_argument('--limit',type=int,default=20);d=sub.add_parser('delete');d.add_argument('id');d.add_argument('--confirm',action='store_true');a=p.parse_args()
    try:
        m=Memory(a.db)
        if a.cmd=='add':m.add(a.project,a.id,a.text,a.source);result={'added':True}
        elif a.cmd=='search':result=m.search(a.project,a.query,a.limit)
        elif a.confirm:result={'deleted':m.delete(a.project,a.id),'secure_erase':False}
        else:raise ValueError('delete requires --confirm')
        print(json.dumps(result,ensure_ascii=True,indent=2))
    except (OSError,ValueError,sqlite3.Error) as e:p.exit(2,f'Error: {e}\n')

if __name__=='__main__':main()
