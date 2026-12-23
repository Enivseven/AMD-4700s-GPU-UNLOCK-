#!/usr/bin/env python3
"""Relate DEBUG_UNLOCK runtime data addresses to the rebased full ABL0 images."""
from pathlib import Path
import hashlib

ROOT = Path(__file__).resolve().parents[1]
BASE = 0x54100
CASES = {
    "4700S-C09": (
        "extracted/psp/abl0-matrix/4700s-c09.bin", 0x55F40, None,
        "6d3fa1de71cff44e70c5b67f8c13db1c2f229bccdd8933677a7122a3d1b0b4c3",
        "extracted/psp-analysis/debug-unlock/DEBUG_UNLOCK~0x13_29.20.0.A.body.bin",
        "4d42804c2cc5bf8a06b34533d3af9d5c90aac3abfdc4fd033a77d25571be1927",
    ),
    "4700S-C0A": (
        "extracted/psp/abl0-matrix/4700s-c0a.bin", 0x55F90, 0x55FF4,
        "3405551617c13dc7b1db464edd74e0f7a4240a80b37ed068c7650ccfe2d19e29",
        "extracted/psp-analysis/debug-unlock/DEBUG_UNLOCK~0x13_29.20.0.B.body.bin",
        "a24e516f03329776a1b8300738e7b76e1897d25eb38533a6c11bcd0efe25668b",
    ),
    "BC250-P5": (
        "extracted/psp/abl0-matrix/bc250-p5.bin", 0x55F86, 0x55FEC,
        "3405551617c13dc7b1db464edd74e0f7a4240a80b37ed068c7650ccfe2d19e29",
        "extracted/psp-analysis/debug-unlock/DEBUG_UNLOCK~0x13_29.1C.0.3.body.bin",
        "7c266d0ac315521e3c62139c95cf476ea3d495c3cdc7e2627081dd228dabeabc",
    ),
}


def main() -> None:
    for name, (relative, table_va, context_va, expected_hash, debug_body_rel, debug_hash) in CASES.items():
        path = ROOT / relative
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest != expected_hash:
            raise SystemExit(f"{name}: ABL0 hash mismatch: {digest}")
        debug_body = (ROOT / debug_body_rel).read_bytes()
        debug_digest = hashlib.sha256(debug_body).hexdigest()
        if debug_digest != debug_hash:
            raise SystemExit(f"{name}: DEBUG_UNLOCK body hash mismatch: {debug_digest}")
        stack_top = int.from_bytes(debug_body[0x28:0x2C], "little")
        table_off = table_va - BASE
        end_va = BASE + len(data)
        if table_off < 0 or table_off + 0x64 > len(data):
            raise SystemExit(f"{name}: 50-entry table does not fit in ABL0 body")
        table = data[table_off:table_off + 0x64]
        ff_padding = data[0x500:0x1F00]
        if len(ff_padding) != 0x1A00 or any(b != 0xff for b in ff_padding):
            raise SystemExit(f"{name}: expected ABL0 0x500..0x1eff fill region changed")
        print(f"[{name}] ABL0 size=0x{len(data):x} SHA256={digest}")
        print(f"  rebased ABL0 range: [0x{BASE:x}, 0x{end_va:x})")
        print("  ABL0 bytes 0x500..0x1eff: all 0xff (0x1a00-byte padding/fill region)")
        print(f"  DEBUG_UNLOCK page table: VA=0x{table_va:x}, ABL0+0x{table_off:x}, "
              f"bytes=0x64, all_ff={all(b == 0xff for b in table)}, "
              f"entries_ff={sum(table[i:i+2] == bytes((0xff, 0xff)) for i in range(0, len(table), 2))}/50")
        print(f"  DEBUG_UNLOCK initial stack top: 0x{stack_top:x}; distance above table end="
              f"0x{stack_top - (table_va + 0x64):x}")
        if context_va is not None:
            context_off = context_va - BASE
            context_prefix = data[context_off:min(context_off + 8, len(data))]
            print(f"  context prefix: VA=0x{context_va:x}, ABL0+0x{context_off:x}, "
                  f"within_image={context_va < end_va}, bytes={context_prefix.hex()}")
        print(f"  request data base 0x56040 inside ABL0 image: {BASE <= 0x56040 < end_va}")


if __name__ == "__main__":
    main()
