#!/usr/bin/env python3
"""Offline exact-byte scan of acquired UEFI images and selected extracted modules.

This is a triage scan only: matches may be data, padding, compressed content, or
unrelated immediate values. It cannot establish execution or rule out computed
addresses, encrypted/compressed payloads, or alternate encodings.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOTS = (Path("extracted/uefi"), Path("extracted/modules"))
NEEDLES = {
    "SMN_0100b00c_LE": bytes.fromhex("0c b0 00 01"),
    "SMN_0100b034_LE": bytes.fromhex("34 b0 00 01"),
    "fabric_0900b00c_LE": bytes.fromhex("0c b0 00 09"),
    "fabric_0900b034_LE": bytes.fromhex("34 b0 00 09"),
    "handshake_75767570_LE": bytes.fromhex("70 75 76 75"),
    "SMN_0100b00c_BE": bytes.fromhex("01 00 b0 0c"),
    "SMN_0100b034_BE": bytes.fromhex("01 00 b0 34"),
    "fabric_0900b00c_BE": bytes.fromhex("09 00 b0 0c"),
    "fabric_0900b034_BE": bytes.fromhex("09 00 b0 34"),
    "handshake_75767570_BE": bytes.fromhex("75 76 75 70"),
}


def files() -> list[Path]:
    candidates: list[Path] = []
    for root in ROOTS:
        if not root.exists():
            continue
        if root.name == "uefi":
            candidates.extend(
                p for p in root.iterdir()
                if p.is_file() and p.suffix.lower() in {".fd", ".rom"}
            )
        else:
            candidates.extend(p for p in root.rglob("*") if p.is_file())
    seen: set[str] = set()
    unique: list[Path] = []
    for path in sorted(candidates):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest not in seen:
            seen.add(digest)
            unique.append(path)
    return unique


def main() -> None:
    paths = files()
    print(f"unique files scanned: {len(paths)}")
    for label, needle in NEEDLES.items():
        hits: list[tuple[Path, int, str]] = []
        for path in paths:
            data = path.read_bytes()
            start = 0
            while (offset := data.find(needle, start)) >= 0:
                hits.append((path, offset, hashlib.sha256(data).hexdigest()))
                start = offset + 1
        print(f"\n{label}: {len(hits)} hit(s)")
        for path, offset, digest in hits:
            print(f"{path}\t0x{offset:x}\tsha256={digest}")


if __name__ == "__main__":
    main()
