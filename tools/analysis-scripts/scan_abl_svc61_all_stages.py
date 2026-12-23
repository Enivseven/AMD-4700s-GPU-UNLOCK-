#!/usr/bin/env python3
"""Inventory aligned Thumb SVC #0x61 encodings in extracted ABL stage bodies.

This is a byte-pattern census, not a disassembler or reachability proof. It is
useful as a bounded negative check for the Cezanne ABL service ID only.
"""
from hashlib import sha256
from pathlib import Path
import csv
import sys

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "extracted/psp/abl-all-full"
OUTPUT = ROOT / "logs/abl/abl-svc61-all-stages.tsv"

rows = []
for path in sorted(INPUT.glob("*.bin")):
    data = path.read_bytes()
    hits = [off for off in range(0, len(data) - 1, 2)
            if data[off:off + 2] == b"\x61\xdf"]
    rows.append((path.name, len(data), sha256(data).hexdigest(),
                 ",".join(f"0x{x:x}" for x in hits) or "none"))

with OUTPUT.open("w", newline="") as f:
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    w.writerow(("image", "body_bytes", "body_sha256", "aligned_thumb_svc61_offsets"))
    w.writerows(rows)

print(f"wrote {OUTPUT.relative_to(ROOT)} ({len(rows)} bodies)")
for row in rows:
    print("\t".join(map(str, row)))
