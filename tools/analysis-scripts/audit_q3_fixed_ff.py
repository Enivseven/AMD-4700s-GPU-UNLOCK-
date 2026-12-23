#!/usr/bin/env python3
"""Audit the unguarded Q3 fixed-0xff SMN write handler in saved SMUs."""
from __future__ import annotations

import json
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTR = ROOT / "logs/xtensa"
BODYDIR = ROOT / "extracted/smu/body"
BC_DXE = ROOT / "sources/BC250-DXE-SMU-Core-Unlock/Bc250CoreUnlockPkg/Bc250CoreUnlockDxe/Bc250CoreUnlockDxe.c"
IMAGES = [
    ("BC P5 0.58.7.1", "bc250-smu0587", "0.58.7.1"),
    ("4700S board 0.46.E.0", "board-smu046e", "0.46.E.0"),
    ("4700S C03 0.46.D.0", "c03-smu046d", "0.46.D.0"),
    ("4700S C06 0.46.10.0", "c06-smu04610", "0.46.10.0"),
    ("4700S C07 0.46.11.0", "c07-smu04611", "0.46.11.0"),
    ("4700S C0A 0.46.12.0", "c0a-smu04612", "0.46.12.0"),
]
# Test the exact PMFW target operands as well as a separate fabric-page candidate.
TARGETS = (0x0100B00C, 0x0100B034, 0x0900B00C, 0x0900B034)


def rows_for(base: str) -> list[tuple[int, str]]:
    rows = []
    for line in (INSTR / f"{base}-body.instructions.tsv").read_text().splitlines()[1:]:
        addr, _, asm = line.split("\t", 2)
        rows.append((int(addr, 16), asm))
    return rows


def main() -> None:
    # Confirm the archived public BC DXE caller supplies the full target value
    # to Q3:0x98 (independent of our interpretation of the SMU helper).
    caller = BC_DXE.read_text()
    mask_match = re.search(r"#define\s+MASK_REG\s+0x([0-9A-Fa-f]+)U", caller)
    msg_match = re.search(r"#define\s+MSG_WRITE_FF\s+0x([0-9A-Fa-f]+)U", caller)
    full_target_call = re.search(r"SendQueue3Message\s*\(\s*MSG_WRITE_FF\s*,\s*MASK_REG\s*,", caller)
    if not mask_match or not msg_match or not full_target_call:
        raise ValueError("archived BC DXE full-address Q3:0x98 call not found")
    caller_target = int(mask_match.group(1), 16)
    caller_message = int(msg_match.group(1), 16)
    if caller_message != 0x98 or caller_target != 0x0115A870:
        raise ValueError(f"unexpected archived caller message/target: {caller_message:#x}/{caller_target:#x}")

    print("# Q3:0x98 fixed-value SMN write audit")
    print("Static evidence only. No queue command or hardware access was performed.")
    print(f"Published BC DXE caller cross-check: Q3 message `{caller_message:#x}` receives full target `{caller_target:#x}` as its argument.")
    print("\n| Firmware | handler | required mask | write call | fixed value | address source | readback call | local B00C page/offset | local B034 page/offset | fabric candidate B00C page/offset | fabric candidate B034 page/offset |")
    print("|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|")
    for label, base, version in IMAGES:
        j = json.loads((INSTR / f"{base}-queues.json").read_text())
        q = next(q for q in j["queues"] if q["queue_id"] == 3)
        entry = next(e for e in q["entries"] if e["message_id"] == 0x98)
        body = (BODYDIR / f"SMU_OFFCHIP_FW~0x8_{version}.body.bin").read_bytes()
        # entry_offset points to the preceding descriptor tail; the actual
        # handler starts four bytes later in this legacy parsed JSON schema.
        handler, worker, flags = struct.unpack_from("<IBB", body, entry["entry_offset"] + 4)
        required = flags & 0x7F
        if handler != entry["handler"] or required != 0:
            raise ValueError(f"{label}: Q3:0x98 handler mismatch or it is not unguarded")
        rows = rows_for(base)
        start = entry["handler"]
        end = next(addr for addr, asm in rows if addr > start and asm.startswith("entry "))
        code = [asm for addr, asm in rows if start <= addr < end]
        required_ops = (
            "mov.n a11, a3", "movi a12, 0xff", "movi.n a13, 0x2",
            "call8 0x00002a74", "movi.n a10, 0x0", "movi.n a12, 0x2",
            "call8 0x000029f8",
        )
        if not all(x in code for x in required_ops):
            raise ValueError(f"{label}: expected fixed-FF write/read helper calls absent")
        # The handler places zero in high-address argument a10 and its host
        # argument in low-address argument a11 before entering the helper.
        write_idx = code.index("call8 0x00002a74")
        if code[write_idx - 4:write_idx] != ["movi.n a10, 0x0", "mov.n a11, a3", "movi a12, 0xff", "movi.n a13, 0x2"]:
            raise ValueError(f"{label}: write address/value argument setup differs")
        pairs = []
        for target in TARGETS:
            page = (target >> 20) & 0xFFFF
            offset = 0x02C00000 + (target & 0xFFFFF)
            pairs.append(f"`{page:#x}` / `{offset:#x}`")
        print(f"| {label} | `{handler:#x}` | `{required}` | `0x2a74` | `0xff` (width 2) | host argument in low address word; high word 0 | `0x29f8` | {pairs[0]} | {pairs[1]} | {pairs[2]} | {pairs[3]} |")
    print("\nConclusion: Q3:0x98 is present with required permission mask 0 in all six sampled SMUs. Its argument must be nonzero: the handler passes the supplied 32-bit target to the shared page-selecting helper, writes fixed value `0xff` (width selector 2), then reads the same target. The archived BC DXE caller passes full `MASK_REG` (`0x0115a870`) as the Q3:0x98 argument. The helper maps its supplied global-SMN page into dedicated aperture slot 0x1c; the separate PMFW-local map sends page `0x010` to global page `0x090`. Therefore the generic Q3 target corresponding to BC startup's PMFW-local `0x0100b034` operand is `0x0900b034`, not `0x0100b034`. This is a static address interpretation only. Q3:0x98's fixed `0xff` still cannot reproduce the timing value `0x75767570` at local `0x0100b00c` or a controlled bit-0 request, and the reported 4700S Q3:0x98 attempt at global `0x0900b100` froze according to the external journal. No command was sent; do not treat this handler as a wake route or probe recipe.")


if __name__ == "__main__":
    main()
