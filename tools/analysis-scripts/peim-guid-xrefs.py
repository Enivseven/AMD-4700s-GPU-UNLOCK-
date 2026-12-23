#!/usr/bin/env python3
"""Map a GUID in inventoried TE PEIMs and report references in their listings."""
import argparse
import csv
import re
import struct
from pathlib import Path
from uuid import UUID

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('guid', help='GUID in canonical form')
parser.add_argument('--inventory', type=Path, default=Path('logs/uefi-inventory.tsv'))
parser.add_argument('--image-prefix', required=True,
                    help='include rows whose image field starts with this value')
parser.add_argument('--disassembly-root', type=Path, default=Path('disassembly'))
args = parser.parse_args()
needle = UUID(args.guid).bytes_le
reader = csv.DictReader(args.inventory.open(), delimiter='\t')
print('image\tmodule\tmodule_guid\tsha256\tguid_va\tsection\trefs')
seen = set()
for row in reader:
    if not row['image'].startswith(args.image_prefix):
        continue
    key = (row['image'], row['guid'], row['sha256'])
    if key in seen:
        continue
    body = Path(row['path'])
    if not body.is_file():
        continue
    data = body.read_bytes()
    hit = data.find(needle)
    if hit < 0 or len(data) < 40 or data[:2] != b'VZ':
        continue
    seen.add(key)
    _, _, count, _, stripped, _, _, base = struct.unpack_from('<HHBBHIIQ', data)
    va = section = None
    for index in range(count):
        name, _, rva, size, pointer = struct.unpack_from('<8sIIII', data, 40 + index * 40)
        start = pointer - stripped + 40
        if start <= hit < start + size:
            va = base + rva + hit - start
            section = name.rstrip(b'\0').decode(errors='replace')
            break
    if va is None:
        continue
    listing = args.disassembly_root / row['image'] / f"{row['name']}-{row['guid']}-1.asm"
    if not listing.is_file():
        matches = list((args.disassembly_root / row['image']).glob(f"{row['name']}-{row['guid']}-*.asm"))
        fallback = args.disassembly_root / row['image'] / f"{row['name']}.asm"
        listing = matches[0] if matches else fallback
    refs = []
    if listing.is_file():
        lines = listing.read_text(errors='replace').splitlines()
        needle_hex = f'{va:x}'
        for idx, line in enumerate(lines):
            if re.search(rf'(?i)(?:0x)?{needle_hex}(?![0-9a-f])', line):
                refs.append(f"{idx+1}:{line.strip()}")
    print('\t'.join([row['image'], row['name'], row['guid'], row['sha256'],
                     f'{va:#x}', section, ' || '.join(refs)]))
