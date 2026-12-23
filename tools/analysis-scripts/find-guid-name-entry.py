#!/usr/bin/env python3
"""Heuristically resolve GUID + following RVA-to-ASCII-name entries in a PE image."""
import argparse
import struct
from pathlib import Path
from uuid import UUID


def rva_to_offset(data: bytes, rva: int) -> int | None:
    if len(data) < 0x40 or data[:2] != b'MZ':
        return None
    pe = struct.unpack_from('<I', data, 0x3C)[0]
    if data[pe:pe + 4] != b'PE\0\0':
        return None
    count = struct.unpack_from('<H', data, pe + 6)[0]
    optional_size = struct.unpack_from('<H', data, pe + 20)[0]
    section = pe + 24 + optional_size
    for index in range(count):
        start = section + 40 * index
        virtual_size, virtual_address, raw_size, raw_offset = struct.unpack_from('<IIII', data, start + 8)
        span = min(virtual_size, raw_size)
        if virtual_address <= rva < virtual_address + span:
            return raw_offset + rva - virtual_address
    # Some firmware PE bodies have section RVAs that equal their raw offsets.
    return rva if rva < len(data) else None


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('pe_image', type=Path, help='extracted PE32/PE32+ body.bin')
parser.add_argument('guid', help='GUID in canonical form')
args = parser.parse_args()
data = args.pe_image.read_bytes()
needle = UUID(args.guid).bytes_le
pos = 0
found = 0
while (pos := data.find(needle, pos)) >= 0:
    found += 1
    pointer_offset = pos + len(needle)
    if pointer_offset + 8 <= len(data):
        rva = struct.unpack_from('<Q', data, pointer_offset)[0]
        file_offset = rva_to_offset(data, rva)
        label = None
        if file_offset is not None:
            end = data.find(b'\0', file_offset, min(file_offset + 256, len(data)))
            if end > file_offset:
                candidate = data[file_offset:end]
                if all(0x20 <= byte < 0x7f for byte in candidate):
                    label = candidate.decode('ascii')
        print(f'guid_file_offset={pos:#x} following_qword={rva:#x} name_file_offset='
              f'{file_offset if file_offset is not None else "unmapped"} name={label!r}')
    else:
        print(f'guid_file_offset={pos:#x} no_following_qword')
    pos += len(needle)
if not found:
    raise SystemExit(f'GUID not found: {args.guid}')
print(f'matches={found}; table interpretation is heuristic and requires binary-context validation')
