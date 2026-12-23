#!/usr/bin/env python3
"""Decode selected local DATA tokens in EDK II version 6 PEI databases."""
import argparse
from pathlib import Path
import struct
from uuid import UUID

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('database', type=Path)
parser.add_argument('token', nargs='+', type=lambda token: int(token, 0))
args = parser.parse_args()
data = args.database.read_bytes()
if data[:16] != UUID('3c7d193c-682c-4c14-a68f-552dea4f437e').bytes_le:
    parser.error('unexpected database signature')
version, length = struct.unpack_from('<II', data, 16)
sku = struct.unpack_from('<Q', data, 24)[0]
uninit, table = struct.unpack_from('<II', data, 32)
count = struct.unpack_from('<H', data, 64)[0]
if version != 6 or not 72 <= table <= table + 4 * count <= length <= len(data):
    parser.error('unsupported database layout')
print(f'SKU={sku}, initialized_length={length:#x}, uninitialized_bytes={uninit:#x}, '
      f'local_tokens={count}')
for token in args.token:
    if not 1 <= token <= count:
        parser.error(f'invalid token {token:#x}')
    entry = struct.unpack_from('<I', data, table + 4 * (token - 1))[0]
    kind, datum, offset = entry >> 28, (entry >> 24) & 0xf, entry & 0xfffff
    width = {1: 1, 2: 2, 4: 4, 8: 8}.get(datum)
    if kind != 0 or width is None:
        parser.error(f'unsupported entry format {entry:#x}')
    if not 72 <= offset <= length + uninit - width:
        parser.error(f'invalid value offset {offset:#x}')
    value_bytes = (data[offset:offset + width] if offset + width <= length
                   else bytes(width))
    value = int.from_bytes(value_bytes, 'little')
    region = 'initialized' if offset + width <= length else 'zero-filled tail'
    print(f'token={token:#x} entry={entry:#010x} offset={offset:#x} width={width} '
          f'region={region} default={value:#x}')
