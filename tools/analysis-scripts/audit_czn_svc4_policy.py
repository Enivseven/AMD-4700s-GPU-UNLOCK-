#!/usr/bin/env python3
"""Compare SVC4 map paths in two public Cezanne PSP Stage 2 binaries.

Static parsing/disassembly only. No firmware is executed and no hardware is
accessed. The allow/deny predicate is transcribed from the 0.11.11.75 helper
at runtime VA 0xe300 and is explicitly limited to that binary.
"""
from __future__ import annotations

import struct
from pathlib import Path

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN

ROOT = Path(__file__).resolve().parents[1]
IMAGES = [
    ("CZN Stage 2 older public image", ROOT / "originals/public-cezanne-psp/history/33fc7df8-TypeId0x73_PspBootLoader_AB_CZN.sbin", 0x7322, 0x4FD4),
    ("CZN Stage 2 newer public image", ROOT / "originals/public-cezanne-psp/TypeId0x73_PspBootLoader_AB_CZN.sbin", 0x733C, 0xE300),
]


def load_body(path: Path):
    image = path.read_bytes()
    magic = image.find(b"$PS1")
    header_start = magic - 0x10
    if magic < 0x10 or header_start + 0x100 > len(image):
        raise ValueError(f"PSP $PS1 header not found: {path}")
    body_size = struct.unpack_from("<I", image, header_start + 0x14)[0]
    load = struct.unpack_from("<I", image, header_start + 0x68)[0]
    body_start = header_start + 0x100
    body = image[body_start:body_start + body_size]
    if len(body) != body_size:
        raise ValueError(f"truncated body: {path}")
    return image, body, load


def decode(body: bytes, load: int, va: int, size: int = 0x40) -> str:
    off = va - load
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    lines = []
    for insn in md.disasm(body[off:off + size], va):
        lines.append(f"{insn.address:08x}: {insn.mnemonic:8} {insn.op_str}".rstrip())
    return "\n".join(lines)


def czn_075_policy(start: int, size: int) -> bool:
    """Transcription of 0.11.11.1175 SVC4 range checks at VA 0xe300."""
    if size <= 0 or start + size > 0x1_0000_0000:
        return False
    end = start + size - 1
    denied = (
        (0x03C00000, 0x03C40000),
        (0x03F00000, 0x03F80000),
        (0x03000000, 0x03008000),
    )
    return not any(start < hi and end >= lo for lo, hi in denied)


def main() -> None:
    out = ["# Public Cezanne SVC4 static path comparison", ""]
    for label, path, target_va, helper_va in IMAGES:
        image, body, load = load_body(path)
        out += [f"## {label}", f"- File: `{path.relative_to(ROOT)}`",
                f"- SHA-256: `{__import__('hashlib').sha256(image).hexdigest()}`",
                f"- SVC4 route starts at runtime VA `0x{target_va:x}`; first helper: `0x{helper_va:x}`.",
                "", "```text", decode(body, load, target_va), "```", ""]
        if helper_va == 0xE300:
            out += ["### Address-window checks in helper `0xe300`", "",
                    "The branch logic rejects an interval if it overlaps `[0x03000000,0x03008000)`, `[0x03c00000,0x03c40000)`, or `[0x03f00000,0x03f80000)`, and rejects arithmetic wraparound. It otherwise returns success. The SVC4 route aligns the supplied address down to 1 MiB and passes size `0x100000` to this helper before calling the map allocator.", "",
                    "Selected 1 MiB aligned windows under that *CZN-only* predicate:", "",
                    "| Window | Predicate result |", "|---|---|",
                    *[f"| `0x{base:08x}–0x{base + 0x100000 - 1:08x}` | {'allow' if czn_075_policy(base, 0x100000) else 'deny'} |" for base in (0x01000000, 0x03000000, 0x03C00000, 0x03F00000, 0x09000000)], ""]
        else:
            out += ["The visible SVC4 route calls the slot allocator/map helper directly; this route has no call to the later binary's range helper at `0xe300`. This is a path-level observation, not proof that no other policy exists elsewhere.", ""]
    out += ["## Interpretation", "",
            "Both generations contain an SVC4 map route. The newer CZN Stage 2 adds an explicit address-window filter before mapping; its filter would allow a 1 MiB window at `0x09000000`. The older route visibly lacks that filter call. This is evidence that SVC4 policy changes by firmware generation, and that a 0x090 SMN page is not intrinsically forbidden by the newer CZN policy. It does not identify the 4700S PSP receiver, prove the receiver applies this policy, or prove the GPU endpoint responds. The results are not a 4700S access recipe.", "",
            "The SVC ID 4 routes were obtained independently with `scripts/inspect_czn_psp_svc_dispatch.py --svc-id 4`. Source binaries are preserved unchanged. Static analysis only.", ""]
    dest = ROOT / "logs/czn-svc4-map-policy-cross-generation-2026-12-15.md"
    dest.write_text("\n".join(out))
    print(dest)


if __name__ == "__main__":
    main()
