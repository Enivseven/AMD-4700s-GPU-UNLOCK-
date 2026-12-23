#!/usr/bin/env python3
"""Compare a full offline 4700S SPI dump against preserved reference images.

This program reads files only. It never opens a hardware device, patches a
dump, or writes an output file. A matching saved image is not by itself a
recommendation or authorization to flash it.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_SIZE = 0x1000000

REFERENCES = (
    ("Dec 11 pre-GFX-mode 4700S read", ROOT / "originals/recovery-dec11-pre-gfxmode.bin"),
    ("Dec 11 GFX-mode candidate", ROOT / "captures/dec11-gfxmode/candidate.bin"),
    ("Dec 11 independent full-chip readback", ROOT / "captures/dec11-gfxmode/after.bin"),
    ("Dec 6 read1 backup", ROOT / "recovery-dec06/read1.bin"),
    ("public C03 update image", ROOT / "extracted/packages/4700s-c03/C03/C03"),
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def difference_summary(left: bytes, right: bytes) -> tuple[int, list[str]]:
    count = 0
    ranges: list[tuple[int, int]] = []
    start = previous = -1
    for offset, (a, b) in enumerate(zip(left, right)):
        if a == b:
            continue
        count += 1
        if start < 0:
            start = previous = offset
        elif offset == previous + 1:
            previous = offset
        else:
            ranges.append((start, previous + 1))
            start = previous = offset
    if start >= 0:
        ranges.append((start, previous + 1))

    rendered = [f"{lo:#08x}-{hi - 1:#08x} ({hi - lo} byte(s))" for lo, hi in ranges[:20]]
    if len(ranges) > 20:
        rendered.append(f"... {len(ranges) - 20} more ranges")
    return count, rendered


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dump", type=Path, help="path to an already acquired full-chip dump")
    args = parser.parse_args()

    dump_path = args.dump.expanduser().resolve()
    if not dump_path.is_file():
        raise SystemExit(f"ERROR: input is not a regular file: {dump_path}")
    dump = dump_path.read_bytes()
    if len(dump) != EXPECTED_SIZE:
        raise SystemExit(
            f"ERROR: {dump_path} is {len(dump):,} bytes; expected exactly {EXPECTED_SIZE:,} (16 MiB). "
            "No comparison performed."
        )

    print("READ-ONLY FILE COMPARISON; no hardware access and no output files written")
    print(f"input: {dump_path}")
    print(f"size: {len(dump):,} bytes")
    print(f"SHA-256: {sha256(dump)}")
    print("\nReference comparisons:")

    for label, path in REFERENCES:
        if not path.is_file():
            print(f"- {label}: unavailable at {path.relative_to(ROOT)}")
            continue
        reference = path.read_bytes()
        digest = sha256(reference)
        if len(reference) != len(dump):
            print(f"- {label}: {len(reference):,} bytes, SHA-256 {digest}; size differs")
            continue
        if dump == reference:
            print(f"- {label}: EXACT MATCH, SHA-256 {digest}")
            continue
        count, ranges = difference_summary(dump, reference)
        print(f"- {label}: {count:,} differing byte(s), SHA-256 {digest}")
        for item in ranges:
            print(f"    {item}")

    print("\nLimits: file equality does not prove which board/image is currently installed, "
          "that the board will POST, or that a firmware write is safe.")


if __name__ == "__main__":
    main()
