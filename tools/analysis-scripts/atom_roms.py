#!/usr/bin/env python3
"""Find structurally identifiable ATOM PCI option ROMs in decompressed UEFI leaves."""
from hashlib import sha256
from pathlib import Path
import struct

root = Path(__file__).resolve().parents[1]
output = root / 'extracted/atom'
output.mkdir(exist_ok=True)
print('image\tPCI ID\tbytes\tSHA256\tchain\tsource')
for dump in sorted((root / 'extracted/uefi').glob('*.fd.dump')):
    image = dump.name.removesuffix('.fd.dump')
    for path in sorted(dump.rglob('body.bin')):
        with path.open('rb') as handle:
            if handle.read(2) != b'\x55\xaa':
                continue
            handle.seek(0)
            data = handle.read()
        if len(data) < 0x4a:
            continue
        pcir = struct.unpack_from('<H', data, 0x18)[0]
        atom = struct.unpack_from('<H', data, 0x48)[0]
        if pcir + 0x16 > len(data) or atom + 8 > len(data):
            continue
        if data[pcir:pcir+4] != b'PCIR' or data[atom+4:atom+8] not in (b'ATOM', b'MOTA'):
            continue
        vendor, device = struct.unpack_from('<HH', data, pcir+4)
        size = struct.unpack_from('<H', data, pcir+0x10)[0] * 512
        if not size or size > len(data):
            continue
        rom = data[:size]
        digest = sha256(rom).hexdigest()
        chain = 'last' if data[pcir+0x15] & 0x80 else 'more'
        (output / f'{image}--{digest[:12]}.rom').write_bytes(rom)
        print(f'{image}\t{vendor:04x}:{device:04x}\t{size}\t{digest}\t{chain}\t'
              f'{path.relative_to(root)}')
