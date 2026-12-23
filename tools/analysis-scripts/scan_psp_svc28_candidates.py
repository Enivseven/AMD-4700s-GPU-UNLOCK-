#!/usr/bin/env python3
"""Inventory Thumb SVC #0x28 encodings in extracted PSP payload candidates.

This is a byte-level census, not proof of executable code or handler reachability.
It excludes whole BIOS containers and scans named PSP/ABL payload files only.
"""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

ROOT = Path(__file__).resolve().parents[1]
PSP = ROOT / "extracted" / "psp"
OUT = ROOT / "logs" / "abl" / "psp-svc28-census.tsv"
PREFIXES = (
    "ABL",
    "PSP_FW",
    "PSP_BOOT_TIME_TRUSTLETS",
    "DRIVER_ENTRIES",
    "DEBUG_UNLOCK",
    "SEC_DBG_PUBLIC_KEY",
)
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
rows: list[dict[str, str | int]] = []
scanned = 0
unique_hashes: set[str] = set()

for path in sorted(PSP.rglob("*")):
    if not path.is_file() or not path.name.startswith(PREFIXES):
        continue
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    unique_hashes.add(digest)
    scanned += 1
    for off in range(0, len(data) - 1, 2):
        # Thumb SVC #imm8 encodes as 0xDFxx in little-endian byte order.
        if data[off + 1] != 0xDF or data[off] != 0x28:
            continue
        insns = list(md.disasm(data[off:off + 2], off))
        if not insns:
            continue
        rows.append({
            "file": str(path.relative_to(ROOT)),
            "size": len(data),
            "sha256": digest,
            "offset": f"0x{off:x}",
            "instruction": f"{insns[0].mnemonic} {insns[0].op_str}".strip(),
            "prefix8": data[max(0, off - 8):off].hex(" "),
            "suffix8": data[off + 2:min(len(data), off + 10)].hex(" "),
        })

OUT.parent.mkdir(parents=True, exist_ok=True)
with OUT.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=(
        "file", "size", "sha256", "offset", "instruction", "prefix8", "suffix8"
    ), delimiter="\t")
    writer.writeheader()
    writer.writerows(rows)

print(f"PSP payload files scanned: {scanned} ({len(unique_hashes)} unique hashes)")
print(f"aligned Thumb SVC #0x28 encodings: {len(rows)}")
print(f"output: {OUT.relative_to(ROOT)}")
for row in rows:
    print(f"{row['file']} {row['offset']} {row['instruction']}")
