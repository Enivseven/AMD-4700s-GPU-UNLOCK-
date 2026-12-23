#!/usr/bin/env python3
"""Trace direct Cezanne AGESA SVC #0x61 calls against PSP SVC dispatch routes.

Static offline analysis only. It does not execute PSP/AGESA code or establish
the semantic name of the state stored by this service.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN


def disassemble_thumb(body: bytes, body_offset: int, length: int = 0x40, address: int | None = None) -> list[dict]:
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    if address is None:
        address = body_offset
    return [
        {"va": i.address, "bytes": i.bytes.hex(), "mnemonic": i.mnemonic, "op_str": i.op_str}
        for i in md.disasm(body[body_offset:body_offset + length], address)
    ]


def parse_stage2(path: Path, svc_id: int) -> dict:
    image = path.read_bytes()
    magic = image.find(b"$PS1")
    if magic < 0x10:
        raise ValueError(f"PSP header not found: {path}")
    header_start = magic - 0x10
    load = struct.unpack_from("<I", image, header_start + 0x68)[0]
    body_size = struct.unpack_from("<I", image, header_start + 0x14)[0]
    body_start = header_start + 0x100
    body = image[body_start:body_start + body_size]
    handler = struct.unpack_from("<I", body, 0x28)[0]

    arm = Cs(CS_ARCH_ARM, CS_MODE_LITTLE_ENDIAN)
    thumb = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    dispatcher = tbb = None
    for insn in arm.disasm(body[handler - load:handler - load + 0x100], handler):
        if insn.mnemonic != "ldr" or not insn.op_str.startswith("ip, [pc") or "#" not in insn.op_str:
            continue
        displacement = int(insn.op_str.rsplit("#", 1)[1].rstrip("]"), 0)
        literal_va = insn.address + 8 + displacement
        literal_offset = literal_va - load
        if not 0 <= literal_offset <= len(body) - 4:
            continue
        pointer = struct.unpack_from("<I", body, literal_offset)[0]
        if not pointer & 1:
            continue
        target = pointer & ~1
        candidates = list(thumb.disasm(body[target - load:target - load + 0x200], target))
        candidate_tbb = next((x for x in candidates if x.mnemonic == "tbb"), None)
        if candidate_tbb:
            dispatcher, tbb = target, candidate_tbb.address
            break
    if tbb is None:
        raise ValueError(f"TBB service dispatcher not found: {path}")

    tbb_stream = list(thumb.disasm(body[tbb - load - 0x20:tbb - load + 4], tbb - 0x20))
    bound = None
    for insn in tbb_stream:
        if insn.mnemonic in ("cmp", "cmp.w") and "#" in insn.op_str:
            try:
                bound = int(insn.op_str.rsplit("#", 1)[1], 0)
            except ValueError:
                pass
    if bound is None:
        raise ValueError(f"TBB service-range guard not resolved: {path}")
    if svc_id >= bound:
        return {
            "file": str(path),
            "sha256": hashlib.sha256(image).hexdigest(),
            "load_address": load,
            "signed_body_size": body_size,
            "svc_id": svc_id,
            "dispatcher_va": dispatcher,
            "tbb_va": tbb,
            "tbb_range_exclusive": bound,
            "supported_by_table_range": False,
            "reason": "service ID is outside the TBB range",
        }
    table_va = tbb + 4
    table_byte = body[table_va - load + svc_id]
    first_va = table_va + 2 * table_byte
    first = next(thumb.disasm(body[first_va - load:first_va - load + 4], first_va))
    target_va = int(first.op_str.lstrip("#"), 0) if first.mnemonic == "b" else first_va
    instructions = disassemble_thumb(body, target_va - load, 0x50, target_va)
    store_path = []
    branch = next((i for i in instructions if i["mnemonic"] == "b" and i["va"] < target_va + 0x10), None)
    if branch:
        branch_va = int(branch["op_str"].lstrip("#"), 0)
        store_path = disassemble_thumb(body, branch_va - load, 0x10, branch_va)

    # SVC 0x61's first handler instruction loads an embedded pointer literal.
    state_pointer = None
    if instructions and instructions[0]["mnemonic"] == "ldr" and "[pc" in instructions[0]["op_str"]:
        op = instructions[0]["op_str"]
        displacement = int(op.rsplit("#", 1)[1].rstrip("]"), 0)
        pc = (target_va + 4) & ~3
        literal_va = pc + displacement
        state_pointer = struct.unpack_from("<I", body, literal_va - load)[0]

    return {
        "file": str(path),
        "sha256": hashlib.sha256(image).hexdigest(),
        "load_address": load,
        "signed_body_size": body_size,
        "svc_id": svc_id,
        "dispatcher_va": dispatcher,
        "tbb_va": tbb,
        "tbb_range_exclusive": bound,
        "supported_by_table_range": True,
        "table_byte": table_byte,
        "first_route_va": first_va,
        "handler_va": target_va,
        "handler_instructions": instructions,
        "branch_target_instructions": store_path,
        "state_pointer_literal_value": state_pointer,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--modules-dir", type=Path, default=Path("extracted/public-czn-agesa-modules"))
    ap.add_argument("--stage2-pre-svc", type=Path, default=Path("originals/public-cezanne-psp/history/3e4a2e53-TypeId0x01_PspBootLoader_CZN.sbin"))
    ap.add_argument("--stage2-2021", type=Path, default=Path("originals/public-cezanne-psp/history/163812cb-TypeId0x01_PspBootLoader_CZN.sbin"))
    ap.add_argument("--stage2-current", type=Path, default=Path("originals/public-cezanne-psp/TypeId0x73_PspBootLoader_AB_CZN.sbin"))
    ap.add_argument("--json", type=Path, required=True)
    args = ap.parse_args()

    svc_pattern = b"\x61\xdf"
    callsites = []
    module_hashes = {}
    for path in sorted(args.modules_dir.glob("*.bin")):
        module = path.read_bytes()
        module_hashes[str(path)] = hashlib.sha256(module).hexdigest()
        for offset in range(0, len(module) - 1, 2):
            if module[offset:offset + 2] == svc_pattern:
                start = max(0, offset - 0x1c)
                callsites.append({
                    "module": str(path),
                    "file_offset": offset,
                    "context": disassemble_thumb(module, start, 0x40),
                })

    result = {
        "modules_dir": str(args.modules_dir),
        "module_hashes": module_hashes,
        "svc_0x61_thumb_callsites": callsites,
        "stage2_pre_svc": parse_stage2(args.stage2_pre_svc, 0x61),
        "stage2_2021": parse_stage2(args.stage2_2021, 0x61),
        "stage2_current": parse_stage2(args.stage2_current, 0x61),
        "limits": [
            "An aligned Thumb SVC immediate is identified statically; reachability is not proven by this byte scan alone.",
            "The SVC handler routes service 0x61 to a first-argument 32-bit state store; the variable has no recovered symbol name.",
            "The Cezanne release note labels a service for setting iGPU-disabled state, but no symbol or argument ABI ties that note uniquely to SVC 0x61.",
            "Cezanne firmware behavior does not imply the 4700S uses the same service or hardware sequence.",
        ],
    }
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
