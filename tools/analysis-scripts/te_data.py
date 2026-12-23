#!/usr/bin/env python3
"""Map preferred TE virtual addresses back to bytes in an extracted TE payload."""
import argparse
from pathlib import Path
import struct

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('image', type=Path)
parser.add_argument('addresses', nargs='+', type=lambda value: int(value, 0))
args = parser.parse_args()
data = args.image.read_bytes()
signature, _, count, _, stripped, _, _, base = struct.unpack_from('<HHBBHIIQ', data)
if signature != 0x5a56:
    parser.error('expected a TE image')
for address in args.addresses:
    for index in range(count):
        name, _, rva, size, pointer = struct.unpack_from('<8sIIII', data, 40 + index * 40)
        delta = address - base - rva
        if 0 <= delta < size:
            start = pointer - stripped + 40 + delta
            sample = data[start:start + min(64, size - delta)]
            print(f'{address:#x} {name.rstrip(bytes(1)).decode()} file+{start:#x}: {sample!r}')
            break
    else:
        print(f'{address:#x}: outside file-backed sections')
