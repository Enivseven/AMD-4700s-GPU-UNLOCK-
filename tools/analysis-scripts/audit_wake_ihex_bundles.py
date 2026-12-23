#!/usr/bin/env python3
"""Independently parse and check the C03 and board-stock 046E wake bundles.

Read-only: validates Intel HEX syntax/checksums, segment addresses, and that the
bundle data equals the retained offline stub/payload/hook files. Does not execute
or apply any payload.
"""
from __future__ import annotations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLES = [
    (
        ROOT / "extracted/patch-candidates/board-stock-046e-rpc-volatile/wake-stage-sideband-clear-bundle",
        "wake_runtime_segments.hex",
        [
            (0x12000, ROOT / "extracted/patch-candidates/c03-rpc-volatile/rpc_stub.bin"),
            (0x12100, ROOT / "extracted/patch-candidates/board-stock-046e-rpc-volatile/wake-stage-sideband-clear-bundle/wake_stage_sideband.raw.bin"),
            (0x1BA62, ROOT / "extracted/patch-candidates/c03-rpc-volatile/hook.bin"),
        ],
    ),
    (
        ROOT / "extracted/patch-candidates/c03-rpc-volatile/wake-stage-sideband-clear-bundle",
        "c03_wake_runtime_segments.hex",
        [
            (0x12000, ROOT / "extracted/patch-candidates/c03-rpc-volatile/rpc_stub.bin"),
            (0x12100, ROOT / "extracted/patch-candidates/c03-rpc-volatile/wake-stage-sideband-clear/wake_stage_sideband.bin"),
            (0x1BA62, ROOT / "extracted/patch-candidates/c03-rpc-volatile/hook.bin"),
        ],
    ),
]


def parse(path: Path) -> dict[int, int]:
    memory: dict[int, int] = {}
    segment_base = 0
    saw_eof = False
    for number, line in enumerate(path.read_text().splitlines(), 1):
        if not line.startswith(":"):
            raise ValueError(f"{path}:{number}: missing colon")
        raw = bytes.fromhex(line[1:])
        length = raw[0]
        if len(raw) != length + 5 or sum(raw) & 0xFF:
            raise ValueError(f"{path}:{number}: bad record length/checksum")
        offset = int.from_bytes(raw[1:3], "big")
        kind = raw[3]
        payload = raw[4:4 + length]
        if kind == 0:
            start = segment_base + offset
            for i, value in enumerate(payload):
                address = start + i
                if address in memory:
                    raise ValueError(f"{path}:{number}: overlapping address {address:#x}")
                memory[address] = value
        elif kind == 1:
            saw_eof = True
            break
        elif kind == 2:
            if length != 2:
                raise ValueError(f"{path}:{number}: invalid segment-base record")
            segment_base = int.from_bytes(payload, "big") << 4
        else:
            raise ValueError(f"{path}:{number}: unexpected record type {kind}")
    if not saw_eof:
        raise ValueError(f"{path}: missing EOF record")
    return memory


def main() -> None:
    for directory, name, segments in BUNDLES:
        bundle = directory / name
        memory = parse(bundle)
        expected_addresses: set[int] = set()
        for start, source in segments:
            data = source.read_bytes()
            expected_addresses.update(range(start, start + len(data)))
            actual = bytes(memory.get(start + i, -1) for i in range(len(data)))
            if actual != data:
                raise SystemExit(f"{bundle}: segment at {start:#x} differs from {source}")
        if set(memory) != expected_addresses:
            extra = sorted(set(memory) - expected_addresses)
            missing = sorted(expected_addresses - set(memory))
            raise SystemExit(f"{bundle}: address set differs; extra={extra[:4]}, missing={missing[:4]}")
        sizes = ", ".join(f"{start:#x}+{len(source.read_bytes()):#x}" for start, source in segments)
        print(f"{name}: valid checksums, exact segments [{sizes}], {len(memory)} bytes")


if __name__ == "__main__":
    main()
