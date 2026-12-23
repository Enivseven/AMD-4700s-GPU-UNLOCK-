#!/usr/bin/env python3
"""Hash-check a candidate callback-loop function across archived 4700S SMUs.

This verifies the bytes and direct call-target shapes of the listed function.
It does NOT map that function to Q2:0x0A/subcommand 0x23; that mapping was
previously assumed and is withdrawn. See
logs/xtensa/q2-transfer-4700s-selector-map-2026-12-15.md for selector-specific
dispatch tracing. Static/offline analysis only; no mailbox or hardware access.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = {
    "board 0.46.E.0": ("board-smu046e", "SMU_OFFCHIP_FW~0x8_0.46.E.0.body.bin", 0x2FF1C),
    "C03 0.46.D.0": ("c03-smu046d", "SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin", 0x2FE4C),
    "C06 0.46.10.0": ("c06-smu04610", "SMU_OFFCHIP_FW~0x8_0.46.10.0.body.bin", 0x3000C),
    "C07 0.46.11.0": ("c07-smu04611", "SMU_OFFCHIP_FW~0x8_0.46.11.0.body.bin", 0x30004),
    "C0A 0.46.12.0": ("c0a-smu04612", "SMU_OFFCHIP_FW~0x8_0.46.12.0.body.bin", 0x302CC),
}


def load_function(lines: list[str], address: int) -> tuple[int, int]:
    for line in lines:
        fields = line.split("\t")
        if len(fields) == 3:
            try:
                if int(fields[0], 16) == address:
                    return address, int(fields[2])
            except ValueError:
                continue
    raise ValueError(f"no function boundary at {address:#x}")


def main() -> None:
    print("firmware\tq2_0a_handler_reference_only\tcandidate_loop_not_mapped_to_selector\tloop_bytes\tloop_sha256\tcallback_targets\tcallee_shapes")
    loop_hashes: set[str] = set()
    for label, (stem, body_name, loop_start) in VERSIONS.items():
        queue = json.loads((ROOT / f"logs/xtensa/{stem}-queues.json").read_text())
        handler = next(
            e["handler"]
            for q in queue["queues"] if q["queue_id"] == 2
            for e in q["entries"] if e["message_id"] == 0x0A
        )
        body = (ROOT / f"extracted/smu/body/{body_name}").read_bytes()
        fpath = ROOT / f"logs/xtensa/{stem}-body.functions.tsv"
        ipath = ROOT / f"logs/xtensa/{stem}-body.instructions.tsv"
        functions = fpath.read_text().splitlines()
        instructions = ipath.read_text().splitlines()
        _, loop_size = load_function(functions, loop_start)
        loop = body[loop_start:loop_start + loop_size]
        digest = hashlib.sha256(loop).hexdigest()
        loop_hashes.add(digest)

        calls = []
        for line in instructions:
            fields = line.split("\t")
            if len(fields) < 3:
                continue
            try:
                address = int(fields[0], 16)
            except ValueError:
                continue
            if loop_start <= address < loop_start + loop_size and "call8 0x" in fields[2]:
                calls.append(int(fields[2].rsplit("0x", 1)[1], 16))
        targets = list(dict.fromkeys(calls))
        # Five unique call targets: four callback steps plus one cleanup step.
        if len(targets) != 5:
            raise ValueError(f"{label}: expected five callback/cleanup targets, found {targets!r}")

        shapes = []
        for target in targets:
            _, size = load_function(functions, target)
            ins = []
            for line in instructions:
                fields = line.split("\t")
                if len(fields) < 3:
                    continue
                try:
                    address = int(fields[0], 16)
                    ins_size = int(fields[1])
                except ValueError:
                    continue
                if target <= address < target + size:
                    ins.append((ins_size, fields[2]))
            if ins == [(3, "entry a1, 0x20"), (2, "movi.n a2, 0x3"), (2, "retw.n")]:
                shapes.append("return3")
            elif ins == [(3, "entry a1, 0x20"), (2, "retw.n")]:
                shapes.append("void-return")
            else:
                shapes.append("other:" + ";".join(m for _, m in ins))
        if shapes.count("return3") != 4 or shapes.count("void-return") != 1:
            raise ValueError(f"{label}: unexpected callback bodies {shapes!r}")
        print(
            f"{label}\t{handler:#x}\t{loop_start:#x}\t{loop_size}\t{digest}\t"
            f"{','.join(hex(x) for x in targets)}\t{','.join(shapes)}"
        )
    if len(loop_hashes) != 1:
        raise SystemExit(f"transfer-loop byte hashes differ across images: {sorted(loop_hashes)}")


if __name__ == "__main__":
    main()
