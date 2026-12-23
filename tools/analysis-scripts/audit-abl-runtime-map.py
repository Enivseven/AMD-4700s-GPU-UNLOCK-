#!/usr/bin/env python3
"""Audit retained ABL0 stage loads against full ABL1 entry pointers.

The ABL0 runtime base 0x54100 is inferred from its Thumb-tagged entry pointer
and matching code prologue. The script checks that mapping against the literal
loaded into r7, the r5=r7+0x100 code entry, SVC #2 stage selectors, and each
full ABL1 body's Thumb entry pointer. It does not identify the SVC dispatcher.
Run with the project virtualenv: .venv/bin/python scripts/audit-abl-runtime-map.py
"""
from __future__ import annotations

import hashlib
import re
import struct
from pathlib import Path

from capstone import CS_ARCH_ARM, CS_MODE_LITTLE_ENDIAN, CS_MODE_THUMB, Cs

ROOT = Path(__file__).resolve().parents[1]
ABL0_DIR = ROOT / "extracted/psp/abl0-matrix"
ABL1_DIR = ROOT / "extracted/psp/abl-full"
ABL0_BASE = 0x54100
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)


def u32(data: bytes, off: int) -> int:
    return struct.unpack_from("<I", data, off)[0]


def main() -> None:
    print("image\tABL0_bytes\tABL0_sha256\tmain_entry\tABL1_load_base\tABL1_code_base\tABL1_entry\tentry_rva\tentry_insn")
    for p in sorted(ABL0_DIR.glob("*.bin")):
        name = p.stem
        body = p.read_bytes()
        abl0_entry = u32(body, 0x2C) & ~1
        off = abl0_entry - ABL0_BASE
        if off < 0 or off >= len(body):
            raise ValueError(f"{name}: ABL0 entry is outside body at assumed base")
        listing = list(md.disasm(body[off:], abl0_entry))
        if not listing or not listing[0].mnemonic.startswith("push"):
            raise ValueError(f"{name}: ABL0 entry does not decode as a push prologue")

        r7_value = None
        for ins in listing[:80]:
            m = re.fullmatch(r"r7, \[pc, #0x([0-9a-f]+)\]", ins.op_str) if ins.mnemonic in ("ldr", "ldr.w") else None
            if m:
                literal_addr = ((ins.address + 4) & ~3) + int(m.group(1), 16)
                lit_off = literal_addr - ABL0_BASE
                if 0 <= lit_off <= len(body) - 4:
                    r7_value = u32(body, lit_off)
                    break
        if r7_value is None:
            raise ValueError(f"{name}: cannot resolve the ABL0 r7 literal")
        if not any(ins.mnemonic in ("add", "add.w") and re.fullmatch(r"r5, r7, #0x100", ins.op_str) for ins in listing[:160]):
            raise ValueError(f"{name}: expected ABL1 code-entry calculation not found")
        selectors = {int(m.group(1), 16) for ins in listing[:500]
                     if ins.mnemonic == "movs" and (m := re.fullmatch(r"r0, #0x([0-9a-f]+)", ins.op_str))}
        if not {0x31, 0x32, 0x33, 0x34} <= selectors:
            raise ValueError(f"{name}: one or more ABL directory selectors absent")

        abl1_path = ABL1_DIR / f"{name}.bin"
        abl1 = abl1_path.read_bytes()
        ptr = u32(abl1, 0x10)
        code_base = r7_value + 0x100
        entry_addr = ptr & ~1
        entry_rva = entry_addr - code_base
        if not (0 <= entry_rva < len(abl1)):
            raise ValueError(f"{name}: ABL1 entry does not map into complete ABL1 body")
        insns = list(md.disasm(abl1[entry_rva:entry_rva + 8], entry_addr))
        if not insns or not insns[0].mnemonic.startswith("push"):
            raise ValueError(f"{name}: ABL1 entry lacks expected Thumb function prologue")

        print("\t".join((name, str(len(body)), hashlib.sha256(body).hexdigest(),
                         f"0x{abl0_entry:x}", f"0x{r7_value:x}", f"0x{code_base:x}",
                         f"0x{entry_addr:x}", f"0x{entry_rva:x}",
                         f"{insns[0].mnemonic} {insns[0].op_str}")))


if __name__ == "__main__":
    main()
