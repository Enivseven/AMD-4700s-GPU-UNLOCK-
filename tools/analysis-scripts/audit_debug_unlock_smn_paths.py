#!/usr/bin/env python3
"""Disassemble SMN-map related code in the saved C0A and BC P5 SDU bodies."""
from pathlib import Path
import hashlib
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN

ROOT = Path(__file__).resolve().parents[1]
INPUTS = {
    "4700S-C0A": (
        ROOT / "extracted/psp-analysis/debug-unlock/DEBUG_UNLOCK~0x13_29.20.0.B.body.bin",
        "a24e516f03329776a1b8300738e7b76e1897d25eb38533a6c11bcd0efe25668b",
    ),
    "BC250-P5": (
        ROOT / "extracted/psp-analysis/debug-unlock/DEBUG_UNLOCK~0x13_29.1C.0.3.body.bin",
        "7c266d0ac315521e3c62139c95cf476ea3d495c3cdc7e2627081dd228dabeabc",
    ),
}
RANGES = ((0x0B98, 0x0C86), (0x0E84, 0x0F5C), (0x1460, 0x14BE))
OUT = ROOT / "disassembly/debug-unlock/smn-map-calls.txt"


def main() -> None:
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    arm = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
    lines = [
        "# Secure debug-unlock SMN-map call paths",
        "# ARM Thumb static disassembly; body-relative offsets; no emulation or execution.",
        "",
    ]
    for name, (path, expected_hash) in INPUTS.items():
        body = path.read_bytes()
        digest = hashlib.sha256(body).hexdigest()
        if digest != expected_hash:
            raise SystemExit(f"{name}: body hash mismatch: {digest}")
        lines += [f"## {name}", f"- body: `{path.relative_to(ROOT)}`",
                  f"- bytes: {len(body)}", f"- SHA-256: `{digest}`", ""]
        lines += ["### ARM entry/copy stub `0x0000..0x0028`", "```asm"]
        for ins in arm.disasm(body[0:0x28], 0):
            lines.append(
                f"{ins.address:04x}: {ins.bytes.hex():<8} {ins.mnemonic:<9} {ins.op_str}"
            )
        lines += ["```", ""]
        for start, end in RANGES:
            if end > len(body):
                raise SystemExit(f"{name}: requested range exceeds body")
            lines += [f"### `{start:#06x}..{end:#06x}`", "```asm"]
            for ins in md.disasm(body[start:end], start):
                lines.append(
                    f"{ins.address:04x}: {ins.bytes.hex():<8} {ins.mnemonic:<9} {ins.op_str}"
                )
            lines += ["```", ""]
    OUT.write_text("\n".join(lines) + "\n")
    print(OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
