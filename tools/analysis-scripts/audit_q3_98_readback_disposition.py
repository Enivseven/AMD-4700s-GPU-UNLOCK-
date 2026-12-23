#!/usr/bin/env python3
"""Trace whether Q3:0x98 returns its SMN readback to the caller (offline)."""
from __future__ import annotations

import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "logs/xtensa"
IMAGES = [
    ("BC P5 0.58.7.1", "bc250-smu0587", "0.58.7.1"),
    ("4700S board 0.46.E.0", "board-smu046e", "0.46.E.0"),
    ("4700S C03 0.46.D.0", "c03-smu046d", "0.46.D.0"),
    ("4700S C06 0.46.10.0", "c06-smu04610", "0.46.10.0"),
    ("4700S C07 0.46.11.0", "c07-smu04611", "0.46.11.0"),
    ("4700S C0A 0.46.12.0", "c0a-smu04612", "0.46.12.0"),
]


def load_rows(base: str) -> list[tuple[int, str]]:
    rows = []
    for line in (LOGS / f"{base}-body.instructions.tsv").read_text().splitlines()[1:]:
        address, _length, asm = line.split("\t", 2)
        rows.append((int(address, 16), asm))
    return rows


def queue_entry(base: str, message: int) -> dict:
    data = json.loads((LOGS / f"{base}-queues.json").read_text())
    return next(
        item
        for queue in data["queues"] if queue["queue_id"] == 3
        for item in queue["entries"] if item["message_id"] == message
    )


def main() -> None:
    print("# Q3:0x98 readback disposition audit")
    print("Static disassembly only; no mailbox command or hardware access was performed.")
    print("Xtensa CALL8 places outgoing caller a10 in callee a2; scalar return a2 is seen as caller a10.")
    shared = load_rows("c03-smu046d")
    completion = [asm for address, asm in shared if 0xFA8 <= address < 0xFC0]
    if completion != [
        "entry a1, 0x20", "l32r a5, 0x00000ba0", "addx2 a4, a2, a2",
        "addx4 a4, a4, a5", "l32i.n a4, a4, 0x10", "memw",
        "s32i.n a3, a4, 0x0", "retw.n",
    ]:
        raise ValueError(f"shared 0xfa8 completion helper differs: {completion}")
    print("\n| Firmware | Handler | Read helper | Instruction after read | Completion value | Interpretation |")
    print("|---|---:|---:|---|---:|---|")
    reader_rows = []
    for label, base, version in IMAGES:
        rows = load_rows(base)
        entry = queue_entry(base, 0x98)
        start = entry["handler"]
        body = [(addr, asm) for addr, asm in rows if start <= addr < start + 0x80]
        asm = [op for _, op in body]
        read_i = asm.index("call8 0x000029f8")
        if asm[read_i + 1:read_i + 4] != [
            "mov.n a10, a2", "movi.n a11, 0x1", "call8 0x00000fa8"
        ]:
            raise ValueError(f"{label}: readback disposition differs: {asm[read_i:read_i+5]}")
        # Q3:0x98 obtains its request argument using 0xffc, whose return is
        # immediately copied from caller a10 into a3; the analogous read result
        # returns in caller a10, then is overwritten from preserved a2 above.
        request_i = asm.index("call8 0x00000ffc")
        if asm[request_i + 1] != "mov.n a3, a10":
            raise ValueError(f"{label}: request argument return convention differs")
        print(f"| {label} | `{start:#x}` | `0x29f8` | `{asm[read_i+1]}` overwrites returned `a10` with original `a2` | `1` | Readback is discarded; handler reports completion status, not the SMN value. |")

        # Search each Q3 command handler as a bounded function for the generic
        # SMN read helper. Decode the actual required permission mask from its
        # queue descriptor rather than trusting the text summary.
        funcs = [int(line.split("\t", 1)[0], 16) for line in (LOGS / f"{base}-body.functions.tsv").read_text().splitlines()[1:] if line.split("\t", 1)[0]]
        queue = json.loads((LOGS / f"{base}-queues.json").read_text())
        q3 = next(q for q in queue["queues"] if q["queue_id"] == 3)
        readers = []
        for item in q3["entries"]:
            if item.get("handler") is None:
                continue
            end = min((pc for pc in funcs if pc > item["handler"]), default=item["handler"] + 0x100)
            function = [op for pc, op in rows if item["handler"] <= pc < end]
            if "call8 0x000029f8" in function:
                readers.append(item["message_id"])
        if readers != [0x2A, 0x98]:
            raise ValueError(f"{label}: generic Q3 SMN read helper callers changed: {readers}")
        entry_2a = queue_entry(base, 0x2A)
        fw_body = (ROOT / "extracted/smu/body" / f"SMU_OFFCHIP_FW~0x8_{version}.body.bin").read_bytes()
        _handler, _worker, flags = struct.unpack_from("<IBB", fw_body, entry_2a["entry_offset"] + 4)
        required = flags & 0x7F
        if required != 2:
            raise ValueError(f"{label}: Q3:0x2a required mask changed: {required:#x}")
        reader_rows.append(f"| {label} | `0x2a` (required-mask `0x2`, protected read) and `0x98` (unmasked readback discarded) | `0x{required:x}` |")

    print("\nQ3 read-helper cross-check (whole handlers, saved 4700S builds):")
    print("| Firmware | Q3 message(s) calling generic SMN read helper | Q3:0x2a required mask |")
    print("|---|---|---:|")
    print("\n".join(reader_rows))
    print("\nThe shared `0xfa8` helper stores its second argument through the per-context pointer selected by its first argument. In the nonzero Q3:0x98 path those arguments are the preserved request context (`a2`) and constant `1`. The BC EFI caller waits for Q3_RSP terminal status and returns that status to its caller; it does not receive the SMN readback. Thus even a successful fixed-`0xff` operation would not let that caller observe the register value through Q3:0x98. This does not rule out observing hardware through a separate independently established read path.")
    print("\nABI reference: Linux Xtensa ABI Interface, https://wiki.linux-xtensa.org/index.php?title=ABI_Interface")


if __name__ == "__main__":
    main()
