#!/usr/bin/env python3
"""Bounded search for selected GFX tag immediates in extracted TE/PE32 code sections.

This searches instruction byte encodings, not control flow. A hit may be data or
an unrelated immediate; a miss does not rule out dynamic keys or other encodings.
"""
import argparse
from pathlib import Path


def parse_key(value: str) -> int:
    key = int(value, 0)
    if not 0 <= key <= 0xFFFF:
        raise argparse.ArgumentTypeError('keys must fit in 16 bits')
    return key


p = argparse.ArgumentParser(description=__doc__)
p.add_argument('uefi_extract_root', type=Path)
p.add_argument('keys', nargs='+', type=parse_key)
p.add_argument('--sections', nargs='+', choices=('TE', 'PE32'), default=('TE', 'PE32'))
a = p.parse_args()

patterns = {}
for key in a.keys:
    imm16, imm32 = key.to_bytes(2, 'little'), key.to_bytes(4, 'little')
    patterns[key] = {
        'mov-edx-imm32': b'\xba' + imm32,
        'push-imm32': b'\x68' + imm32,
        'mov-dx-imm16': b'\x66\xba' + imm16,
        'push-imm16': b'\x66\x68' + imm16,
    }

section_names = {'TE': 'TE image section', 'PE32': 'PE32 image section'}
counts = {key: 0 for key in a.sections}
for path in sorted(a.uefi_extract_root.rglob('body.bin')):
    kind = next((k for k, name in section_names.items()
                 if path.parent.name.endswith(name)), None)
    if kind not in counts:
        continue
    counts[kind] += 1
    data = path.read_bytes()
    hits = []
    for key, forms in patterns.items():
        for form, pattern in forms.items():
            off = 0
            while (off := data.find(pattern, off)) >= 0:
                hits.append((off, key, form))
                off += 1
    if hits:
        print(f'{kind}\t{path}')
        for off, key, form in sorted(hits):
            print(f'  offset=0x{off:x} key=0x{key:04x} form={form}')
print('scanned_sections=' + ','.join(f'{k}:{v}' for k, v in counts.items()))
