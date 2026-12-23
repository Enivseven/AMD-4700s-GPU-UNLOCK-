#!/usr/bin/env python3
"""Disassemble the public Cezanne DEBUG_UNLOCK SMN page-write loop."""
from pathlib import Path
import hashlib
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN

ROOT = Path(__file__).resolve().parents[1]
BODY = ROOT / "extracted/psp-analysis/debug-unlock-czn/TypeId0x13_PspEarlyUnlock_CZN.sbin.body.bin"
EXPECTED = "a64008f0ac07e44c6e6b62510a661323d11ac174477d36ce4be7b45f98da0384"
OUT = ROOT / "disassembly/debug-unlock/czn-smn-loop.txt"


def main() -> None:
    body = BODY.read_bytes()
    digest = hashlib.sha256(body).hexdigest()
    if digest != EXPECTED:
        raise SystemExit(f"CZN body hash mismatch: {digest}")
    thumb = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    arm = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
    lines = [
        "# Public AMD Cezanne DEBUG_UNLOCK SMN mapping/write loop",
        f"# Input SHA-256: {digest}; body bytes: {len(body)}",
        "# Static decode only; TypeId 0x13 module was not executed.",
        "",
        "## ARM entry stub: internal two-word store at body address 0x20",
        "```asm",
    ]
    for ins in arm.disasm(body[0:0x28], 0):
        lines.append(f"{ins.address:04x}: {ins.bytes.hex():<8} {ins.mnemonic:<9} {ins.op_str}")
    lines += ["```", "", "## Thumb loop `0x143c..0x148a`", "```asm"]
    for ins in thumb.disasm(body[0x143C:0x148A], 0x143C):
        lines.append(f"{ins.address:04x}: {ins.bytes.hex():<8} {ins.mnemonic:<9} {ins.op_str}")
    lines += ["```", "", "## Relevant literals"]
    for off in (0x14B0, 0x14B4):
        value = struct.unpack_from("<I", body, off)[0]
        lines.append(f"- body `0x{off:04x}`: `0x{value:08x}`")
    lines += [
        "",
        "The decoded sequence maps `0x09000000` with SVC4, then ORs a runtime byte entry shifted by 12 with `0x09000808`; after masking to the mapped 1 MiB window, it adds the resulting offset to the returned mapping and calls body address `0x20`. The ARM stub at `0x20` stores `r1` and `r2` as consecutive dwords. The loop skips indices `9`, `0x39`, and `0x3a`, processes indices below `0x3b`, then SVC5-unmaps. The in-page register offsets are consequently `0x808` and `0x80c`, not the BC-250 wake offsets `0x00c` and `0x034`.",
        "",
        "The table pointer is loaded from a literal at `0x14b0` (`0x16f34`). The exact CZN relocation/base relationship and runtime table contents were not established here. This is comparative evidence for an AMD secure-debug scatter-write pattern, not a GPU wake sequence and not proof about 4700S authorization.",
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n")
    print(OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
