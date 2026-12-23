#!/usr/bin/env python3
"""Extract complete decompressed PSP ABL1 bodies from firmware images."""
import argparse
import hashlib
import json
import re
import struct
import zlib
from pathlib import Path

from psptool import PSPTool

HEADER = 0x100


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--outdir', required=True, type=Path)
    ap.add_argument('--manifest', required=True, type=Path)
    ap.add_argument('--image', action='append', required=True, metavar='NAME=PATH')
    args = ap.parse_args()
    args.outdir.mkdir(parents=True, exist_ok=True)
    rows = []

    for spec in args.image:
        name, sep, raw_path = spec.partition('=')
        if not sep or not name:
            raise SystemExit('--image must be NAME=PATH')
        image_path = Path(raw_path)
        image = image_path.read_bytes()
        psp = PSPTool.from_file(str(image_path))
        matches = []
        for rom_index, rom in enumerate(psp.blob.roms):
            for directory_index, directory in enumerate(rom.directories):
                for entry_index, entry in enumerate(directory.files):
                    readable = entry.get_readable_type()
                    if re.match(r'^ABL1(?:~|$)', readable):
                        matches.append((rom_index, directory_index, entry_index, entry, readable))
        if not matches:
            raise SystemExit(f'{image_path}: no ABL1 entry')
        payloads = []
        for item in matches:
            stored = item[3].get_bytes()
            if len(stored) < HEADER or stored[0x10:0x14] != b'$PS1':
                raise SystemExit(f'{image_path}: ABL1 entry lacks expected $PS1 wrapper')
            compressed = struct.unpack_from('<I', stored, 0x48)[0]
            size_uncompressed = struct.unpack_from('<I', stored, 0x50)[0]
            zlib_size = struct.unpack_from('<I', stored, 0x54)[0]
            if compressed != 1 or zlib_size == 0 or HEADER + zlib_size > len(stored):
                raise SystemExit(f'{image_path}: unsupported ABL1 compression/header')
            body = zlib.decompress(stored[HEADER:HEADER + zlib_size])
            if len(body) != size_uncompressed:
                raise SystemExit(
                    f'{image_path}: ABL1 decompressed to 0x{len(body):x}, '
                    f'header says 0x{size_uncompressed:x}'
                )
            payloads.append((item, stored, body))
        unique = {sha(body) for _, _, body in payloads}
        if len(unique) != 1:
            detail = [(r[0], r[1], r[2], r[4], sha(body)) for r, _, body in payloads]
            raise SystemExit(f'{image_path}: non-identical ABL1 entries: {detail}')
        (rom_i, dir_i, entry_i, entry, readable), raw, body = payloads[0]
        signed_size = struct.unpack_from('<I', raw, 0x14)[0]
        dest = args.outdir / f'{name}.bin'
        dest.write_bytes(body)
        rows.append({
            'label': name,
            'image': str(image_path),
            'image_sha256': sha(image),
            'rom_index': rom_i,
            'directory_index': dir_i,
            'entry_index': entry_i,
            'entry_type': readable,
            'entry_version': entry.get_readable_version(),
            'matched_identical_entry_count': len(matches),
            'wrapper_bytes': HEADER,
            'ps1_compressed_flag': struct.unpack_from('<I', raw, 0x48)[0],
            'ps1_signed_size_field': signed_size,
            'ps1_zlib_size_field': struct.unpack_from('<I', raw, 0x54)[0],
            'ps1_uncompressed_size_field': struct.unpack_from('<I', raw, 0x50)[0],
            'extracted_wrapper_sha256': sha(raw),
            'body': str(dest),
            'body_bytes': len(body),
            'body_sha256': sha(body),
        })
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(rows, indent=2) + '\n')
    for row in rows:
        print(json.dumps(row))


if __name__ == '__main__':
    main()
