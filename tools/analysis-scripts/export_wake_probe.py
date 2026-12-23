#!/usr/bin/env python3
"""Export an offline-only C03 SMU SRAM wake-handshake probe from Ghidra TSV."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "extracted/patch-candidates/c03-rpc-volatile/wake-probe"
BODY = ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin"
TSV = DIR / "wake_probe.tsv"
DISASM = DIR / "wake_probe.disasm.tsv"
ASM = DIR / "wake_probe.s"
START = 0x12100
STATIC_ZERO_END = 0x1228A


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    body = BODY.read_bytes()
    rows = []
    for line in TSV.read_text().splitlines()[1:]:
        if not line.strip():
            continue
        address, encoded, instruction = line.split("\t", 2)
        rows.append((int(address, 16), bytes.fromhex(encoded), instruction))
    if not rows or rows[0][0] != START:
        raise SystemExit("candidate must begin at 0x12100")
    pc = START
    code = bytearray()
    for address, encoded, _instruction in rows:
        if address != pc:
            raise SystemExit(f"non-contiguous code at {address:#x}, expected {pc:#x}")
        code.extend(encoded)
        pc += len(encoded)
    end = pc
    if end > STATIC_ZERO_END:
        raise SystemExit(f"candidate ends beyond static zero run: {end:#x}")
    if any(body[START:end]):
        raise SystemExit("candidate range is not all zero in the C03 static body")
    if START < 0x120A0 or end > 0x1228A:
        raise SystemExit("candidate overlaps RPC/scratch area or leaves known zero run")

    instructions = [row[2] for row in rows]
    required = [
        "s32i a4, a3, 0x20c",
        "or a8, a8, a9",
        "s32i a8, a3, 0x234",
        "bbsi a8, 1, 0x12185",
        "bnez a9, 0x12157",
        "movi a9, -2",
        "or a8, a8, a10",
        "s32i a8, a3, 0x234",
    ]
    for text in required:
        if text not in instructions:
            raise SystemExit(f"missing expected operation: {text}")

    binary = bytes(code)
    # Independently re-imported raw-binary Ghidra disassembly must account for
    # every byte at the intended address before refreshing the artifact.
    decoded_rows = []
    for line in DISASM.read_text().splitlines()[1:]:
        if not line.strip():
            continue
        address, length, encoded, instruction, flows = line.split("\t", 4)
        decoded_rows.append((int(address, 16), int(length), bytes.fromhex(encoded), instruction, flows))
    decoded_pc = START
    decoded = bytearray()
    for address, length, encoded, _instruction, _flows in decoded_rows:
        if address != decoded_pc or length != len(encoded):
            raise SystemExit(f"independent decode discontinuity/length mismatch at {address:#x}")
        decoded.extend(encoded)
        decoded_pc += length
    if bytes(decoded) != binary:
        raise SystemExit("independent raw-binary disassembly does not reproduce payload bytes")
    decoded_text = "\n".join(row[3] for row in decoded_rows)
    for branch in ("0x00012180", "0x00012185", "0x00012157"):
        if branch not in decoded_text:
            raise SystemExit(f"independent disassembly missing expected branch target {branch}")

    (DIR / "wake_probe.bin").write_bytes(binary)
    manifest = {
        "artifact_kind": "offline candidate SMU-local runtime payload; not a firmware image or runnable unlock utility",
        "target": "AMD 4700S C03 PMFW 0.46.D.0",
        "source_body": str(BODY.relative_to(ROOT)),
        "source_body_sha256": sha256(body),
        "source_assembly": str(ASM.relative_to(ROOT)),
        "source_assembly_sha256": sha256(ASM.read_bytes()),
        "assembler_listing": str(TSV.relative_to(ROOT)),
        "assembler_listing_sha256": sha256(TSV.read_bytes()),
        "independent_raw_binary_disassembly": str(DISASM.relative_to(ROOT)),
        "independent_raw_binary_disassembly_sha256": sha256(DISASM.read_bytes()),
        "payload": {
            "address": f"0x{START:05x}",
            "end_exclusive": f"0x{end:05x}",
            "length": len(binary),
            "sha256": sha256(binary),
            "original_static_body_range_is_zero": True,
            "not_overlapping_rpc_stub_or_scratch": True,
        },
        "behavior": {
            "preexisting_ack_bit_1": "return 2 without writing",
            "handshake": "write 0x75767570 to local 0x0100b00c; set bit 0 in local 0x0100b034; poll bit 1 for at most 65536 iterations",
            "ack_seen": "return 1; this confirms only that bit 1 read high after the request",
            "timeout": "restore request bit 0 to its pre-request value and return 0; timing word 0x0100b00c remains changed",
        },
        "limits": [
            "Assembled offline with Ghidra; no live SMU call or hardware operation was performed.",
            "Static zero bytes do not prove this range is writable or executable SMU SRAM at runtime.",
            "The SMN/PMFW-local address behavior on 4700S is not validated; C03's existing use of 0x0100b034 is a different bit-2 transfer path.",
            "A loop-count cutoff is not a calibrated time limit; an individual local-bus read could still stall.",
            "The payload only probes the BC request/acknowledgment handshake. It omits BC post-ack writes, timing transfer, credit/context restore, and GFX/UMC setup.",
            "A return value of 1 does not prove GC initialization, CU execution, GDDR6 access, PCI readiness, Vulkan compute, or LLM inference.",
            "Do not flash this payload or execute it on either board based on this offline artifact.",
        ],
    }
    (DIR / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (DIR / "README.md").write_text(f"""# C03 handshake-only wake probe (offline artifact)\n\nThis is a {len(binary)}-byte Xtensa function assembled for candidate SMU SRAM address `0x{START:05x}`. It is **not** a BIOS image, is not a runnable unlock tool, and has not been executed.\n\n## Behavior\n\n- If bit 1 of local `0x0100b034` is already high, returns `2` without writing.\n- Otherwise writes `0x75767570` to local `0x0100b00c`, sets bit 0 at local `0x0100b034`, and polls bit 1 for at most 65,536 iterations.\n- Returns `1` if bit 1 is observed after the request. This is only an acknowledgement observation.\n- On timeout, restores bit 0 to its pre-request state and returns `0`. The timing word remains changed.\n\nThe addresses and request value reproduce the BC P5 SMU routine at `0x2a2f4`; see `../../../../logs/xtensa/bc-startup-runtime-port-dependency-audit-2026-12-14.md`. The count is not calibrated to elapsed time. The probe does not run BC's later `0x0100b004/0x0100b008` writes, timing helper, credit restore, or context setup, so even a return of `1` does not mean the GPU is usable.\n\nThe code occupies `0x{START:05x}–0x{end - 1:05x}` in a static zero run of the C03 body and does not overlap the proposed RPC stub (`0x12000–0x12047`) or its scratch block (`0x12080–0x1209f`). This is only static placement evidence: runtime SRAM mapping, write access, execution, address semantics, and hardware response are all unverified. An individual local-bus read may also stall despite the bounded loop.\n\n**Offline only. Do not flash or run this payload on the 4700S or BC-250.** Ghidra assembled the listing without modifying the imported program; no hardware was accessed.\n\n- Payload SHA-256: `{sha256(binary)}`\n- Manifest: `manifest.json`\n- Source: `wake_probe.s`\n- Reproducible instruction listing: `wake_probe.tsv`\n""")
    print(f"Exported {len(binary)}-byte offline probe at {START:#x}..{end:#x}; sha256 {sha256(binary)}")


if __name__ == "__main__":
    main()
