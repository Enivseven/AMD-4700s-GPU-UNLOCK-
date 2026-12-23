#!/usr/bin/env python3
"""Apply the verified 7-byte AMD 4700S C03 BIOS patch:
  - Exposes integrated GPU PCI ID 1002:13fd (NBIO profile bypass)
  - Sets high UMA mode (256 MiB) in APCB with updated checksum

Leaves the board NVRAM region (0x000000-0x01ffff) untouched from the stock
official C03 image so the output contains zero board-specific variables.
"""

import argparse
import hashlib
import sys
from pathlib import Path

EXPECTED_STOCK_SHA256 = (
    "a64569287b437b798700c3d53376d0749e655dd6b4c12952c0fa9ec206b7a923"
)
EXPECTED_SIZE = 16 * 1024 * 1024  # 16 MiB

PATCHES = [
    # (offset, expected_orig_byte, new_byte, description)
    (0xAB1010, 0x42, 0x40, "APCB checksum byte (adjusted for +2 sum delta)"),
    (0xAB1460, 0x00, 0x01, "UMA mode = 1 (high UMA)"),
    (0xAB1462, 0x00, 0x01, "UMA size = 1 (256 MiB)"),
    (0xE2A2DA, 0x75, 0xEB, "NBIO PCI exposure patch (jnz -> jmp)"),
    (0xE308F6, 0x0F, 0x90, "NBIO PCI exposure patch (setz cl -> nop 1/3)"),
    (0xE308F7, 0x94, 0x90, "NBIO PCI exposure patch (setz cl -> nop 2/3)"),
    (0xE308F8, 0xC1, 0x90, "NBIO PCI exposure patch (setz cl -> nop 3/3)"),
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Patch stock AMD 4700S C03 BIOS (16 MiB) for 256 MiB high UMA + PCI 1002:13fd."
    )
    parser.add_argument("input", type=Path, help="Path to stock official C03 BIOS image (16 MiB)")
    parser.add_argument("output", type=Path, help="Path to write patched BIOS image")
    args = parser.parse_args()

    raw = bytearray(args.input.read_bytes())
    if len(raw) != EXPECTED_SIZE:
        print(f"ERROR: expected {EXPECTED_SIZE} bytes, got {len(raw)}", file=sys.stderr)
        return 1

    in_hash = sha256_bytes(raw)
    if in_hash != EXPECTED_STOCK_SHA256:
        print(
            f"ERROR: stock C03 SHA-256 mismatch!\n"
            f"  got:      {in_hash}\n"
            f"  expected: {EXPECTED_STOCK_SHA256}",
            file=sys.stderr,
        )
        return 1

    for offset, expected, new_val, desc in PATCHES:
        actual = raw[offset]
        if actual != expected:
            print(
                f"ERROR: byte mismatch at 0x{offset:06x}: got 0x{actual:02x}, expected 0x{expected:02x}",
                file=sys.stderr,
            )
            return 1
        raw[offset] = new_val
        print(f"PATCH 0x{offset:06x}: 0x{expected:02x} -> 0x{new_val:02x}  ({desc})")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(raw)
    out_hash = sha256_bytes(raw)
    print(f"\nWrote {len(raw)} bytes to {args.output}")
    print(f"Input  SHA-256: {in_hash}")
    print(f"Output SHA-256: {out_hash}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
