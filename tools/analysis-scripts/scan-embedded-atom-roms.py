#!/usr/bin/env python3
"""Find structurally valid PCIR/ATOM ROMs in full UEFI images and decompressed leaves."""
from hashlib import sha256
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'extracted/atom-embedded'
OUT.mkdir(parents=True, exist_ok=True)
print('image\toffset\tpci_id\trom_bytes\tchecksum_ok\tsha256\tsource')
seen = set()
inputs = []
inputs.extend((p.stem, p) for p in sorted((ROOT / 'extracted/images').glob('*.fd')))
for dump in sorted((ROOT / 'extracted/uefi').glob('*.fd.dump')):
    image = dump.name.removesuffix('.fd.dump')
    inputs.extend((image, p) for p in sorted(dump.rglob('body.bin')))
for image, path in inputs:
    data = path.read_bytes()
    pos = 0
    while True:
        pos = data.find(b'\x55\xaa', pos)
        if pos < 0:
            break
        pos += 1
        base = pos - 1
        if base + 0x4a > len(data):
            continue
        pcir_off = struct.unpack_from('<H', data, base + 0x18)[0]
        atom_off = struct.unpack_from('<H', data, base + 0x48)[0]
        pcir = base + pcir_off
        atom = base + atom_off
        if pcir + 0x16 > len(data) or atom + 8 > len(data):
            continue
        if data[pcir:pcir+4] != b'PCIR' or data[atom+4:atom+8] not in (b'ATOM', b'MOTA'):
            continue
        vendor, device = struct.unpack_from('<HH', data, pcir + 4)
        size = struct.unpack_from('<H', data, pcir + 0x10)[0] * 512
        if not size or base + size > len(data):
            continue
        blob = data[base:base+size]
        checksum_ok = (sum(blob) & 0xff) == 0
        digest = sha256(blob).hexdigest()
        key = (image, str(path), base, digest)
        if key in seen:
            continue
        seen.add(key)
        outpath = OUT / f'{image}--{base:x}--{digest[:12]}.rom'
        outpath.write_bytes(blob)
        print(f'{image}\t0x{base:x}\t{vendor:04x}:{device:04x}\t{size}\t{int(checksum_ok)}\t{digest}\t{path.relative_to(ROOT)}')
