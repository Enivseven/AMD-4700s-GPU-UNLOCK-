#!/usr/bin/env python3
"""Print the C03 ABL1 SVC4/5 memory-access helper disassembly.

This is an offline static-analysis aid. It does not execute PSP code or contact
hardware. The load/code base is derived and checked by audit-abl-runtime-map.py.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from capstone import CS_ARCH_ARM, CS_MODE_LITTLE_ENDIAN, CS_MODE_THUMB, Cs

ROOT = Path(__file__).resolve().parents[1]
IMAGE = ROOT / "extracted/psp/abl-full/4700s-c03.bin"
CODE_BASE = 0x56100
BLOCKS = ((0x5C514, 0x5C592), (0x5C5E0, 0x5C65A))


def main() -> None:
    body = IMAGE.read_bytes()
    print(f"image={IMAGE.relative_to(ROOT)}")
    print(f"size={len(body)} sha256={hashlib.sha256(body).hexdigest()}")
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    md.skipdata = True
    for start, end in BLOCKS:
        offset = start - CODE_BASE
        if offset < 0 or offset + end - start > len(body):
            raise ValueError(f"block {start:#x}..{end:#x} is outside ABL1 body")
        print(f"\n[{start:#08x}..{end:#08x})")
        for insn in md.disasm(body[offset : offset + end - start], start):
            print(f"{insn.address:08x}: {insn.mnemonic:8} {insn.op_str}")


if __name__ == "__main__":
    main()
