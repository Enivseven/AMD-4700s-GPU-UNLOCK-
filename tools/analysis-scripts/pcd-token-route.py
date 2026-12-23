#!/usr/bin/env python3
"""Show EDK II platform-token routing from a version-6 PCD database."""
import argparse
from pathlib import Path
import struct
from uuid import UUID

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('database', type=Path, help='PEI PCD database raw section')
parser.add_argument('token', type=lambda value: int(value, 0), help='1-based platform token')
args = parser.parse_args()

data = args.database.read_bytes()
signature = UUID('3c7d193c-682c-4c14-a68f-552dea4f437e').bytes_le
if data[:16] != signature:
    parser.error('unexpected PCD database signature')
version, length = struct.unpack_from('<II', data, 16)
table = struct.unpack_from('<I', data, 36)[0]
count = struct.unpack_from('<H', data, 64)[0]
if version != 6 or not 1 <= args.token <= count or table + 4 * count > length:
    parser.error('unsupported database layout or token outside this PEI database')

entry = struct.unpack_from('<I', data, table + 4 * (args.token - 1))[0]
kind, datum, offset = entry >> 28, (entry >> 24) & 0xf, entry & 0xfffff
width = {1: 1, 2: 2, 4: 4, 8: 8}.get(datum, 'pointer/other')
print(f'platform_token={args.token:#x}')
print(f'pei_local_token_count={count}')
print(f'route=PEI database (platform token is in PEI range 1..{count:#x})')
print(f'pei_local_token_entry={entry:#010x} pcd_kind={kind:#x} datum_type={datum:#x} '
      f'value_width={width} value_offset={offset:#x}')
print('This routing follows EDK II PcdDxe platform-token semantics; confirm provider '
      'binary behavior before treating an unverified vendor fork as identical.')
