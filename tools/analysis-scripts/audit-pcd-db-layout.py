#!/usr/bin/env python3
"""Audit EDK II-style PCD database token offsets without guessing runtime defaults."""
from pathlib import Path
from uuid import UUID
import argparse
import hashlib
import struct

SIGNATURE = UUID('3c7d193c-682c-4c14-a68f-552dea4f437e').bytes_le
WIDTHS = {1: 1, 2: 2, 4: 4, 8: 8}

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('root', type=Path, help='firmware extraction root, e.g. extracted/uefi')
parser.add_argument('--unique', action='store_true', help='print one row per database SHA-256')
args = parser.parse_args()

seen = set()
for path in sorted(args.root.rglob('body.bin')):
    if path.parent.name != '0 Raw section' or not path.parent.parent.name.endswith('PcdPeim'):
        continue
    data = path.read_bytes()
    if len(data) < 72 or data[:16] != SIGNATURE:
        continue
    digest = hashlib.sha256(data).hexdigest()
    if args.unique and digest in seen:
        continue
    seen.add(digest)
    version, length = struct.unpack_from('<II', data, 16)
    uninitialized, table_offset = struct.unpack_from('<II', data, 32)
    count = struct.unpack_from('<H', data, 64)[0]
    name_table_offset = struct.unpack_from('<I', data, 60)[0]
    if version != 6 or table_offset + 4 * count > length:
        print(f'INVALID\t{path}\tsha256={digest}\tversion={version}\ttable/count outside Length')
        continue
    basic_bound = length + uninitialized
    recognized = beyond_basic = reserved = 0
    for index in range(count):
        entry = struct.unpack_from('<I', data, table_offset + index * 4)[0]
        kind = entry >> 28
        datum_type = (entry >> 24) & 0xF
        offset = entry & 0xFFFFF
        width = WIDTHS.get(datum_type)
        if entry == 0:
            reserved += 1
            continue
        if kind != 0 or width is None:
            continue
        recognized += 1
        if offset + width > basic_bound:
            beyond_basic += 1
    print('\t'.join((
        path.relative_to(args.root).parts[0] if path.is_relative_to(args.root) else str(path),
        digest,
        f'bytes={len(data):#x}', f'Length={length:#x}',
        f'Uninit={uninitialized:#x}', f'tokens={count}', f'names_offset={name_table_offset:#x}',
        f'recognized={recognized}', f'beyond_Length_plus_Uninit={beyond_basic}',
        f'zero_entries={reserved}',
    )))
