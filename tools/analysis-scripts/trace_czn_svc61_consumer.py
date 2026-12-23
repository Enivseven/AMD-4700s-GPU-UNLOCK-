#!/usr/bin/env python3
"""Find and disassemble references to Cezanne PSP SVC 0x61's state global.

Static/offline analysis only. The semantic name of the global is unknown.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import struct
from pathlib import Path

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN


def load_psp_body(path: Path) -> tuple[bytes, int, int, str]:
    image = path.read_bytes()
    magic = image.find(b"$PS1")
    if magic < 0x10:
        raise ValueError(f"PSP header not found: {path}")
    header = magic - 0x10
    body_start = header + 0x100
    load = struct.unpack_from("<I", image, header + 0x68)[0]
    size = struct.unpack_from("<I", image, header + 0x14)[0]
    body = image[body_start:body_start + size]
    if len(body) != size:
        raise ValueError("Truncated PSP body")
    return body, load, body_start, hashlib.sha256(image).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "image", nargs="?",
        type=Path,
        default=Path("originals/public-cezanne-psp/TypeId0x73_PspBootLoader_AB_CZN.sbin"),
    )
    parser.add_argument("--state-address", type=lambda x: int(x, 0), default=0x101A8)
    args = parser.parse_args()

    body, load, body_start, digest = load_psp_body(args.image)
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    targets = [
        off for off in range(0, len(body) - 3, 4)
        if struct.unpack_from("<I", body, off)[0] == args.state_address
    ]
    refs: set[tuple[int, int, int]] = set()
    for off in range(0, len(body) - 4, 2):
        for insn in md.disasm(body[off:off + 4], load + off):
            if not insn.mnemonic.startswith("ldr") or "[pc" not in insn.op_str:
                continue
            match = re.search(r"#(0x[0-9a-fA-F]+|[0-9]+)", insn.op_str)
            if not match:
                continue
            literal_off = ((insn.address + 4) & ~3) + int(match.group(1), 0) - load
            if literal_off in targets:
                refs.add((insn.address - load, insn.address, literal_off))

    print(f"image={args.image}\nsha256={digest}\nload=0x{load:x}\nstate=0x{args.state_address:x}")
    print("literal file offsets:", ", ".join(f"0x{body_start + x:x}" for x in targets))
    unique_refs = sorted({(off, va, lit) for off, va, lit in refs})
    print("literal-load refs:")
    for off, va, lit in unique_refs:
        print(f"  body+0x{off:x} VA 0x{va:x} -> literal body+0x{lit:x}")
        # These two known code neighborhoods have independently checked entry
        # boundaries; start there to avoid decoding a Thumb-2 instruction's
        # second halfword as a new instruction.
        start = max(0, off - (0x24 if off < 0x5000 else 0x1A))
        end = min(len(body), off + 0x24)
        for insn in md.disasm(body[start:end], load + start):
            print(f"    0x{insn.address:x}: {insn.bytes.hex():<8} {insn.mnemonic} {insn.op_str}")


if __name__ == "__main__":
    main()
