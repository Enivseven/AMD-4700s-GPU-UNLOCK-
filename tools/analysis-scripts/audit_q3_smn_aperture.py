#!/usr/bin/env python3
"""Statically verify the shared SMN aperture used by Q3 secure read/write helpers."""
from __future__ import annotations

import struct
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTR = ROOT / "logs/xtensa"
BODIES = ROOT / "extracted/smu/body"
IMAGES = [
    ("BC P5 0.58.7.1", "bc250-smu0587", "0.58.7.1"),
    ("4700S board 0.46.E.0", "board-smu046e", "0.46.E.0"),
    ("4700S C03 0.46.D.0", "c03-smu046d", "0.46.D.0"),
    ("4700S C06 0.46.10.0", "c06-smu04610", "0.46.10.0"),
    ("4700S C07 0.46.11.0", "c07-smu04611", "0.46.11.0"),
    ("4700S C0A 0.46.12.0", "c0a-smu04612", "0.46.12.0"),
]


def disassembly(base: str) -> list[tuple[int, str]]:
    rows = []
    for line in (INSTR / f"{base}-body.instructions.tsv").read_text().splitlines()[1:]:
        addr, _, asm = line.split("\t", 2)
        rows.append((int(addr, 16), asm))
    return rows


def function(rows: list[tuple[int, str]], start: int, end: int) -> list[str]:
    return [asm for addr, asm in rows if start <= addr < end]


def u32(body: bytes, offset: int) -> int:
    return struct.unpack_from("<I", body, offset)[0]


def queue_handler(base: str, message: int) -> tuple[int, list[str]]:
    doc = json.loads((INSTR / f"{base}-queues.json").read_text())
    entry = next(e for q in doc["queues"] if q["queue_id"] == 3 for e in q["entries"] if e["message_id"] == message)
    start = entry["handler"]
    funcs = []
    for line in (INSTR / f"{base}-body.functions.tsv").read_text().splitlines()[1:]:
        fields = line.split("\t")
        if fields and fields[0]:
            funcs.append(int(fields[0], 16))
    end = next(addr for addr in funcs if addr > start)
    return start, [asm for addr, asm in disassembly(base) if start <= addr < end]


def main() -> None:
    print("# Q3 secure SMN address-window audit")
    print("Static code/data evidence only. BC community source calls Q3:0x2a/0x2b/0x2c secure SMN read/address-latch/write operations.")
    print("\n| Firmware | Q3:2A→read helper | Q3:2C→write helper | address mask | SMN window register | aperture base | scratch base | page for local 0x0100b00c/34 | aperture offsets | page for fabric candidate 0x0900b00c/34 | aperture offsets |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    ref_read = ref_write = None
    for label, base, version in IMAGES:
        rows = disassembly(base)
        body = (BODIES / f"SMU_OFFCHIP_FW~0x8_{version}.body.bin").read_bytes()
        read = function(rows, 0x29F8, 0x2A74)
        write = function(rows, 0x2A74, 0x2AF0)
        _, handler_read = queue_handler(base, 0x2A)
        _, handler_write = queue_handler(base, 0x2C)
        if (
            "call8 0x000029f8" not in handler_read
            or "movi.n a12, 0x2" not in handler_read
            or "call8 0x00002a74" not in handler_write
            or "movi.n a13, 0x2" not in handler_write
        ):
            raise ValueError(f"Q3 handler-to-aperture-helper call missing in {label}")
        if not read or not write or len(read) != 46 or len(write) != 46:
            raise ValueError(f"unexpected helper bounds/instruction counts in {label}: read={len(read)}, write={len(write)}")
        if ref_read is None:
            ref_read, ref_write = [x.split()[0] for x in read], [x.split()[0] for x in write]
        if [x.split()[0] for x in read] != ref_read or [x.split()[0] for x in write] != ref_write:
            raise ValueError(f"read/write helper opcode shape differs in {label}")
        if not any(x == "l32i a2, a2, 0x80" for x in read):
            raise ValueError(f"32-bit read through aperture not found in {label}")
        if not any(x == "s32i a4, a14, 0x80" for x in write):
            raise ValueError(f"32-bit write through aperture not found in {label}")
        mask, state, window = (u32(body, o) for o in (0x0BD8, 0x0D30, 0x0D34))
        if mask != 0xFFFFF or window + 0x80 != 0x02C00000:
            raise ValueError(f"unexpected mask/window constants in {label}: {mask:#x}, {window:#x}")
        # Both helpers also set the active 1 MiB SMN page from the full
        # 64-bit target via SAR=20 and SRC, then write its low 16 bits to
        # the aperture selector. This is why high address bits do not alias.
        if not any(x == "l32r a11, 0x00000d38" for x in read):
            raise ValueError(f"{label}: read helper lacks SMN page selector")
        if not any(x == "l32r a11, 0x00000d38" for x in write):
            raise ValueError(f"{label}: write helper lacks SMN page selector")
        if not all(x in read for x in ("ssai 0x14", "src a12, a2, a3", "s16i a12, a1, 0x0", "s32i.n a8, a11, 0x0")):
            raise ValueError(f"{label}: read helper page selection sequence differs")
        if not all(x in write for x in ("ssai 0x14", "src a12, a2, a3", "s16i a12, a1, 0x0", "s32i.n a8, a11, 0x0")):
            raise ValueError(f"{label}: write helper page selection sequence differs")
        selector = u32(body, 0x0D38)
        if selector != 0x03220038:
            raise ValueError(f"{label}: unexpected dynamic page selector {selector:#x}")
        local_page = (0x0100B00C >> 20) & 0xFFFF
        local_a, local_b = 0x0100B00C & mask, 0x0100B034 & mask
        fabric_page = (0x0900B00C >> 20) & 0xFFFF
        fabric_a, fabric_b = 0x0900B00C & mask, 0x0900B034 & mask
        print(f"| {label} | `0x29f8` | `0x2a74` | `{mask:#x}` | `{selector:#x}` | `{window + 0x80:#x}` | `{state:#x}` | `{local_page:#x}` | `{window + 0x80 + local_a:#x}` / `{window + 0x80 + local_b:#x}` | `{fabric_page:#x}` | `{window + 0x80 + fabric_a:#x}` / `{window + 0x80 + fabric_b:#x}` |")
    print("\nThe shared helper treats its 64-bit target as a global SMN address: it derives `page = target >> 20`, writes that page ID to the dedicated aperture-map slot `0x03220038` (slot 0x1c), then accesses `0x02c00000 + (target & 0xfffff)`. The BC Q3:0x98 source independently spells out the same operation: its `arg` is the target, `page` is written to `0x03220000 + 0x1c*2`, and the access uses local aperture slot 0x1c. This dynamic slot is distinct from the PMFW-local page-0x10 mapping configured elsewhere in the table. Consequently, BC startup's PMFW-local operand `0x0100b034` maps through its static entry to global SMN candidate `0x0900b034`; the generic Q3 helper argument corresponding to it is `0x0900b034`, not `0x0100b034`. This is a source-backed static interpretation, not proof of a live read/write, safe target, or wake response. No command or register access was performed.")


if __name__ == "__main__":
    main()
