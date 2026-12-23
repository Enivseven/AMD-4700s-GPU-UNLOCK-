#!/usr/bin/env python3
"""Decode the SMU queue dispatcher permission predicate from saved disassembly."""
from __future__ import annotations

import struct
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTR = ROOT / "logs/xtensa"
BODIES = ROOT / "extracted/smu/body"
IMAGES = [
    ("BC P5 0.58.7.1", "bc250-smu0587", "0.58.7.1"),
    ("4700S board 0.46.E.0", "board-smu046e", "0.46.E.0"),
    ("4700S C03 0.46.D.0", "c03-smu046d", "0.46.D.0"),
    ("4700S C06 0.46.10.0", "c06-smu04610", "0.46.10.0"),
    ("4700S C07 0.46.11.0", "c07-smu04611", "0.46.11.0"),
    ("4700S C0A 0.46.12.0", "c0a-smu04612", "0.46.12.0"),
]
EXPECTED = {
    0xEF9: "l32r a14, 0x00000b8c",
    0xEFC: "l32i a10, a13, 0x240",
    0xEFF: "extui a12, a12, 0x0, 0x7",
    0xF02: "l32i a14, a14, 0x64",
    0xF05: "and a10, a10, a15",
    0xF08: "s32i a10, a13, 0x240",
    0xF0B: "beqz.n a14, 0x00000f1c",
    0xF0D: "l32r a8, 0x00000b94",
    0xF10: "l32r a9, 0x00000b90",
    0xF16: "l32i a8, a8, 0x264",
    0xF19: "bne a8, a9, 0x00000f24",
    0xF1C: "movi.n a9, 0x2",
    0xF1E: "or a10, a10, a9",
    0xF21: "s32i a10, a13, 0x240",
    0xF24: "ball 0x00000f31, a10, a12",
    0x1B050: "l32i a8, a8, 0x3c0",
    0x1B053: "and a8, a8, a10",
    0x1B056: "extui a8, a8, 0x13, 0xd",
    0x1B059: "s32i a8, a9, 0x64",
}


def load_rows(base: str) -> list[tuple[int, str]]:
    rows = []
    for line in (INSTR / f"{base}-body.instructions.tsv").read_text().splitlines()[1:]:
        addr, _, asm = line.split("\t", 2)
        rows.append((int(addr, 16), asm))
    return rows


def function_end(base: str, pc: int) -> int:
    starts = []
    for line in (INSTR / f"{base}-body.functions.tsv").read_text().splitlines()[1:]:
        fields = line.split("\t")
        if fields and fields[0]:
            starts.append(int(fields[0], 16))
    return min((start for start in starts if start > pc), default=0xFFFFFFFF)


