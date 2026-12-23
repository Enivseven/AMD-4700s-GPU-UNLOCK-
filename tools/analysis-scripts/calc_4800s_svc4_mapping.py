#!/usr/bin/env python3
"""Static SVC4/SVC5 mapping-slot model for the 4800S PSP bootloader.

This decodes instructions/literals from the extracted body and enumerates
possible slots from the bitmap logic. It never invokes an SVC or touches MMIO.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BODY = ROOT / "disassembly/psp-bootloader-4800s/d00_e01_PSP_FW_BOOT_LOADER~0x1_0.2C.0.6.body.bin"
BASE = 0x100
MASK = 0x0FFF0000
PTE_BASE = 0x03220000
WINDOW = 0x01000000


def u32(x):
    return x & 0xFFFFFFFF


def le32(data, va):
    off = va - BASE
    return int.from_bytes(data[off:off + 4], "little")


def alloc_indices(bitmap):
    """Model 0x3450 CLZ/bit-clear loop; returns slots in allocation order."""
    state = bitmap & 0x00FFFFFF
    result = []
    while state:
        idx = 32 - state.bit_length()  # ARM CLZ(state)
        if idx >= 0x1C:
            break
        result.append(idx)
        state &= ~(1 << (31 - idx)) & 0xFFFFFFFF
    return result


def main():
    body = BODY.read_bytes()
    assert len(body) == 33728
    assert le32(body, 0x4F30) == PTE_BASE    # initializer PTE base
    assert le32(body, 0x4F34) == 0x82F8     # allocator bitmap address
    assert le32(body, 0x3484) == 0x82F8     # map helper bitmap address
    assert le32(body, 0x6CAC) == MASK         # address-field mask
    assert le32(body, 0x6D6C) == PTE_BASE     # PTE table base
    # Init zeros 0x38 bytes of PTEs and stores ~0xf in the bitmap.
    initial_bitmap = 0xFFFFFFF0
    assert body[0x4F28 - BASE:0x4F2C - BASE] == bytes.fromhex("6f f0 0f 00")  # mvn r0,#0xf
    # SVC5 unmap returns freed slot to the same bitmap (literal at 0x4f90).
    assert le32(body, 0x4F90) == 0x82F8

    print(f"allocator bitmap address: {le32(body, 0x3484):#010x}")
    print(f"initializer bitmap value: {initial_bitmap:#010x}; masked available bits: {initial_bitmap & 0x00FFFFFF:#010x}")
    print(f"PTE table base:           {PTE_BASE:#010x}")
    print(f"PTE frame mask:           {MASK:#010x}")
    print("The boot-path initializer at runtime 0x0cf2 calls the routine that clears the PTE table and initializes this bitmap.")
    print("\nslot | input SMN address | PTE entry address | frame field | returned PSP VA")
    # The allocator accepts CLZ values 8..27, i.e. bits 23..4 in the low 24 bits.
    targets = (0x0100B00C, 0x0100B034, 0x0900B00C, 0x0900B034)
    for idx in range(8, 28):
        pte = PTE_BASE + ((idx & ~1) << 1)
        for addr in targets:
            frame = ((addr >> 4) & MASK) >> 16
            va = u32((addr & 0xFFFFF) + (idx << 20) + WINDOW)
            print(f"{idx:>4} | {addr:#018x} | {pte:#018x} | {frame:#06x} | {va:#018x}")

    order = alloc_indices(initial_bitmap)
    assert order == list(range(8, 28))
    print(f"\ninitializer allocation order (assuming no earlier mappings): {order}")

if __name__ == "__main__":
    main()
