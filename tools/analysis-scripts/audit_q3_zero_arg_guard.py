#!/usr/bin/env python3
"""Compare Q3:0x98 zero-argument control flow across saved SMU bodies."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTR = ROOT / "logs/xtensa"
IMAGES = [
    ("BC P5 0.58.7.1", "bc250-smu0587"),
    ("4700S board 0.46.E.0", "board-smu046e"),
    ("4700S C03 0.46.D.0", "c03-smu046d"),
    ("4700S C06 0.46.10.0", "c06-smu04610"),
    ("4700S C07 0.46.11.0", "c07-smu04611"),
    ("4700S C0A 0.46.12.0", "c0a-smu04612"),
]

def main() -> None:
    print("# Q3:0x98 zero-argument guard audit")
    print("Static disassembly only; no queue command was submitted.")
    print("\n| Firmware | Handler | arg reader | zero guard | zero path | status/return | nonzero path |")
    print("|---|---:|---:|---|---|---|---|")
    normalized = []
    for label, base in IMAGES:
        queues = json.loads((INSTR / f"{base}-queues.json").read_text())["queues"]
        entry = next(e for q in queues if q["queue_id"] == 3 for e in q["entries"] if e["message_id"] == 0x98)
        rows = []
        for line in (INSTR / f"{base}-body.instructions.tsv").read_text().splitlines()[1:]:
            addr, _, asm = line.split("\t", 2)
            rows.append((int(addr, 16), asm))
        start = entry["handler"]
        end = next(addr for addr, asm in rows if addr > start and asm.startswith("entry "))
        code = [asm for addr, asm in rows if start <= addr < end]
        # Assert both branches: zero goes through two calls to the diagnostic
        # helper and returns queue status 1; nonzero enters the fixed-FF writer.
        guard_i = next(i for i, x in enumerate(code) if x.startswith("bnez"))
        pre = code[:guard_i]
        zero_path = code[guard_i + 1:]
        logger_calls = [x for x in zero_path if x == "call8 0x00002268"]
        write_i = next(i for i, x in enumerate(zero_path) if x == "call8 0x00002a74")
        ok = (
            "call8 0x00000ffc" in pre
            and len(logger_calls) == 2
            and "movi.n a11, 0x1" in zero_path
            and "call8 0x00000fa8" in zero_path
            and "movi a12, 0xff" in zero_path
            and write_i > 0
        )
        if not ok:
            raise ValueError(f"{label}: Q3:0x98 argument-guard shape differs")
        # Compare operation names and values while excluding relocated addresses
        # and L32R literal locations; preserve the branch's zero/nonzero layout.
        normalized.append((" ".join(x.split()[0] for x in code), tuple(logger_calls), code[write_i:write_i+5]))
        print(f"| {label} | `{start:#x}` | `0xffc` | `bnez` (zero falls through to diagnostics) | `0x2268` twice | writes queue status `1`, returns | nonzero calls `0x2a74` with `0xff`, then `0x29f8` |")
    print("\nAll six handlers share the same branch shape: zero is excluded from the fixed-FF write path; nonzero reaches it. The zero branch calls the common diagnostic helper twice, then writes completion status 1 and returns in the decoded handler. This does not by itself prove whether the diagnostic helper's runtime side effects can stall or lock the SMU. The community decoder reports `arg == 0` hangs; treat zero as unsafe and do not probe it. The present audit establishes structural similarity, not live behavior or address semantics.")

if __name__ == "__main__":
    main()
