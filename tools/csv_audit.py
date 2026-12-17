"""Read-only CSV structure and completeness report; never emits cell contents."""
import argparse
import csv
import json
from pathlib import Path
import sys

MAX_BYTES = 16_000_000
MAX_ROWS = 100_000
MAX_COLUMNS = 512


def audit(path: Path, delimiter: str = ',') -> dict:
    if delimiter not in (',', ';', '\t', '|'):
        raise ValueError('unsupported delimiter')
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError('expected a regular CSV file up to 16 MB')
    # Bound input even if it changes after the size check.
    with path.open('rb') as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('CSV too large')
    import io
    reader = csv.reader(io.StringIO(raw.decode('utf-8-sig'), newline=''), delimiter=delimiter, strict=True)
    header = next(reader, None)
    if not header or len(header) > MAX_COLUMNS:
        raise ValueError('missing or oversized header')
    width = len(header)
    normalized = [h.strip().casefold() for h in header]
    seen = set(); duplicates = []
    for i, h in enumerate(normalized, 1):
        if h in seen:
            duplicates.append(i)
        seen.add(h)
    missing = [0] * width
    total = valid = invalid = formula_like = 0
    invalid_rows = []
    for row in reader:
        total += 1
        if total > MAX_ROWS:
            raise ValueError('row limit exceeded')
        if len(row) != width:
            invalid += 1
            if len(invalid_rows) < 20:
                invalid_rows.append(total)
            continue
        valid += 1
        for i, value in enumerate(row):
            if not value.strip():
                missing[i] += 1
            if value.lstrip().startswith(('=', '+', '-', '@')):
                formula_like += 1
    return {'columns': width, 'data_rows': total, 'valid_width_rows': valid,
            'invalid_width_rows': invalid, 'first_invalid_record_numbers': invalid_rows,
            'blank_header_positions': [i for i, h in enumerate(normalized, 1) if not h],
            'duplicate_header_positions': duplicates,
            'blank_cells_by_column_position': missing,
            'formula_like_cells_in_valid_rows': formula_like,
            'structural_pass': bool(total) and not invalid and all(normalized) and not duplicates}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv', type=Path); p.add_argument('--delimiter', choices=[',',';','tab','|'], default=',')
    a = p.parse_args()
    try:
        result = audit(a.csv, '\t' if a.delimiter == 'tab' else a.delimiter)
    except (OSError, UnicodeError, csv.Error, ValueError):
        print('ERROR: unreadable, malformed or oversized CSV', file=sys.stderr); return 2
    print(json.dumps(result, indent=2))
    return 0 if result['structural_pass'] else 1

if __name__ == '__main__': sys.exit(main())
