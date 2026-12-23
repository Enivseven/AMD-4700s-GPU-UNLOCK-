#!/usr/bin/env python3
"""Bounded static reference audit for the 046E PMFW bit-2 settings path.

This checks decoded direct CALL8 references and raw little-endian pointer-like
occurrences in the extracted body. It does not resolve computed callbacks or
prove runtime reachability.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
INSN = ROOT / "logs/xtensa/board-smu046e-body.instructions.tsv"
BODY = ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.E.0.body.bin"
TARGETS = (0x296E8, 0x2973C, 0x29764, 0x29790, 0x297E0, 0x29838,
           0x29A8, 0x29D0)

rows = []
for line in INSN.read_text().splitlines()[1:]:
    fields = line.split("\t")
    if len(fields) < 3:
        continue
    try:
        rows.append((int(fields[0], 16), fields[2]))
    except ValueError:
        continue

blob = BODY.read_bytes()
print("046E body direct-call and raw pointer-reference audit")
print(f"instructions={INSN.relative_to(ROOT)}")
print(f"body={BODY.relative_to(ROOT)} bytes={len(blob)}")
for target in TARGETS:
    calls = [(addr, insn) for addr, insn in rows
             if re.search(rf"\bcall\w*\s+0x0*{target:x}\b", insn)]
    needle = target.to_bytes(4, "little")
    offsets = []
    start = 0
    while True:
        pos = blob.find(needle, start)
        if pos < 0:
            break
        offsets.append(pos)
        start = pos + 1
    print(f"target=0x{target:08x} direct_calls="
          f"{','.join(f'0x{x:06x}' for x, _ in calls) or 'none'} "
          f"raw_u32le_offsets="
          f"{','.join(f'0x{x:06x}' for x in offsets) or 'none'}")
