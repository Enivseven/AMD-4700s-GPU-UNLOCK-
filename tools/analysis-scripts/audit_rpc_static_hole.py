#!/usr/bin/env python3
"""Check static image bytes and decoded-PC coverage at the C03 RPC candidate."""
from pathlib import Path
import csv
import struct

ROOT = Path(__file__).resolve().parents[1]
IMAGES = {
    "4700S C03 0.46.D.0": ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin",
    "BC-250 BIOS3 0.58.6.0": ROOT / "extracted/smu/body-bc3/SMU_OFFCHIP_FW~0x8_0.58.6.0.body.bin",
}
START = 0x12000
INSTRUCTIONS = ROOT / "logs/xtensa/c03-smu046d-body.instructions.tsv"


def occurrences(data: bytes, pattern: bytes) -> list[int]:
    found, pos = [], 0
    while True:
        pos = data.find(pattern, pos)
        if pos < 0:
            return found
        found.append(pos)
        pos += 1


def main() -> None:
    for label, path in IMAGES.items():
        data = path.read_bytes()
        end = START
        while end < len(data) and data[end] == 0:
            end += 1
        print(f"{label}: static zero run {START:#x}..{end:#x} ({end-START:#x} bytes)")
        for value in (0x12000, 0x12080):
            hits = occurrences(data, struct.pack("<I", value))
            aligned = [x for x in hits if x % 4 == 0]
            print(f"  LE32 {value:#x}: {len(hits)} raw hit(s), aligned offsets {[hex(x) for x in aligned]}")
    rows = csv.DictReader(INSTRUCTIONS.open(), delimiter="\t")
    pcs = [int(row["address"], 16) for row in rows]
    for lo, hi in ((0x12000, 0x12048), (0x12080, 0x120a0)):
        print(f"C03 decoded instruction PCs in {lo:#x}..{hi:#x}: {sum(lo <= pc < hi for pc in pcs)}")


if __name__ == "__main__":
    main()
