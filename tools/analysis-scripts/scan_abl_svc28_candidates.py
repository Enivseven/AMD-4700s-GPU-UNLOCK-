#!/usr/bin/env python3
"""Inventory halfword-aligned Thumb SVC #0x28 encodings in extracted ABL bodies.

This is a byte-level candidate scanner only. It does not prove executable reachability
or identify the PSP SVC receiver. Output rows preserve nearby bytes for validation.
"""
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
INPUTS = [ROOT / "extracted/psp/abl-full", ROOT / "extracted/psp/abl-all-full"]
OUTPUT = ROOT / "logs/abl/abl-svc28-census-all-stages.tsv"
rows = []
seen = set()
for directory in INPUTS:
    for path in sorted(directory.glob("*.bin")):
        blob = path.read_bytes()
        for offset in range(0, len(blob) - 1, 2):
            if blob[offset:offset + 2] != b"\x28\xdf":
                continue
            key = (path.name, offset)
            if key in seen:
                continue
            seen.add(key)
            rows.append({
                "file": str(path.relative_to(ROOT)),
                "bytes": len(blob),
                "offset": f"0x{offset:x}",
                "prefix16": blob[max(0, offset - 16):offset].hex(" "),
                "suffix16": blob[offset + 2:min(len(blob), offset + 18)].hex(" "),
                "note": "Thumb encoding candidate; validate in disassembly/control flow",
            })
with OUTPUT.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys(), delimiter="\t")
    writer.writeheader()
    writer.writerows(rows)
print(f"wrote {len(rows)} aligned 0x28df candidates to {OUTPUT.relative_to(ROOT)}")
