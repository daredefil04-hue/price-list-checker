#!/usr/bin/env python3
"""Compare two price lists locally; never modify the source files."""
import argparse
import csv
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

VERSION = '0.1.0'


def rows(path, sheet=None, delimiter=','):
    if path.suffix.lower() == '.csv':
        with path.open(encoding='utf-8-sig', newline='') as f:
            yield from csv.reader(f, delimiter=delimiter)
    elif path.suffix.lower() == '.xlsx':
        try:
            from openpyxl import load_workbook
        except ImportError as e:
            raise ValueError('XLSX requires openpyxl (pip install openpyxl)') from e
        book = load_workbook(path, read_only=True, data_only=True)
        try:
            ws = book[sheet] if sheet else book.worksheets[0]
            yield from ws.values
        finally:
            book.close()
    else:
        raise ValueError('Expected .csv or .xlsx: ' + str(path))


def cell(value):
    return '' if value is None else str(value).strip()


def price(value, decimal_mark):
    s = cell(value).replace('\u00a0', '').replace('\u202f', '').replace(' ', '')
    if decimal_mark == ',':
        s = s.replace(',', '.')
    try:
        number = Decimal(s)
    except InvalidOperation:
        raise ValueError('invalid price') from None
    if not number.is_finite() or number < 0:
        raise ValueError('price must be finite and nonnegative')
    return number


def read_list(path, sku_column, price_column, sheet, delimiter, decimal_mark):
    entries = defaultdict(list)
    problems = []
    stream = iter(rows(path, sheet, delimiter))
    header = [cell(v) for v in next(stream, [])]
    if header.count(sku_column) != 1 or header.count(price_column) != 1:
        raise ValueError(f'{path.name}: required unique headers {sku_column!r}, {price_column!r}')
    if sku_column == price_column:
        raise ValueError('SKU and price columns must be different')
    si, pi = header.index(sku_column), header.index(price_column)
    for line, row in enumerate(stream, 2):
        if not any(cell(v) for v in row):
            continue
        sku = cell(row[si]) if si < len(row) else ''
        raw = row[pi] if pi < len(row) else ''
        if not sku:
            problems.append((sku, 'missing_sku', line, cell(raw)))
            continue
        try:
            amount = price(raw, decimal_mark)
        except ValueError:
            amount = None
            problems.append((sku, 'invalid_price', line, cell(raw)))
        entries[sku].append((line, amount, cell(raw)))
    for sku, records in entries.items():
        if len(records) > 1:
            for line, _, raw in records:
                problems.append((sku, 'duplicate_sku', line, raw))
    return entries, problems


def compare(old, new):
    for sku in sorted(old.keys() | new.keys()):
        before, after = old.get(sku, []), new.get(sku, [])
        a = before[0][1] if len(before) == 1 else None
        b = after[0][1] if len(after) == 1 else None
        if len(before) > 1 or len(after) > 1 or (before and a is None) or (after and b is None):
            status, delta = 'needs_review', ''
        elif not before:
            status, delta = 'added', ''
        elif not after:
            status, delta = 'removed', ''
        else:
            status, delta = ('unchanged' if a == b else 'price_changed'), b-a
        yield (sku, status, '' if a is None else a, '' if b is None else b, delta,
               ';'.join(str(x[0]) for x in before), ';'.join(str(x[0]) for x in after))


def safe(value):
    # Protect CSV reports opened in spreadsheet applications from formula injection.
    if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
        return "'" + value
    return value


def write_csv(path, header, records):
    with path.open('x', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(tuple(safe(v) for v in record) for record in records)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('old', type=Path)
    parser.add_argument('new', type=Path)
    parser.add_argument('--output', type=Path, required=True, help='new directory for reports')
    parser.add_argument('--old-sku', default='SKU')
    parser.add_argument('--new-sku', default='SKU')
    parser.add_argument('--old-price', default='Price')
    parser.add_argument('--new-price', default='Price')
    parser.add_argument('--old-sheet')
    parser.add_argument('--new-sheet')
    parser.add_argument('--delimiter', choices=[',', ';', '\t'], default=',')
    parser.add_argument('--decimal-mark', choices=['.', ','], default='.')
    parser.add_argument('--version', action='version', version=VERSION)
    args = parser.parse_args(argv)
    try:
        old, op = read_list(args.old, args.old_sku, args.old_price, args.old_sheet, args.delimiter, args.decimal_mark)
        new, np = read_list(args.new, args.new_sku, args.new_price, args.new_sheet, args.delimiter, args.decimal_mark)
        report = list(compare(old, new))
        args.output.mkdir(exist_ok=False)
        write_csv(args.output/'comparison.csv', ['sku','status','old_price','new_price','delta','old_rows','new_rows'], report)
        write_csv(args.output/'issues.csv', ['source','sku','issue','row','value'], [(side, *p) for side, ps in [('old',op), ('new',np)] for p in ps])
    except (OSError, ValueError, KeyError, csv.Error) as e:
        print(f'Error: {e}', file=sys.stderr)
        return 2
    counts = {s: sum(r[1] == s for r in report) for s in ('added','removed','price_changed','unchanged','needs_review')}
    print(', '.join(f'{k}: {v}' for k,v in counts.items()) + f'; input issues: {len(op)+len(np)}')
    return 1 if op or np else 0

if __name__ == '__main__':
    raise SystemExit(main())
