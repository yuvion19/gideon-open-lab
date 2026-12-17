"""Count characters and UTF-8 bytes; does not estimate model-specific tokens."""
from pathlib import Path
import argparse, sys

def measure(paths: list[Path]) -> tuple[int,int]:
    chars=bytes_=0
    for p in paths:
        raw=p.read_bytes(); chars+=len(raw.decode('utf-8')); bytes_+=len(raw)
    return chars,bytes_

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('files',type=Path,nargs='+'); p.add_argument('--max-chars',type=int); a=p.parse_args()
    if a.max_chars is not None and a.max_chars<0: p.error('max-chars must be nonnegative')
    try: chars,bytes_=measure(a.files)
    except (OSError,UnicodeError) as exc: p.exit(1,f'Error: {exc}\n')
    print(f'{len(a.files)} files | {chars} characters | {bytes_} UTF-8 bytes (not model tokens)')
    if a.max_chars is not None and chars>a.max_chars: print('Character budget exceeded'); return 2
    return 0
if __name__=='__main__': sys.exit(main())
