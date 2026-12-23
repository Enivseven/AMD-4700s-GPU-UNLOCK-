#!/usr/bin/env python3
"""Extract TE sections and disassemble file-backed code with GNU objdump."""
import argparse
from pathlib import Path
import struct
import subprocess

MACHINES = {0x014C: 'i386', 0x8664: 'i386:x86-64'}

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('image', type=Path, help='extracted TE image body')
parser.add_argument('output', type=Path, help='output directory')
args = parser.parse_args()
data = args.image.read_bytes()
if len(data) < 40:
    parser.error('truncated TE header')
signature, machine, section_count, _subsystem, stripped_size, entry_rva, _code_rva, image_base = struct.unpack_from('<HHBBHIIQ', data)
if signature != 0x5A56:
    parser.error('expected TE signature VZ')
if machine not in MACHINES:
    parser.error(f'unsupported TE machine {machine:#x}')
if 40 + section_count * 40 > len(data):
    parser.error('truncated TE section table')

args.output.mkdir(parents=True, exist_ok=True)
print(f'machine={machine:#06x} image_base={image_base:#x} entry={image_base + entry_rva:#x}')
for index in range(section_count):
    name, virtual_size, rva, raw_size, raw_pointer = struct.unpack_from('<8sIIII', data, 40 + 40 * index)
    section_name = name.rstrip(b'\0').decode('ascii', errors='replace') or f'section-{index}'
    file_offset = raw_pointer - stripped_size + 40
    if file_offset < 0 or file_offset + raw_size > len(data):
        parser.error(f'{section_name}: raw bytes fall outside TE image')
    payload = data[file_offset:file_offset + raw_size]
    binary = args.output / f'{section_name}.bin'
    binary.write_bytes(payload)
    print(f'{section_name}: RVA={rva:#x} VA={image_base + rva:#x} '
          f'raw={raw_size:#x} output={binary}')
    if section_name == '.text':
        result = subprocess.run(
            ['objdump', '-D', '-b', 'binary', '-m', MACHINES[machine],
             f'--adjust-vma={image_base + rva:#x}', str(binary)],
            check=True, capture_output=True, text=True)
        (args.output / '.text.asm').write_text(result.stdout)
print(f'stripped_size={stripped_size:#x}; TE file-offset mapping is raw_pointer - stripped_size + 40')
