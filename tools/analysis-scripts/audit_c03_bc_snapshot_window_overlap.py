#!/usr/bin/env python3
"""Audit exact C03 literal references to BC-P5 snapshot MMIO windows.

This is a static bytecode/literal scan. It reports exact base-address matches
and memory offsets used by the referencing C03 function. It does not infer
semantic equivalence from numerical overlap.
"""
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parents[1]
BODY = ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin"
LISTING = ROOT / "logs/xtensa/c03-smu046d-body.instructions.tsv"
FUNCTIONS = ROOT / "logs/xtensa/c03-smu046d-body.functions.tsv"
OUTPUT = ROOT / "logs/xtensa/c03-bc-snapshot-window-overlap.tsv"
BC_WINDOWS = (0x01109A00, 0x0110A200, 0x0110A600, 0x0110AA00,
              0x01130600, 0x01132E00)


def main():
    body = BODY.read_bytes()
    functions = []
    for line in FUNCTIONS.read_text().splitlines()[1:]:
        address, name, size = line.split("\t")
        functions.append((int(address, 16), int(size), name))
    functions.sort()

    rows = []
    for line in LISTING.read_text().splitlines()[1:]:
        address, _length, insn = line.split("\t", 2)
        match = re.match(r"l32r\s+\w+,\s*0x([0-9a-fA-F]+)", insn)
        if not match:
            continue
        pc = int(address, 16)
        literal_offset = int(match.group(1), 16)
        if literal_offset + 4 > len(body):
            continue
        value = struct.unpack_from("<I", body, literal_offset)[0]
        if value not in BC_WINDOWS:
            continue
        owner = next(((start, size, name) for start, size, name in reversed(functions)
                      if start <= pc < start + size), (0, 0, "unknown"))
        start, size, name = owner
        rows.append((pc, value, start, size, name))

    output = ["c03_l32r_site\tresolved_literal\tfunction_start\tfunction_bytes\tfunction_name"]
    output.extend(f"0x{pc:05x}\t0x{value:08x}\t0x{start:05x}\t{size}\t{name}"
                  for pc, value, start, size, name in rows)
    OUTPUT.write_text("\n".join(output) + "\n")
    print(f"C03 exact references to BC snapshot-window bases: {len(rows)}")
    for pc, value, start, size, name in rows:
        print(f"  {value:#010x} at {pc:#07x} in {name} ({start:#07x}, {size} bytes)")
    print(f"TSV: {OUTPUT.relative_to(ROOT)}")
    print("No semantic equivalence is inferred from matching numeric addresses.")


if __name__ == "__main__":
    main()
