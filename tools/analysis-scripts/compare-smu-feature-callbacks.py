#!/usr/bin/env python3
"""Compare 64-entry callback-pointer tables in stripped Xtensa SMU payloads.

The table start is supplied explicitly. In the current C0A/P5 analyses, the
firmware code loads a global state/table base from an l32r literal and indexes
callback pointers at base + 0x10 + 4*feature_index.
"""
import argparse
import struct
from pathlib import Path


def read_table(path: Path, base: int, count: int):
    data = path.read_bytes()
    if base < 0 or base + count * 4 > len(data):
        raise ValueError(f"table at {base:#x} does not fit in {path} ({len(data):#x} bytes)")
    return [struct.unpack_from("<I", data, base + 4 * i)[0] for i in range(count)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("firmware_a", type=Path)
    ap.add_argument("--base-a", type=lambda x: int(x, 0), required=True)
    ap.add_argument("--label-a", required=True)
    ap.add_argument("firmware_b", type=Path)
    ap.add_argument("--base-b", type=lambda x: int(x, 0), required=True)
    ap.add_argument("--label-b", required=True)
    ap.add_argument("--count", type=int, default=64)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    a = read_table(args.firmware_a, args.base_a, args.count)
    b = read_table(args.firmware_b, args.base_b, args.count)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w") as f:
        f.write(f"index\t{args.label_a}\t{args.label_b}\tmatch\n")
        for i, (pa, pb) in enumerate(zip(a, b)):
            f.write(f"{i}\t{pa:#010x}\t{pb:#010x}\t{'yes' if pa == pb else 'no'}\n")
    print(f"wrote {args.count} callback pointers to {args.output}")


if __name__ == "__main__":
    main()
