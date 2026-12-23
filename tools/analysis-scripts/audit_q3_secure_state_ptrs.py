#!/usr/bin/env python3
"""Resolve static Q3:0x2b/0x2c shared-state pointers in archived SMU images."""
from __future__ import annotations

import json
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUEUE_DIR = ROOT / "logs/xtensa"
BODY_DIR = ROOT / "extracted/smu/body"
IMAGES = [
    ("BC P5 0.58.7.1", "bc250-smu0587", "bc250-smu0587-queues.json", "SMU_OFFCHIP_FW~0x8_0.58.7.1.body.bin"),
    ("4700S board 0.46.E.0", "board-smu046e", "board-smu046e-queues.json", "SMU_OFFCHIP_FW~0x8_0.46.E.0.body.bin"),
    ("4700S C03 0.46.D.0", "c03-smu046d", "c03-smu046d-queues.json", "SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin"),
    ("4700S C06 0.46.10.0", "c06-smu04610", "c06-smu04610-queues.json", "SMU_OFFCHIP_FW~0x8_0.46.10.0.body.bin"),
    ("4700S C07 0.46.11.0", "c07-smu04611", "c07-smu04611-queues.json", "SMU_OFFCHIP_FW~0x8_0.46.11.0.body.bin"),
    ("4700S C0A 0.46.12.0", "c0a-smu04612", "c0a-smu04612-queues.json", "SMU_OFFCHIP_FW~0x8_0.46.12.0.body.bin"),
]


def functions(base: str) -> list[tuple[int, int]]:
    rows = []
    for line in (QUEUE_DIR / f"{base}-body.functions.tsv").read_text().splitlines()[1:]:
        fields = line.split("\t")
        if len(fields) >= 3:
            rows.append((int(fields[0], 16), int(fields[2])))
    return rows


def state_pointer(base: str, queue_json: str, body_name: str, message: int) -> tuple[int, int, int]:
    doc = json.loads((QUEUE_DIR / queue_json).read_text())
    entry = next(e for q in doc["queues"] if q["queue_id"] == 3 for e in q["entries"] if e["message_id"] == message)
    start = entry["handler"]
    funcs = functions(base)
    end = next(addr for addr, _ in funcs if addr > start)
    body = (BODY_DIR / body_name).read_bytes()
    pattern = re.compile(r"l32r a(?:8|11), 0x([0-9a-fA-F]+)")
    hits = []
    for line in (QUEUE_DIR / f"{base}-body.instructions.tsv").read_text().splitlines()[1:]:
        fields = line.split("\t")
        addr, asm = int(fields[0], 16), fields[2]
        if start <= addr < end:
            match = pattern.search(asm)
            if match:
                literal_off = int(match.group(1), 16)
                pointer = struct.unpack_from("<I", body, literal_off)[0]
                hits.append((literal_off, pointer))
    if len(hits) != 1:
        raise ValueError(f"expected one state pointer in Q3:{message:02x} handler for {base}; got {hits}")
    return start, *hits[0]


def main() -> None:
    print("# Q3 secure SMN helper shared-state pointer audit")
    print("Offline static L32R resolution; no mailbox invocation. Q3:0x2b stores the host-supplied SMN address at pointer+4; Q3:0x2c reads it back as the target for the write helper.")
    print("\n| Firmware | Q3:2B / Q3:2C handler | L32R literals | pointed state base | effective address slot (+4) | shared pointer in Q3:2C |")
    print("|---|---:|---:|---:|---:|---:|")
    for label, base, qjson, body in IMAGES:
        handler_b, lit_b, ptr_b = state_pointer(base, qjson, body, 0x2B)
        handler_c, lit_c, ptr_c = state_pointer(base, qjson, body, 0x2C)
        if ptr_b != ptr_c:
            raise ValueError(f"Q3:2b/2c state mismatch in {label}: {ptr_b:#x} != {ptr_c:#x}")
        print(f"| {label} | `{handler_b:#x}` / `{handler_c:#x}` | `{lit_b:#x}` / `{lit_c:#x}` | `{ptr_b:#x}` | `{ptr_b + 4:#x}` | `{ptr_c:#x}` |")
    print("\nThis state pointer is separate from the BC unlock's proposed transfer-table pointer cell and key scratch address. It only confirms the secure write helper's address latch is relocated across firmware builds. It says nothing about unlock success, access checks, target address-space translation, or graphics startup.")


if __name__ == "__main__":
    main()