def main() -> None:
    print("# Q3 dispatcher permission predicate audit")
    print("Static disassembly and extracted-image checks only; no SMU command was sent.")
    print("\n| Firmware | context root | flag writer | source register | sampled bit | dispatcher status check | Q3:0x98 required mask |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    reference = None
    for label, base, version in IMAGES:
        rows = load_rows(base)
        op = dict(rows)
        for pc, expected in EXPECTED.items():
            if op.get(pc) != expected:
                raise ValueError(f"{label}: expected {expected!r} at {pc:#x}, found {op.get(pc)!r}")
        body = (BODIES / f"SMU_OFFCHIP_FW~0x8_{version}.body.bin").read_bytes()
        queue_map = json.loads((INSTR / f"{base}-queues.json").read_text())
        q3 = next(q for q in queue_map["queues"] if q["queue_id"] == 3)
        q398 = next(e for e in q3["entries"] if e["message_id"] == 0x98)
        _, _, q398_flags = struct.unpack_from("<IBB", body, q398["entry_offset"] + 4)
        q398_required = q398_flags & 0x7F
        if q398_required != 0:
            raise ValueError(f"{label}: Q3:0x98 unexpectedly requires permission {q398_required:#x}")
        root = struct.unpack_from("<I", body, 0xB8C)[0]
        mmio = struct.unpack_from("<I", body, 0xB94)[0]
        expected_mmio_value = struct.unpack_from("<I", body, 0xB90)[0]
        if expected_mmio_value != 0x80000000:
            raise ValueError(f"{label}: unexpected MMIO comparison literal {expected_mmio_value:#x}")

        # The startup initializer reads a base literal plus 0x3c0, masks bit
        # 19, shifts it to bit zero, then stores it to context-root + 0x64.
        startup_ops = dict((pc, asm) for pc, asm in rows if 0x1B039 <= pc <= 0x1B059)
        if startup_ops.get(0x1B044) is None or startup_ops.get(0x1B047) is None or startup_ops.get(0x1B04A) is None:
            raise ValueError(f"{label}: missing startup field literals")
        def literal(pc: int) -> int:
            asm = startup_ops[pc]
            target = int(asm.rsplit("0x", 1)[1], 16)
            return struct.unpack_from("<I", body, target)[0]
        status_base = literal(0x1B044)
        bit_mask = literal(0x1B047)
        if status_base != 0x0120FE00 or bit_mask != 0x00080000:
            raise ValueError(f"{label}: unexpected startup status base/mask {status_base:#x}/{bit_mask:#x}")
        if struct.unpack_from("<I", body, 0xB94)[0] + 0x264 != 0x03210064:
            raise ValueError(f"{label}: unexpected dispatcher status address")

        # Find L32R sites whose literal resolves to this context root, then check
        # the small straight-line use windows for direct stores to its +0x64.
        root_sites = []
        for pc, asm in rows:
            if not asm.startswith("l32r "):
                continue
            target = int(asm.rsplit("0x", 1)[1], 16)
            if target + 4 <= len(body) and struct.unpack_from("<I", body, target)[0] == root:
                root_sites.append((pc, asm.split()[1].rstrip(",")))
        direct_writers = []
        for pc, reg in root_sites:
            end = function_end(base, pc)
            snippet = [(a, s) for a, s in rows if pc <= a < end]
            for _, asm in snippet:
                fields = asm.replace(",", " ").split()
                # Direct stores require the original root register to remain
                # the base. This deliberately does not claim alias analysis.
                if fields and fields[0] in {"s32i", "s16i", "s8i", "s32i.n", "s16i.n", "s8i.n"}:
                    if len(fields) >= 4 and fields[2] == reg and fields[3] == "0x64":
                        direct_writers.append((_, reg))
        row = (op[0xEFF], op[0xEFC], expected_mmio_value)
        if reference is None:
            reference = row
        elif row != reference:
            raise ValueError(f"{label}: dispatcher predicate or compare literal differ: {row!r}")
        if not direct_writers:
            raise ValueError(f"{label}: no direct context-root+0x64 writer found")
        writer_pc, _ = min(direct_writers)
        source_addr = status_base + 0x3C0
        sampled_bit = (bit_mask.bit_length() - 1) - 0x13
        if sampled_bit != 0:
            raise ValueError(f"{label}: expected single-bit startup extraction, got output bit {sampled_bit}")
        print(f"| {label} | `{root:#x}` (`+0x64` at `{root + 0x64:#x}`) | `{writer_pc:#x}` | `{source_addr:#x}` | bit 19 → flag bit 0 | `{mmio + 0x264:#x} == {expected_mmio_value:#x}` | `{q398_required}` (passes this required-mask check) |")

    print("\nInterpretation: descriptor flags bits 0–6 are a required permission mask; Q3 secure entries require bit 1 (mask 2). The SMU startup function at 0x1b024 reads 32-bit status at `0x0120fe00 + 0x3c0 = 0x012101c0`, masks bit 19 (`0x00080000`), shifts it down, and stores the resulting 0/1 to context-root+0x64. The queue dispatcher first clears permission bit 1. If that startup flag is zero, it restores bit 1 immediately; if the flag is nonzero, it restores bit 1 only when a read of `0x0320fe00 + 0x264 = 0x03210064` equals `0x80000000`. Thus denial occurs when the flag is nonzero AND the internal status read differs from `0x80000000`. This startup/dispatch structure and the relevant literals match in all six sampled bodies. Q3:0x98 has required mask zero in every image; this permission bit does not gate it. This is a static dispatcher inference, not proof the mailbox can be submitted or that the handler has a useful GPU effect. Host reads of similarly named/global addresses do not establish the value seen by the SMU's local MMIO read.")


if __name__ == "__main__":
    main()
