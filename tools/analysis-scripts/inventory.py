#!/usr/bin/env python3
"""Inventory UEFITool FFS payloads and generate offline x86 disassembly."""
import csv
import hashlib
from pathlib import Path
import re
import struct
import subprocess
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
TARGET = re.compile(r'Amd.*(?:Gfx|Pcie|Smu|Cbs|Apcb|Psp)|^Setup$|^PciBus$|Gop|^PcdPeim$', re.I)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def disassemble(image, name, source, data):
    directory = ROOT / 'disassembly' / image
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (name + '.asm')
    command = ['objdump', '-d', '-Mintel']
    if data.startswith(b'VZ'):
        _, machine, count, _, stripped, entry, _, base = struct.unpack_from('<HHBBHIIQ', data)
        architecture = {0x8664: 'i386:x86-64', 0x14c: 'i386'}.get(machine)
        if architecture is None:
            return
        with path.open('w') as out:
            print(f'TE image base={base:#x} entry={base+entry:#x} stripped={stripped:#x}', file=out)
            for idx in range(count):
                label, _, rva, size, pointer = struct.unpack_from('<8sIIII', data, 40+idx*40)
                flags = struct.unpack_from('<I', data, 76+idx*40)[0]
                if not flags & 0x20000000 or not size:
                    continue
                start = pointer - stripped + 40
                if start < 0 or start + size > len(data):
                    raise ValueError(f'Invalid TE section bounds: {source}')
                raw = directory / f'{name}.{idx}.bin'
                raw.write_bytes(data[start:start+size])
                out.flush()
                subprocess.run(command + ['-b', 'binary', '-m', architecture, '-D',
                                          f'--adjust-vma={base+rva}', str(raw)],
                               stdout=out, stderr=subprocess.STDOUT, check=True)
    elif data.startswith(b'MZ'):
        with path.open('w') as out:
            subprocess.run(command + [str(source)], stdout=out, stderr=subprocess.STDOUT,
                           check=True)

def main():
    with (ROOT / 'logs/uefi-inventory.tsv').open('w', newline='') as report:
        writer = csv.writer(report, delimiter='\t')
        writer.writerow(['image', 'guid', 'name', 'section', 'bytes', 'sha256', 'path'])
        for dump in sorted((ROOT / 'extracted/uefi').glob('*.fd.dump')):
            image = dump.name.removesuffix('.fd.dump')
            for section in sorted(dump.rglob('body.bin')):
                module = section.parent.parent
                if 'image section' not in section.parent.name and 'Raw section' not in section.parent.name:
                    continue
                header = module / 'header.bin'
                info = module / 'info.txt'
                if not header.is_file() or not info.is_file() or not re.search(
                    r'^Type:\s+File\s*$', info.read_text(errors='replace'), re.M
                ):
                    continue
                guid = str(UUID(bytes_le=header.read_bytes()[:16]))
                name = module.name.partition(' ')[2]
                data = section.read_bytes()
                writer.writerow([image, guid, name, section.parent.name, len(data), digest(data),
                                 section.relative_to(ROOT)])
                if TARGET.search(name):
                    disassemble(image, f'{name}-{guid}-{section.parent.name.split()[0]}', section, data)

if __name__ == '__main__':
    main()
