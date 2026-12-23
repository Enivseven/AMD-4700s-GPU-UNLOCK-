#!/usr/bin/env python3
"""Export offline-only C03 volatile-SRAM RPC candidate bytes from a Ghidra TSV."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ASSEMBLY = ROOT / "logs/xtensa/c03-rpc-assembly-candidate.tsv"
DEFAULT_BODY = ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin"
DEFAULT_OUT = ROOT / "extracted/patch-candidates/c03-rpc-volatile"
HOOK = 0x1BA62
STUB = 0x12000
STUB_SIZE = 0x48


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    assembly = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ASSEMBLY
    body_path = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_BODY
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else DEFAULT_OUT
    body = body_path.read_bytes()

    rows: dict[int, bytes] = {}
    for line in assembly.read_text().splitlines()[1:]:
        if not line.strip():
            continue
        address, encoded, _instruction = line.split("\t", 2)
        rows[int(address, 16)] = bytes.fromhex(encoded)

    hook = rows.get(HOOK)
    if hook is None or len(hook) != 3:
        raise SystemExit("expected a three-byte jump at C03 hook address 0x1ba62")
    stub = bytearray()
    pc = STUB
    while pc < STUB + STUB_SIZE:
        encoded = rows.get(pc)
        if encoded is None:
            raise SystemExit(f"missing assembled instruction at {pc:#x}")
        stub.extend(encoded)
        pc += len(encoded)
    if len(stub) != STUB_SIZE:
        raise SystemExit(f"unexpected RPC stub size {len(stub):#x}, expected {STUB_SIZE:#x}")

    original_hook = body[HOOK : HOOK + len(hook)]
    original_stub = body[STUB : STUB + len(stub)]
    if any(original_stub):
        raise SystemExit("C03 static body at proposed stub address is not entirely zero")

    out.mkdir(parents=True, exist_ok=True)
    (out / "hook.bin").write_bytes(hook)
    (out / "rpc_stub.bin").write_bytes(stub)
    manifest = {
        "artifact_kind": "offline candidate for volatile SMU SRAM only; not a firmware image",
        "target": "AMD 4700S C03 PMFW 0.46.D.0",
        "source_body": str(body_path.relative_to(ROOT)),
        "source_body_sha256": sha256(body),
        "assembly_tsv": str(assembly.relative_to(ROOT)),
        "assembly_tsv_sha256": sha256(assembly.read_bytes()),
        "upstream_source": "/home/user/bc250-efi-core-unlock/bc250-smu-unlock/patches/rpc.s",
        "upstream_commit": "f5886d015af9019a30bd402c35e011beded07b61",
        "bc3_assembly_reproduction": "the same Ghidra assembler reproduces the upstream patches.hex RPC body (72 bytes) and BC3 hook bytes exactly",
        "hook": {
            "address": f"0x{HOOK:05x}",
            "original_bytes": original_hook.hex(),
            "candidate_bytes": hook.hex(),
            "instruction": "j 0x12000",
            "original_c03_instructions": ["mov.n a10,a2", "movi a11,0xff (first byte overlaps)"],
            "return_address": "0x1ba6a",
        },
        "rpc_stub": {
            "address": f"0x{STUB:05x}",
            "length": len(stub),
            "original_static_bytes_sha256": sha256(original_stub),
            "candidate_bytes_sha256": sha256(bytes(stub)),
            "scratch_structure": "function pointer + five arguments at 0x12080; result at +0x18",
            "queue_completion": "uses queue base pointer slot 0x0ba0 and status pointer at descriptor +0x10",
            "return_jump": "0x1ba6a",
        },
        "limits": [
            "No runtime address was written and no hardware was accessed.",
            "Static zero bytes do not prove 0x12000 is writable or executable SMU SRAM.",
            "This does not modify or bypass the signed PSP firmware image.",
            "The ring corruption, transfer-table state, trigger selector, cleanup, and GPU startup remain unverified.",
            "Do not apply to SPI flash or execute on hardware based on this artifact.",
        ],
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    report = f"""# C03 volatile-SRAM RPC candidate (offline only)

This directory contains a candidate runtime SMU patch assembled offline for C03 PMFW 0.46.D.0. It is **not** a BIOS image and is not an executable unlock utility.

- Hook address: `0x{HOOK:05x}`; original bytes `{original_hook.hex()}`, candidate jump bytes `{hook.hex()}` (`j 0x12000`). The three-byte jump replaces the two-byte `mov.n a10,a2` and overlaps one byte of the next instruction.
- Stub address: `0x{STUB:05x}`, {len(stub)} bytes in `rpc_stub.bin`; it reads the function pointer and five arguments from `0x12080`, calls the function, stores its result, writes queue completion status, then returns to `0x1ba6a`.
- The assembly reproduces the public BC BIOS3 byte stream exactly when assembled with its BC3 addresses; the C03 variant changes the hook jump and final return target. See the adjacent Ghidra assembly TSVs.
- Source was pinned from `bc250-efi-core-unlock` commit `f5886d015af9019a30bd402c35e011beded07b61`; BC3 assembly output was byte-compared with its embedded `patches.hex` before producing this candidate.
- Target body SHA-256: `{sha256(body)}`.

This artifact has **not** been run. C03 SRAM writability/executability at `0x12000`, dynamic transfer-table state, the corruption chain, safe cleanup, and GPU behavior are unverified. It makes no persistent firmware change and does not bypass PSP signature verification. Do not write it to SPI flash or execute it on either board.
"""
    (out / "README.md").write_text(report)
    print(f"Exported offline candidate to {out}")


if __name__ == "__main__":
    main()
