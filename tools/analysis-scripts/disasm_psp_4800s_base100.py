#!/usr/bin/env python3
"""Re-disassemble selected 4800S PSP bootloader paths with runtime base 0x100.

Uses the already extracted signed-payload body. This script only reads files.
"""
from pathlib import Path
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN

ROOT = Path(__file__).resolve().parents[1]
BODY = ROOT / "disassembly/psp-bootloader-4800s/d00_e01_PSP_FW_BOOT_LOADER~0x1_0.2C.0.6.body.bin"
BASE = 0x100
CODE = [
    (0x294, 0x30, CS_MODE_ARM, "ARM SVC exception vector target"),
    (0x42D8, 0x68, CS_MODE_THUMB, "Thumb SVC dispatcher and first table"),
    (0x450C, 0x44, CS_MODE_THUMB, "SVC4 table target"),
    (0x45D2, 0x40, CS_MODE_THUMB, "SVC4 mapping branch"),
    (0x3450, 0x30, CS_MODE_THUMB, "mapping gate/helper"),
    (0x6C8C, 0x24, CS_MODE_THUMB, "mapping helper"),
    (0x6D48, 0x24, CS_MODE_THUMB, "page-table update helper"),
    (0x428C, 0x30, CS_MODE_THUMB, "separate range-check helper"),
    (0x0CF2, 0x10, CS_MODE_THUMB, "boot-path call into SVC4 mapper initializer"),
    (0x4F1C, 0x12, CS_MODE_THUMB, "SVC4 PTE/bitmap initialization"),
    (0x58B4, 0x1C, CS_MODE_THUMB, "sub-1MiB translation helper"),
]

def main():
    data = BODY.read_bytes()
    print(f"body={BODY.relative_to(ROOT)} bytes={len(data)} runtime_base={BASE:#x}")
    for va, size, mode, label in CODE:
        off = va - BASE
        if off < 0 or off + size > len(data):
            raise SystemExit(f"range outside body: VA {va:#x}")
        md = Cs(CS_ARCH_ARM, mode | CS_MODE_LITTLE_ENDIAN)
        print(f"\n## {label}; runtime VA {va:#x}; file offset {off:#x}")
        for insn in md.disasm(data[off:off + size], va):
            print(f"{insn.address:08x}: {insn.mnemonic:8} {insn.op_str}")
    print("\n## Mapper initialization literals")
    for va in (0x4F30, 0x4F34, 0x3484, 0x6CAC, 0x6D6C, 0x4F90):
        off = va - BASE
        value = int.from_bytes(data[off:off + 4], "little")
        print(f"runtime VA {va:#x} / file offset {off:#x}: {value:#010x}")
    # TBB at 0x4330 uses the table beginning at 0x4334; each byte is a
    # halfword displacement from that base. Show the SVC4/SVC0x2d entries.
    table_va = 0x4334
    for svc in (4, 0x2D):
        entry = data[table_va - BASE + svc]
        print(f"\nTBB SVC {svc:#x}: byte={entry:#04x}, target={table_va + 2 * entry:#x}")

if __name__ == "__main__":
    main()
