#!/usr/bin/env python3
"""Disassemble the SVC/debug-unlock control-flow slice of saved $PS1 bodies."""
from pathlib import Path
import hashlib
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN

ROOT = Path(__file__).resolve().parents[1]
IMAGES = {
    "4700S-C03": ROOT / "extracted/psp/4700s-c03--C03/DEBUG_UNLOCK~0x13_29.20.0.6",
    "4700S-C06-C09": ROOT / "extracted/psp/4700s-c06--C06/DEBUG_UNLOCK~0x13_29.20.0.A",
    "4700S-C0A": ROOT / "extracted/psp/4700s-c0a--C0A/DEBUG_UNLOCK~0x13_29.20.0.B",
    "BC250-P5": ROOT / "extracted/psp/BC250_P5clv_8core_v2.ROM/DEBUG_UNLOCK~0x13_29.1C.0.3",
}
OUT = ROOT / "disassembly/debug-unlock/svc-control-flow.txt"


def ps1_body(wrapper: bytes) -> bytes:
    if len(wrapper) < 0x100 or wrapper[0x10:0x14] != b"$PS1":
        raise ValueError("bad PSP $PS1 wrapper")
    n = struct.unpack_from("<I", wrapper, 0x14)[0]
    encrypted = struct.unpack_from("<I", wrapper, 0x18)[0]
    compressed = struct.unpack_from("<I", wrapper, 0x48)[0]
    if encrypted or compressed:
        raise ValueError("this script handles only unencrypted, uncompressed bodies")
    return wrapper[0x100:0x100+n]


def main() -> None:
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    lines = ["# DEBUG_UNLOCK service-call slices (ARM Thumb, body-relative offsets)",
             "# Static decode only. SVC IDs are shown numerically; their PSP ABI meanings are not assumed here.", ""]
    for name, path in IMAGES.items():
        body = ps1_body(path.read_bytes())
        sha = hashlib.sha256(body).hexdigest()
        svc = body.find(b"\x1f\xdf")
        if svc < 0:
            raise ValueError(f"{name}: SVC #0x1f bytes not found")
        # In these versions, the main routine begins 0x14 bytes before SVC #0x1f.
        start = svc - 0x14
        if start < 0 or start & 1:
            raise ValueError(f"{name}: unexpected routine alignment")
        end = min(len(body), svc + 0x110)
        lines += [f"## {name}", f"- wrapper: `{path.relative_to(ROOT)}`",
                  f"- body size: `{len(body)}`; body SHA-256: `{sha}`",
                  f"- SVC #0x1f at body offset `{svc:#x}`; slice `{start:#x}..{end:#x}`", "```asm"]
        for ins in md.disasm(body[start:end], start):
            lines.append(f"{ins.address:04x}: {ins.mnemonic:8} {ins.op_str}")
            # SVC 0 is the visible module return in these slices. Stop before
            # the following strings/data are accidentally decoded as Thumb.
            if ins.mnemonic == "svc" and ins.op_str.strip() in ("#0", "#0x0"):
                break
        lines += ["```", ""]
    OUT.write_text("\n".join(lines))
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
