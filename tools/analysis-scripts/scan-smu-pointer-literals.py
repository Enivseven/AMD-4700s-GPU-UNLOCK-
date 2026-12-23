#!/usr/bin/env python3
"""Find little-endian 32-bit pointer constants in stripped Xtensa SMU payloads."""
import argparse
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("firmware", type=Path)
    ap.add_argument("pointer", type=lambda x: int(x, 0))
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    if not 0 <= args.pointer <= 0xffffffff:
        ap.error("pointer must fit in 32 bits")
    data = args.firmware.read_bytes()
    needle = args.pointer.to_bytes(4, "little")
    positions = []
    start = 0
    while (pos := data.find(needle, start)) >= 0:
        positions.append(pos)
        start = pos + 1
    lines = ["file_offset\tpointer_value"] + [f"{pos:#010x}\t{args.pointer:#010x}" for pos in positions]
    output = "\n".join(lines) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output)
    else:
        print(output, end="")
    print(f"found {len(positions)} occurrence(s) of {args.pointer:#x} in {args.firmware}")


if __name__ == "__main__":
    main()
