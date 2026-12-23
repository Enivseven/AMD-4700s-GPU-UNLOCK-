#!/usr/bin/env python3
"""Legacy wrapper-inclusive extract; also retains the trailing signature bytes.

Use extract-ps1-body.py for signature- and header-validated Ghidra input.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

HEADER_SIZE = 0x100
MAGIC_OFFSET = 0x10
MAGIC = b'$PS1'


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('output_dir', type=Path)
parser.add_argument('images', nargs='+', type=Path)
args = parser.parse_args()
args.output_dir.mkdir(parents=True, exist_ok=True)
manifest = []
for image in args.images:
    raw = image.read_bytes()
    if len(raw) < HEADER_SIZE or raw[MAGIC_OFFSET:MAGIC_OFFSET + len(MAGIC)] != MAGIC:
        raise SystemExit(f'{image}: missing expected PSP SMU header magic at {MAGIC_OFFSET:#x}')
    payload = raw[HEADER_SIZE:]
    out_name = re.sub(r'[^A-Za-z0-9_.-]+', '_', image.name) + '.trim.bin'
    out_path = args.output_dir / out_name
    out_path.write_bytes(payload)
    record = {
        'source': str(image), 'source_bytes': len(raw), 'source_sha256': sha256(raw),
        'header_bytes_stripped': HEADER_SIZE, 'header_magic': MAGIC.decode('ascii'),
        'payload_bytes': len(payload), 'payload_sha256': sha256(payload),
        'payload_first_16': payload[:16].hex(), 'output': str(out_path),
    }
    manifest.append(record)
    print(json.dumps(record, sort_keys=True))
manifest_path = args.output_dir / 'extract-manifest.json'
manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
