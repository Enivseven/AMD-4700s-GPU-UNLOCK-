#!/usr/bin/env python3
"""Check whether SDU's SMN page-list pointer is inside its loaded image."""
from pathlib import Path
import hashlib
import struct

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "4700S-C0A": {
        "file": "DEBUG_UNLOCK~0x13_29.20.0.B.body.bin",
        "sha256": "a24e516f03329776a1b8300738e7b76e1897d25eb38533a6c11bcd0efe25668b",
        # ARM entry-vector literals point to two internal Thumb functions.
        "function_literals": ((0x2C, 0x0E5C), (0x34, 0x1984)),
        "table_literal_offset": 0x14C4,
        "expected_table_va": 0x55F90,
    },
    "BC250-P5": {
        "file": "DEBUG_UNLOCK~0x13_29.1C.0.3.body.bin",
        "sha256": "7c266d0ac315521e3c62139c95cf476ea3d495c3cdc7e2627081dd228dabeabc",
        "function_literals": ((0x2C, 0x0E5C), (0x34, 0x1984)),
        "table_literal_offset": 0x14C4,
        "expected_table_va": 0x55F86,
    },
}


def u32(data: bytes, off: int) -> int:
    return struct.unpack_from("<I", data, off)[0]


def main() -> None:
    root = ROOT / "extracted/psp-analysis/debug-unlock"
    for label, case in CASES.items():
        path = root / case["file"]
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest != case["sha256"]:
            raise SystemExit(f"{label}: body hash mismatch: {digest}")
        bases = []
        print(f"[{label}] body_size=0x{len(data):x} sha256={digest}")
        for literal_off, body_fn_off in case["function_literals"]:
            pointer = u32(data, literal_off)
            # Thumb function pointers carry bit zero; strip it for address arithmetic.
            base = (pointer & ~1) - body_fn_off
            bases.append(base)
            print(
                f"  literal@0x{literal_off:x}=0x{pointer:08x} -> "
                f"body_fn=0x{body_fn_off:x}, inferred_load_base=0x{base:08x}"
            )
        if len(set(bases)) != 1:
            raise SystemExit(f"{label}: internal pointers disagree on load base")
        base = bases[0]
        table_va = u32(data, case["table_literal_offset"])
        if table_va != case["expected_table_va"]:
            raise SystemExit(f"{label}: unexpected table VA 0x{table_va:x}")
        table_off = table_va - base
        contained = 0 <= table_off < len(data)
        print(
            f"  table_literal@0x{case['table_literal_offset']:x}=0x{table_va:08x} "
            f"-> body_relative=0x{table_off:x}; contained_in_body={contained}"
        )
        if contained:
            raise SystemExit(f"{label}: expected runtime table outside signed body")


if __name__ == "__main__":
    main()
