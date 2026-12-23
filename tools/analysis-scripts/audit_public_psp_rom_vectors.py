#!/usr/bin/env python3
"""Compare exception-vector and CP15 control-register instructions in two public PSP ROMs.

This is a coarse raw-image ARM-mode sweep, not code discovery: aligned words in
literal/data pools may decode as instructions. Interpret candidates in context.
"""
from pathlib import Path
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_LITTLE_ENDIAN

ROOT = Path(__file__).resolve().parents[1]
IMAGES = (
    ROOT / "originals/public-psp-bootroms/125bef-zen-rom.bin",
    ROOT / "originals/public-psp-bootroms/e06f2a-zen2-rom.bin",
)
BASE = 0xFFFF0000


def ins_at(md, data, off):
    return next(md.disasm(data[off : off + 4], BASE + off), None)


for path in IMAGES:
    data = path.read_bytes()
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
    print(f"## {path.name} size={len(data)} sha256={__import__('hashlib').sha256(data).hexdigest()}")
    print("vector_offset,vector_address,word,target,decoded_target")
    for off in range(0, 0x20, 4):
        word = int.from_bytes(data[off : off + 4], "little")
        target = None
        if word >> 24 & 0xF == 0xA:  # ARM B/BL immediate encoding
            imm24 = word & 0xFFFFFF
            if imm24 & 0x800000:
                imm24 -= 1 << 24
            target = BASE + off + 8 + (imm24 << 2)
        decoded = ins_at(md, data, target - BASE) if target is not None and 0 <= target - BASE < len(data) else None
        show = f"{decoded.mnemonic} {decoded.op_str}" if decoded else "outside image"
        print(f"0x{off:04x},0x{BASE + off:08x},0x{word:08x},{target and hex(target) or ''},{show}")

    cp = []
    for off in range(0, len(data) - 3, 4):
        ins = ins_at(md, data, off)
        if ins and ins.mnemonic in ("mcr", "mrc", "mcrr", "mrrc"):
            cp.append(ins)
    c12 = [i for i in cp if "cr12" in i.op_str or ", c12," in i.op_str]
    print(f"aligned ARM-word CP15 candidates={len(cp)}; c12/VBAR/MVBAR text matches={len(c12)}")
    for ins in cp:
        print(f"  0x{ins.address:08x}: {ins.mnemonic} {ins.op_str}")
    if not c12:
        print("  No aligned-word c12 candidates found (not proof for Thumb/data-hidden code).")
    print()
