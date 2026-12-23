#!/usr/bin/env python3
"""Read-only view of BC-250 P5 GFX PEI's six known AmdSetup slots.

Input must be the exact 0x8b5-byte AmdSetup variable payload extracted by the
operator. This does not parse NVRAM containers or write any data. Slot meanings
beyond their first-byte enable gate have not been established.
"""
import argparse
import hashlib
from pathlib import Path

EXPECTED_SIZE = 0x8B5
SLOT_OFFSETS = (0x789, 0x7BB, 0x7ED, 0x81F, 0x851, 0x883)
SLOT_SIZE = 0x32


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("payload", type=Path, help="raw AmdSetup variable payload")
    args = parser.parse_args()
    data = args.payload.read_bytes()
    if len(data) != EXPECTED_SIZE:
        parser.error(f"expected exactly {EXPECTED_SIZE:#x} bytes, got {len(data):#x}")
    print(f"file={args.payload}")
    print(f"size=0x{len(data):x}")
    print(f"sha256={hashlib.sha256(data).hexdigest()}")
    print("slot_offset\tenable_byte\tgate_interpretation\traw_0x32_bytes")
    for offset in SLOT_OFFSETS:
        record = data[offset:offset + SLOT_SIZE]
        enabled = record[0]
        interpretation = "dispatcher-equals-1" if enabled == 1 else "dispatcher-skips" if enabled == 0 else "noncanonical-value-check-runtime"
        print(f"0x{offset:03x}\t0x{enabled:02x}\t{interpretation}\t{record.hex()}")


if __name__ == "__main__":
    main()
