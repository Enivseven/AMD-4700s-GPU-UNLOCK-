#!/usr/bin/env python3
"""Print the statically identified Cezanne TypeId 0x30 SVC 0x61 caller.

This is a fixed, bounded Thumb disassembly of module 0 around the caller
function. It does not execute code or claim semantic names for its fields.
Run from the research directory in .venv-research.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "module", nargs="?", type=Path,
        default=Path("extracted/public-czn-agesa-modules/czn_type30_module_00.bin"),
    )
    ap.add_argument("--start", type=lambda x: int(x, 0), default=0x718)
    ap.add_argument("--end", type=lambda x: int(x, 0), default=0x960)
    args = ap.parse_args()
    body = args.module.read_bytes()
    if not (0 <= args.start < args.end <= len(body)):
        raise SystemExit("requested range is outside the module")
    print(f"module={args.module}")
    print(f"sha256={hashlib.sha256(body).hexdigest()}")
    print(f"range=0x{args.start:x}..0x{args.end:x} (module offsets / Thumb code)")
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    for insn in md.disasm(body[args.start:args.end], args.start):
        print(f"{insn.address:04x} {insn.bytes.hex():<8} {insn.mnemonic:<9} {insn.op_str}")


if __name__ == "__main__":
    main()
