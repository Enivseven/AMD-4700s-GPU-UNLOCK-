#!/usr/bin/env python3
"""Find selected x86 immediate-operand encodings in extracted UEFI TE bodies.

This is a bounded byte-pattern scan, not disassembly or proof of semantic use.
It covers common `mov edx,imm32`, `push imm32`, `mov dx,imm16`, and
`push imm16` encodings, including occurrences in data bytes.
"""
import argparse
from pathlib import Path


def parse_key(value: str) -> int:
    key = int(value, 0)
    if not 0 <= key <= 0xFFFF:
        raise argparse.ArgumentTypeError('keys must fit in 16 bits')
    return key


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('uefi_extract_root', type=Path)
parser.add_argument('keys', nargs='+', type=parse_key, help='e.g. 0x13e2 0x115d')
args = parser.parse_args()

patterns = {}
for key in args.keys:
    imm16 = key.to_bytes(2, 'little')
    imm32 = key.to_bytes(4, 'little')
    patterns[key] = {
        'mov-edx-imm32': b'\xba' + imm32,
        'push-imm32': b'\x68' + imm32,
        'mov-dx-imm16': b'\x66\xba' + imm16,
        'push-imm16': b'\x66\x68' + imm16,
    }

files = sorted(args.uefi_extract_root.rglob('body.bin'))
count = 0
for path in files:
    if not path.parent.name.endswith('TE image section'):
        continue
    data = path.read_bytes()
    hits = []
    for key, forms in patterns.items():
        for name, pattern in forms.items():
            offset = 0
            while (offset := data.find(pattern, offset)) >= 0:
                hits.append((offset, key, name))
                offset += 1
    if hits:
        count += 1
        print(path)
        for offset, key, name in sorted(hits):
            print(f'  file_offset={offset:#x} key={key:#06x} form={name}')
print(f'matching_te_bodies={count} scanned_te_bodies='
      f'{sum(p.parent.name.endswith("TE image section") for p in files)}')
