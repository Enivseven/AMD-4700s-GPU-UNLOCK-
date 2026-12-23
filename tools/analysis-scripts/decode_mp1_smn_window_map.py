#!/usr/bin/env python3
"""Reconstruct static MP1 local-page -> SMN-page writes from saved Ghidra TSVs.

This interprets only the straight-line setup function at 0x1b25c. It does not
access hardware or prove live acceptance of the programmed mappings.
"""
from __future__ import annotations

import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BODY_DIR = ROOT / "extracted/smu/body"
INSN_DIR = ROOT / "logs/xtensa"
START = 0x1B25C
END = START + 232
SAMPLES = [
    ("C03 0.46.D.0", "SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin", "c03-smu046d-body.instructions.tsv"),
    ("C06 0.46.10.0", "SMU_OFFCHIP_FW~0x8_0.46.10.0.body.bin", "c06-smu04610-body.instructions.tsv"),
    ("C07 0.46.11.0", "SMU_OFFCHIP_FW~0x8_0.46.11.0.body.bin", "c07-smu04611-body.instructions.tsv"),
    ("C0A 0.46.12.0", "SMU_OFFCHIP_FW~0x8_0.46.12.0.body.bin", "c0a-smu04612-body.instructions.tsv"),
    ("BC P5 0.58.7.1", "SMU_OFFCHIP_FW~0x8_0.58.7.1.body.bin", "bc250-smu0587-body.instructions.tsv"),
]


def imm(text: str) -> int:
    return int(text.strip(), 0)


def reconstruct(body: bytes, listing: Path) -> tuple[int, dict[int, int]]:
    regs: dict[str, int] = {}
    stack = bytearray(0x40)
    writes: dict[int, int] = {}
    base = None

    for line in listing.read_text().splitlines():
        fields = line.split("\t", 2)
        if len(fields) != 3:
            continue
        try:
            pc = int(fields[0], 16)
        except ValueError:
            continue
        if not START <= pc < END:
            continue
        operands = fields[2].split(" ", 1)
        op = operands[0]
        args = [x.strip() for x in operands[1].split(",")] if len(operands) > 1 else []

        if op == "l32r" and len(args) == 2:
            reg, literal = args
            base = struct.unpack_from("<I", body, imm(literal))[0]
            regs[reg] = base
        elif op in {"movi", "movi.n"} and len(args) == 2:
            regs[args[0]] = imm(args[1])
        elif op == "s16i" and len(args) == 3 and args[1] == "a1":
            off = imm(args[2])
            stack[off:off + 2] = struct.pack("<H", regs[args[0]] & 0xFFFF)
        elif op in {"l32i", "l32i.n"} and len(args) == 3 and args[1] == "a1":
            off = imm(args[2])
            regs[args[0]] = struct.unpack_from("<I", stack, off)[0]
        elif op in {"s32i", "s32i.n"} and len(args) == 3 and args[1] == "a3":
            off = imm(args[2])
            writes[off] = regs[args[0]] & 0xFFFFFFFF

    if base is None or not writes:
        raise ValueError(f"did not decode setup writes from {listing}")
    return base, writes


def main() -> None:
    print("firmware\tregister_base\tlocal_page\tsmn_page_base\tstored_page_id")
    for name, body_name, listing_name in SAMPLES:
        body = (BODY_DIR / body_name).read_bytes()
        base, writes = reconstruct(body, INSN_DIR / listing_name)
        if base != 0x03220000:
            raise ValueError(f"unexpected register base for {name}: {base:#x}")
        for offset, word in sorted(writes.items()):
            for half in range(2):
                local_page = 0x10 + (offset // 4) * 2 + half
                page_id = (word >> (16 * half)) & 0xFFFF
                print(f"{name}\t{base + offset:#010x}\t{local_page:#05x}\t{page_id << 20:#010x}\t{page_id:#06x}")


if __name__ == "__main__":
    main()
