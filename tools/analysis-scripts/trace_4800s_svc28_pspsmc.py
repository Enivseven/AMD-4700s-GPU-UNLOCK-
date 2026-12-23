#!/usr/bin/env python3
"""Trace the related 4800S PSP bootloader's SVC 0x28 path offline.

All code addresses are runtime VAs. The signed body is loaded at runtime VA
0x100, so file offset = VA - 0x100. This script reads only the extracted body.
"""
from pathlib import Path
import hashlib
import re
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN

ROOT = Path(__file__).resolve().parents[1]
BODY = ROOT / "disassembly/psp-bootloader-4800s/d00_e01_PSP_FW_BOOT_LOADER~0x1_0.2C.0.6.body.bin"
BASE = 0x100
RANGES = [
    (0x42D8, 0x42FC, "SVC dispatcher prologue"),
    (0x4316, 0x4334, "small-ID TBB dispatch"),
    (0x499E, 0x49B4, "SVC 0x28 route"),
    (0x4068, 0x4084, "message submit/result wrapper"),
    (0x71F4, 0x7214, "message parameter staging"),
    (0x7214, 0x7254, "mailbox request submission"),
    (0x769C, 0x76E4, "mailbox response and lock release"),
    (0x70E8, 0x70FA, "indirect SMN read helper"),
    (0x7770, 0x7782, "indirect SMN write helper"),
    (0x428C, 0x42B8, "SVC pointer-range validator"),
]

def main():
    data = BODY.read_bytes()
    print(f"body={BODY.relative_to(ROOT)} bytes={len(data)} sha256={hashlib.sha256(data).hexdigest()} runtime_base={BASE:#x}")
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    for start, end, label in RANGES:
        lo, hi = start - BASE, end - BASE
        if lo < 0 or hi > len(data):
            raise SystemExit(f"range outside body: {start:#x}..{end:#x}")
        print(f"\n## {label}; runtime {start:#x}..{end:#x}; file {lo:#x}..{hi:#x}")
        for ins in md.disasm(data[lo:hi], start):
            print(f"{ins.address:08x}: {ins.mnemonic:8} {ins.op_str}")
            m = re.search(r"\[pc,\s*#(-?0x[0-9a-f]+|-?\d+)\]", ins.op_str, re.I)
            if ins.mnemonic.startswith("ldr") and m:
                disp = int(m.group(1), 0)
                lit = ((ins.address + 4) & ~3) + disp
                off = lit - BASE
                if 0 <= off <= len(data) - 4:
                    val = int.from_bytes(data[off:off+4], "little")
                    print(f"           ; literal runtime {lit:#x} file {off:#x} = {val:#010x}")
    # Dispatcher table: TBB at runtime 0x4330, table base 0x4334.
    table = 0x4334
    for svc in (0x04, 0x05, 0x0B, 0x0C, 0x28, 0x2D):
        entry = data[table - BASE + svc]
        target = table + 2 * entry
        print(f"\nTBB SVC {svc:#04x}: byte={entry:#04x} target={target:#x} file={target-BASE:#x}")

if __name__ == "__main__":
    main()
