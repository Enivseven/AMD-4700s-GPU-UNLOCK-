#!/usr/bin/env python3
"""Decode a firmware PE image's qword array of pointers to EFI GUIDs.

Use only after disassembly establishes that the selected RVA contains pointers
and that each target is a 16-byte GUID. Does not infer protocol semantics.
"""
import argparse
import struct
from pathlib import Path
from uuid import UUID


def rva_to_offset(data: bytes, rva: int) -> int:
    if data[:2] != b'MZ':
        if rva + 8 <= len(data):
            return rva
        raise ValueError(f'RVA {rva:#x} outside raw body')
    pe = struct.unpack_from('<I', data, 0x3c)[0]
    if pe + 4 > len(data) or data[pe:pe + 4] != b'PE\0\0':
        if rva + 16 <= len(data):
            return rva  # UEFIExtract section body with disassembly RVAs matching file offsets
        raise ValueError('invalid PE signature and raw RVA outside body')
    sections = struct.unpack_from('<H', data, pe + 6)[0]
    opt_size = struct.unpack_from('<H', data, pe + 20)[0]
    base = pe + 24 + opt_size
    for i in range(sections):
        off = base + i * 40
        vsize, va, rawsize, rawoff = struct.unpack_from('<IIII', data, off + 8)
        if va <= rva < va + max(vsize, rawsize):
            delta = rva - va
            if delta >= rawsize:
                raise ValueError(f'RVA {rva:#x} lies in zero-fill section area')
            return rawoff + delta
    raise ValueError(f'RVA {rva:#x} not mapped by PE sections')


p = argparse.ArgumentParser(description=__doc__)
p.add_argument('image', type=Path)
p.add_argument('--rva', type=lambda s: int(s, 0), required=True)
p.add_argument('--count', type=lambda s: int(s, 0), required=True)
a = p.parse_args()
data = a.image.read_bytes()
off = rva_to_offset(data, a.rva)
print('index\tpointer_rva\tguid_rva\tguid_file_offset\tguid')
for i in range(a.count):
    ptr_off = off + i * 8
    if ptr_off + 8 > len(data):
        raise ValueError(f'pointer {i} outside file')
    target = struct.unpack_from('<Q', data, ptr_off)[0]
    guid_off = rva_to_offset(data, target)
    if guid_off + 16 > len(data):
        raise ValueError(f'GUID {i} outside file')
    guid = UUID(bytes_le=data[guid_off:guid_off + 16])
    print(f'{i}\t{a.rva + i * 8:#x}\t{target:#x}\t{guid_off:#x}\t{guid}')
