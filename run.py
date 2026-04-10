#!/usr/bin/env python3
"""
Usage:
    python run.py
    python run.py --output output/index.html
"""

import argparse
import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from render import render_html

DATA_PATH = os.path.join(os.path.dirname(__file__), 'data', 'transactions.json')

def main():
    parser = argparse.ArgumentParser(description='HSBC Statement Analyzer')
    parser.add_argument('--output', default='output/index.html', help='Output HTML path')
    args = parser.parse_args()

    output_path = os.path.join(os.path.dirname(__file__), args.output)

    if not os.path.exists(DATA_PATH):
        print('data/transactions.json not found. Please provide screenshots to Claude to build it.')
        sys.exit(1)

    with open(DATA_PATH, encoding='utf-8') as f:
        statements = json.load(f)
    print(f'Loaded {len(statements)} months.')

    # Checksum validation: 期初餘額 + 所有交易 = 期末餘額
    errors = []
    for entry in statements:
        ym = entry.get('year_month', '?')
        bank = entry.get('bank', '?')
        summary = entry.get('summary', {})
        expected = summary.get('current_balance')
        previous = summary.get('previous_balance', 0)
        if expected is None:
            continue
        actual = previous + sum(tx['amount'] for tx in entry.get('transactions', []))
        if actual != expected:
            errors.append(f'  [{bank}] {ym}: 期初{previous:,} + 交易合計 → {actual:,}，帳單應為 {expected:,}（差 {actual - expected:+,}）')
    if errors:
        print('\n⚠ Checksum 不符，請核對以下帳單：')
        for e in errors:
            print(e)
        print()

    render_html(statements, output_path)
    print(f'\nDone! Open: {output_path}')


if __name__ == '__main__':
    main()
