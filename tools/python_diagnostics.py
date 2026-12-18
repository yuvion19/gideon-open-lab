"""Read one explicit Python file, check syntax and suggest trailing whitespace cleanup."""
import argparse
import ast
import difflib
import json
from pathlib import Path
import tokenize
import io


def diagnose(source):
    if not isinstance(source,str) or len(source)>200_000:raise ValueError('invalid source or size')
    # Only AST parsing; never execute source. Preserve string literals and line endings.
    try: ast.parse(source)
    except SyntaxError as e:return {'syntax_ok':False,'line':e.lineno,'column':e.offset,'message':e.msg,'patch':'','executed':False}
    # Conservative patch: only lines with trailing spaces after a comment token, no multiline strings.
    comments={t.end[0] for t in tokenize.generate_tokens(io.StringIO(source).readline) if t.type==tokenize.COMMENT}
    lines=source.splitlines(keepends=True); new=[]
    for i,line in enumerate(lines,1):
        if i not in comments:new.append(line);continue
        end='\r\n' if line.endswith('\r\n') else '\n' if line.endswith('\n') else '\r' if line.endswith('\r') else ''
        body=line[:-len(end)] if end else line
        new.append(body.rstrip(' \t')+end)
    updated=''.join(new)
    if ast.dump(ast.parse(updated))!=ast.dump(ast.parse(source)):raise ValueError('proposed patch changes syntax tree')
    return {'syntax_ok':True,'patch':''.join(difflib.unified_diff(lines,new,fromfile='before.py',tofile='after.py')),'executed':False,'written':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('file',type=Path);a=p.parse_args()
    try:
        if not a.file.is_file() or a.file.is_symlink() or a.file.stat().st_size>800_000:raise ValueError('choose a small regular file')
        print(json.dumps(diagnose(a.file.read_bytes().decode('utf-8')),ensure_ascii=True,indent=2))
    except (OSError,ValueError,UnicodeError,tokenize.TokenError) as e:p.exit(2,f'Error: {e}\n')

if __name__=='__main__':main()
