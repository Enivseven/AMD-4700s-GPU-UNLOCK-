#!/usr/bin/env python3
"""Check whether selected 4800S GC-adjacent helpers have static references.

This is a byte-level pointer scan, not a proof of runtime unreachability. It
looks for exact little-endian 32-bit code addresses anywhere in the extracted
SMU body, including unaligned offsets, and prints the nearby callback table
entries observed around the relevant callx dispatchers.
"""
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
BODY = ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.4D.D.0.body.bin"
TARGETS = (0x27E58, 0x281F4)
TABLES = {
    # L32R-resolved arrays used by indirect calls in 0x27a88/0x27b40.
    0x12AC0: 8,
    0x12AE0: 8,
    0x12B00: 8,
}


def main() -> None:
    body = BODY.read_bytes()
    print(f"body={BODY.relative_to(ROOT)} bytes={len(body)}")
    for target in TARGETS:
        needle = struct.pack("<I", target)
        offsets = []
        start = 0
        while True:
            found = body.find(needle, start)
            if found < 0:
                break
            offsets.append(found)
            start = found + 1
        print(f"target=0x{target:05x} exact_u32_offsets=" +
              (",".join(f"0x{x:x}" for x in offsets) if offsets else "none"))

    print("callback tables (little-endian words):")
    for base, count in TABLES.items():
        entries = []
        for i in range(count):
            value = struct.unpack_from("<I", body, base + 4 * i)[0]
            entries.append(f"0x{value:05x}")
        print(f"  0x{base:05x}: " + ", ".join(entries))


if __name__ == "__main__":
    main()
