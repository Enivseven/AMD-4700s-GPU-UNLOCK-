#!/usr/bin/env python3
"""Locate selected GPU-related SMN address literals in archived SMU bodies.

Static byte scan only. A matching address is not proof that firmware accesses it.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BODY_DIR = ROOT / "extracted/smu/body"
TARGETS = {
    "global_b00c": 0x0900B00C,
    "global_b010": 0x0900B010,
    "global_b018": 0x0900B018,
    "global_b034": 0x0900B034,
    "local_b00c": 0x0100B00C,
    "local_b034": 0x0100B034,
}


def occurrences(data: bytes, needle: bytes) -> list[int]:
    result: list[int] = []
    start = 0
    while (offset := data.find(needle, start)) >= 0:
        result.append(offset)
        start = offset + 1
    return result


def main() -> None:
    for path in sorted(BODY_DIR.glob("*.body.bin")):
        data = path.read_bytes()
        hits = {
            name: occurrences(data, value.to_bytes(4, "little"))
            for name, value in TARGETS.items()
        }
        hits = {name: offsets for name, offsets in hits.items() if offsets}
        if hits:
            print(f"{path.name}\tsha256={hashlib.sha256(data).hexdigest()}")
            for name, offsets in hits.items():
                print(f"  {name}\t" + ",".join(f"{offset:#x}" for offset in offsets))


if __name__ == "__main__":
    main()
