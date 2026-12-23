#!/usr/bin/env python3
"""Compare two offline SPI flash reads for size, byte identity and basic plausibility.

This tool only reads files. It never opens a programmer, SPI device, or hardware
interface. Matching hashes do not prove the reads came from the intended chip or
that the chip was correctly isolated from the board.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path


def describe(path: Path, expected_size: int | None) -> tuple[bytes, str, bool]:
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    uniform = bool(data) and (data.count(data[:1]) == len(data))
    print(f"{path}: size={len(data)} bytes sha256={digest}")
    if expected_size is not None and len(data) != expected_size:
        print(f"  ERROR: expected {expected_size} bytes", file=sys.stderr)
    if not data:
        print("  ERROR: empty image", file=sys.stderr)
    elif uniform:
        value = data[0]
        print(f"  ERROR: image contains only 0x{value:02x}", file=sys.stderr)
    return data, digest, uniform


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("read_a", type=Path, help="first offline flash-read file")
    parser.add_argument("read_b", type=Path, help="second independent flash-read file")
    parser.add_argument(
        "--expected-size",
        type=lambda value: int(value, 0),
        default=16 * 1024 * 1024,
        help="expected byte count (decimal or 0x-prefixed; default: 16 MiB)",
    )
    args = parser.parse_args()

    if args.expected_size <= 0:
        parser.error("--expected-size must be positive")
    if not args.read_a.is_file() or not args.read_b.is_file():
        parser.error("both inputs must be existing regular files")

    try:
        a, hash_a, uniform_a = describe(args.read_a, args.expected_size)
        b, hash_b, uniform_b = describe(args.read_b, args.expected_size)
    except OSError as exc:
        print(f"ERROR: cannot read input: {exc}", file=sys.stderr)
        return 2

    valid = (
        len(a) == args.expected_size
        and len(b) == args.expected_size
        and not uniform_a
        and not uniform_b
    )
    if hash_a != hash_b:
        mismatch_offsets: list[int] = []
        mismatch_count = 0
        for offset, (left, right) in enumerate(zip(a, b)):
            if left != right:
                mismatch_count += 1
                if len(mismatch_offsets) < 16:
                    mismatch_offsets.append(offset)
        if len(a) != len(b):
            mismatch_count += abs(len(a) - len(b))
            print(f"LENGTH MISMATCH: {len(a)} vs {len(b)} bytes")
        print(f"MISMATCH: {mismatch_count} differing byte(s)")
        if mismatch_offsets:
            print("first differing offsets: " + ", ".join(f"0x{x:x}" for x in mismatch_offsets))
        valid = False
    elif len(a) == len(b):
        print("MATCH: both files are byte-identical")
    else:
        print("MISMATCH: lengths differ")
        valid = False

    if valid:
        print("PASS: size, basic non-uniformity and byte identity checks passed")
        print("LIMIT: this does not prove correct chip selection, bus isolation, or dump validity")
        return 0
    print("FAIL: do not use these reads as a verified firmware baseline")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
