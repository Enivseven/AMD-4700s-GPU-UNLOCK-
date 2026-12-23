#!/usr/bin/env python3
"""Check whether the BIOS3 SMU PoC's HEX patch set changes its Q2 copy path."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEX = ROOT / "sources/bc250-smu-unlock/bc250_smu/patches.hex"


def parse_ihex(path: Path) -> list[tuple[int, bytes]]:
    base = 0
    result: list[tuple[int, bytes]] = []
    for line in path.read_text().splitlines():
        if not line.startswith(":"):
            continue
        count = int(line[1:3], 16)
        offset = int(line[3:7], 16)
        kind = int(line[7:9], 16)
        payload = bytes.fromhex(line[9:9 + count * 2])
        if kind == 2:
            base = int.from_bytes(payload, "big") << 4
        elif kind == 0:
            result.append((base + offset, payload))
    return sorted(result)


def overlaps(site: int, size: int, start: int, end: int) -> bool:
    return site < end and start < site + size


def main() -> None:
    patches = parse_ihex(HEX)
    targets = {
        "BIOS3 subcommand-0x23 loop": (0x3466C, 0x346F0),
        "BIOS3 four copy callbacks": (0x3A810, 0x3A836),
        "BIOS3 cleanup callback": (0x3A838, 0x3A83D),
    }
    print("patch_records", len(patches))
    for name, (start, end) in targets.items():
        hits = [(a, b) for a, b in patches if overlaps(a, len(b), start, end)]
        print(f"{name}\t{start:#x}-{end - 1:#x}\toverlaps={len(hits)}")
    print("patch_ranges")
    for address, payload in patches:
        print(f"{address:#07x}-{address + len(payload) - 1:#07x}\t{len(payload)} bytes")


if __name__ == "__main__":
    main()
