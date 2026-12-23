#!/usr/bin/env python3
"""Scan extracted UEFI binary leaves for explicit GPU-disable/fuse strings.

String triage only: it scans ASCII and UTF-16LE printable runs, de-duplicates
identical byte payloads by SHA-256, and prints matches for manual follow-up.
"""
from __future__ import annotations
import argparse
import hashlib
import re
from pathlib import Path

PATTERNS = {
    "disable/fuse configuration": re.compile(r"\b(?:i?gpu|graphics|gfx)\b.{0,64}\b(?:disabl\w*|off|fuse\w*)\b|\b(?:disabl\w*|off|fuse\w*)\b.{0,64}\b(?:i?gpu|graphics|gfx)\b", re.I),
    "CU fuse helper": re.compile(r"GfxCuDownConfig|RLC_GC_FUSESTRAP|fused off", re.I),
}

def printable_runs(data: bytes, encoding: str) -> str:
    if encoding == "ascii":
        chars = ''.join(chr(b) if 0x20 <= b < 0x7f else '\n' for b in data)
    else:
        # Binary PE/TE payloads can place UTF-16 strings at either byte phase.
        runs = []
        for offset in (0, 1):
            chars = data[offset:].decode('utf-16le', errors='ignore')
            chars = ''.join(c if c.isprintable() and c not in '\r\t' else '\n' for c in chars)
            runs.append(chars)
        chars = '\n'.join(runs)
    return '\n'.join(line for line in chars.splitlines() if len(line) >= 4)

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('roots', nargs='+', type=Path, help='extracted UEFI trees to scan')
    args = ap.parse_args()
    seen: dict[str, list[Path]] = {}
    for root in args.roots:
        for path in root.rglob('body.bin'):
            # Ignore enclosing FV/volume copies; scan executable PE/TE module bodies.
            if not any(part.endswith(('PE32 image section', 'TE image section')) for part in path.parts):
                continue
            try:
                data = path.read_bytes()
            except OSError:
                continue
            digest = hashlib.sha256(data).hexdigest()
            seen.setdefault(digest, []).append(path)
    hits = 0
    for digest, paths in sorted(seen.items()):
        data = paths[0].read_bytes()
        text = printable_runs(data, 'ascii') + '\n' + printable_runs(data, 'utf-16le')
        found = [name for name, pattern in PATTERNS.items() if pattern.search(text)]
        if found:
            hits += 1
            snippets = [m.group(0) for pattern in PATTERNS.values() for m in pattern.finditer(text)]
            print(f"sha256={digest} size={len(data)} patterns={';'.join(found)} snippets={snippets!r}")
            for path in paths:
                print(f"  {path}")
    print(f"unique_payloads={len(seen)} matching_payloads={hits}")
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
