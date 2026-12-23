#!/usr/bin/env python3
"""Read-only classifier for an externally acquired 4700S SPI dump.

This compares a file on disk with preserved reference images. It never opens a
flash programmer or device and never writes to the input or reference images.
An exact match identifies byte equality with an archive file only; it does not
prove the identity of the chip that was read or that a firmware image is safe
to program.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REFERENCES = (
    ("last-known-booting board dump (reported)", "recovery-dec06/read1.bin"),
    ("Dec 6 saved readback", "recovery-dec06/NOW1.ROM"),
    ("constructed 512 MiB UMA candidate", "recovery-dec06/AFTER.ROM"),
    ("factory image", "recovery-dec06/board-stock.bin"),
    ("Dec 11 pre-write board dump", "originals/recovery-dec11-pre-gfxmode.bin"),
    ("Dec 11 post-write readback", "captures/dec11-gfxmode/after.bin"),
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def difference_summary(left: bytes, right: bytes) -> tuple[int, int, list[int]]:
    """Return differing bytes, changed runs, and up to 16 initial offsets."""
    count = runs = 0
    offsets: list[int] = []
    in_run = False
    for offset, (a, b) in enumerate(zip(left, right)):
        differs = a != b
        if differs:
            count += 1
            if len(offsets) < 16:
                offsets.append(offset)
            if not in_run:
                runs += 1
        in_run = differs
    return count, runs, offsets


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dump", type=Path, help="offline dump file to classify")
    parser.add_argument(
        "--reference", action="append", type=Path, default=[],
        help="additional reference image; repeatable (built-in archived images are always included)",
    )
    parser.add_argument(
        "--expected-size", type=lambda value: int(value, 0), default=16 * 1024 * 1024,
        help="expected byte count (decimal or 0x-prefixed; default: 16 MiB)",
    )
    args = parser.parse_args()
    if args.expected_size <= 0:
        parser.error("--expected-size must be positive")
    if not args.dump.is_file():
        parser.error("dump must be an existing regular file")

    try:
        dump = args.dump.read_bytes()
    except OSError as exc:
        parser.error(f"cannot read dump: {exc}")
    print(f"DUMP {args.dump}: {len(dump)} bytes sha256={sha256(dump)}")
    if len(dump) != args.expected_size:
        print(f"ERROR: expected {args.expected_size} bytes; refusing to compare")
        return 2
    if not dump or dump.count(dump[:1]) == len(dump):
        print("ERROR: dump is empty or uniform; refusing to classify")
        return 2

    references: list[tuple[str, Path]] = [
        (label, ROOT / relative) for label, relative in DEFAULT_REFERENCES
    ]
    references.extend((f"user reference {path}", path) for path in args.reference)
    results: list[tuple[int, int, str, Path, list[int]]] = []
    exact: list[tuple[str, Path]] = []
    for label, path in references:
        if not path.is_file():
            print(f"SKIP {label}: missing {path}")
            continue
        try:
            reference = path.read_bytes()
        except OSError as exc:
            print(f"SKIP {label}: cannot read {path}: {exc}")
            continue
        digest = sha256(reference)
        if reference == dump:
            exact.append((label, path))
            print(f"EXACT {label}: {path} sha256={digest}")
            continue
        if len(reference) != len(dump):
            print(f"SIZE-MISMATCH {label}: {path} {len(reference)} bytes sha256={digest}")
            continue
        changed, runs, offsets = difference_summary(dump, reference)
        results.append((changed, runs, label, path, offsets))

    if exact:
        print("RESULT: dump is byte-identical to one or more archived reference files.")
    elif results:
        changed, runs, label, path, offsets = min(results, key=lambda row: row[0])
        print(f"CLOSEST {label}: {path}")
        print(f"  {changed} differing byte positions in {runs} contiguous runs")
        print("  first offsets: " + ", ".join(f"0x{x:x}" for x in offsets))
        print("RESULT: no exact reference match.")
    else:
        print("RESULT: no comparable reference image was available.")
    print("LIMIT: archival resemblance is not a POST test or a recommendation to flash.")
    print("LIMIT: matching dump files do not establish chip selection, isolation, or read quality.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
