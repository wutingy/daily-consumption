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

    render_html(statements, output_path)
    print(f'\nDone! Open: {output_path}')


if __name__ == '__main__':
    main()
