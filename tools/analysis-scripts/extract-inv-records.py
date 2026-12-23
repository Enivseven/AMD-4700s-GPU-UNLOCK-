#!/usr/bin/env python3
"""Extract obvious typed `$INV` key/value record builders from objdump listings."""
import argparse
import re
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('listing', type=Path)
parser.add_argument('--min', type=lambda value: int(value, 0), default=0,
                    help='lowest key to report (default: 0)')
parser.add_argument('--max', type=lambda value: int(value, 0), default=0xffff,
                    help='highest key to report (default: 0xffff)')
args = parser.parse_args()
lines = args.listing.read_text(errors='replace').splitlines()
print('line\tkey\ttype_flag\tvalue_width\tinput_offset')
for index, line in enumerate(lines):
    key = re.search(r'\bmov\s+edx,0x([0-9a-fA-F]+)', line)
    if not key:
        continue
    key_value = int(key.group(1), 16)
    if not args.min <= key_value <= args.max:
        continue
    block = '\n'.join(lines[index:index + 20])
    # A key is accepted only when stored at record[0], followed by a typed
    # byte at record[2], a value at record[3], and the expected stride.
    if not re.search(r'mov\s+WORD PTR \[eax\],dx', block):
        continue
    flag = re.search(r'or\s+dl,0x([12])', block)
    value = re.search(
        r'mov\s+(al|ax|eax),(?:BYTE|WORD|DWORD) PTR \[edx\+0x([0-9a-fA-F]+)\]', block)
    store = re.search(r'mov\s+(?:BYTE|WORD|DWORD) PTR \[ecx\+0x3\],(?:al|ax|eax)', block)
    stride = re.search(r'add\s+ecx,0x([457])', block)
    if not value or not store or not stride:
        continue
    reg_width = {'al': 1, 'ax': 2, 'eax': 4}[value.group(1)]
    record_stride = int(stride.group(1), 16)
    if record_stride != reg_width + 3:
        continue
    print(f'{index + 1}\t0x{key_value:04x}\t'
          f'{flag.group(1) if flag else "0"}\t{reg_width}\t'
          f'0x{int(value.group(2), 16):x}')
