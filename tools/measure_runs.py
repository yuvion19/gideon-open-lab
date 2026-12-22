"""Compare costs, exact answers and timings for supplied pairs. No API calls."""
import argparse
import json
import re
from decimal import Decimal
from pathlib import Path
from statistics import median
if __package__:
    from .benchmark_suite import load
    from .paired_benchmark import compare
else:
    from benchmark_suite import load
    from paired_benchmark import compare


def number(value):
    if type(value) is not int or not 0 <= value <= 9_999_999_999:
        raise ValueError('invalid nonnegative count')
    return value


def measure(row):
    fields = {'input', 'cached', 'output', 'ms', 'rates_usd_million', 'answer'}
    if type(row) is not dict or set(row) != fields:
        raise ValueError('expected answer, input, cached, output, ms, rates_usd_million')
    for key in ('input', 'cached', 'output', 'ms'):
        if row[key] is not None:
            number(row[key])
    i, c, o = row['input'], row['cached'], row['output']
    if i is not None and c is not None and c > i:
        raise ValueError('cached exceeds input')
    rates = row['rates_usd_million']
    cost = None
    if rates is not None:
        if type(rates) is not list or len(rates) != 3:
            raise ValueError('expected input, cached and output rates')
        values = []
        for rate in rates:
            if type(rate) is not str or len(rate) > 16:
                raise ValueError('rates must be bounded decimal strings')
            if re.fullmatch(r'[0-9]{1,7}(?:\.[0-9]{1,8})?', rate) is None:
                raise ValueError('invalid decimal price')
            values.append(Decimal(rate))
        if None not in (i, c, o):
            cost = ((i-c)*values[0] + c*values[1] + o*values[2]) / 1_000_000
    return {'tokens': None if i is None or o is None else i+o, 'usd': cost, 'ms': row['ms']}


def report(rows):
    if type(rows) is not list or not 1 <= len(rows) <= 256:
        raise ValueError('expected 1..256 paired cases')
    sides = ('baseline', 'candidate')
    pairs, metrics = [], []
    for row in rows:
        if type(row) is not dict or set(row) != {'id','expected',*sides}:
            raise ValueError('invalid paired case')
        metrics.append([measure(row[k]) for k in sides])
        pairs.append(dict(id=row['id'], expected=row['expected'],
                          **{k: row[k]['answer'] for k in sides}))
    quality = compare(pairs)
    quality.pop('rows')
    result = {'quality':quality,'scope':'supplied_pairs_only','network_used':False,
              'measured_by_lab':False,'currency':'USD'}
    for key in ('tokens','usd','ms'):
        values = [(a[key], b[key]) for a,b in metrics if a[key] is not None and b[key] is not None]
        item = {'paired':len(values),'unknown_pairs':len(rows)-len(values)}
        def show(value):
            return format(value,'f') if isinstance(value, Decimal) else value
        if values:
            a,b = map(sum,zip(*values))
            item.update(baseline=show(a),candidate=show(b),reduction=show(a-b),
                        reduction_pct=None if not a else round(float((a-b)*100/a),4))
            if key == 'ms':
                item['medians'] = dict(zip(sides,map(median,zip(*values))))
        else:
            item.update(baseline=None,candidate=None,reduction=None,reduction_pct=None)
        result[key] = item
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(report(load(args.file)), indent=2))
    except (ValueError,TypeError,OSError,RecursionError):
        parser.exit(2, 'Invalid paired metrics. No network request made.\n')


if __name__ == '__main__':
    main()
