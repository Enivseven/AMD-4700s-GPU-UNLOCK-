#!/usr/bin/env python3
"""Search UEFIExtract body.bin payloads for a GUID in EFI byte order."""
import argparse
from pathlib import Path
from uuid import UUID

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('guid', help='GUID in canonical form')
parser.add_argument('root', type=Path, help='root directory containing UEFIExtract dumps')
args = parser.parse_args()
needle = UUID(args.guid).bytes_le
files = sorted(args.root.rglob('body.bin'))
found = 0
for path in files:
    data = path.read_bytes()
    count = data.count(needle)
    if count:
        found += 1
        print(f'{path}\t{count}')
print(f'# scanned_body_files={len(files)} matching_files={found} guid={args.guid}')
