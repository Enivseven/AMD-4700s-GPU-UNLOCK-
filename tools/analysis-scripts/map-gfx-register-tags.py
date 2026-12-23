#!/usr/bin/env python3
"""Map immediate register-tag values in an objdump listing to AMD header names."""
import argparse
import re
from collections import defaultdict
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('listing', type=Path)
parser.add_argument('header', type=Path)
parser.add_argument('--min', type=lambda value: int(value, 0), default=0,
                    help='lowest tag to report (default: 0)')
parser.add_argument('--max', type=lambda value: int(value, 0), default=0xffff,
                    help='highest tag to report (default: 0xffff)')
args = parser.parse_args()

registers = defaultdict(list)
for line in args.header.read_text(errors='replace').splitlines():
    match = re.match(r'\s*#define\s+(mm\w+)\s+(0x[0-9a-fA-F]+)\s*$', line)
    if match:
        registers[int(match.group(2), 16)].append(match.group(1))

hits = 0
for line_number, line in enumerate(args.listing.read_text(errors='replace').splitlines(), 1):
    match = re.search(r'\bmov\s+edx,0x([0-9a-fA-F]+)', line)
    if not match:
        continue
    value = int(match.group(1), 16)
    if not args.min <= value <= args.max:
        continue
    names = registers.get(value)
    if names:
        print(f'{line_number}\t{value:#06x}\t{",".join(names)}\t{line.strip()}')
        hits += 1
if not hits:
    raise SystemExit('no register-tag matches found')
