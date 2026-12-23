#!/usr/bin/env python3
"""Statically trace an ARM PSP $PS1 SVC vector to a Thumb TBB dispatcher.

This targeted reader is for uncompressed Cezanne TypeId 0x73 stage-2 entries.
It performs no firmware execution or hardware access.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_LITTLE_ENDIAN, CS_MODE_THUMB


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("input", type=Path)
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--svc-id", type=lambda value: int(value, 0), default=0x28)
    args = ap.parse_args()
    image = args.input.read_bytes()
    magic = image.find(b"$PS1")
    if magic < 0x10:
        raise SystemExit("$PS1 header not found at expected entry offset")
    header_start = magic - 0x10
    header = image[header_start:header_start + 0x100]
    if len(header) != 0x100:
        raise SystemExit("truncated PSP header")
    signed_body_size = struct.unpack_from("<I", header, 0x14)[0]
    load_address = struct.unpack_from("<I", header, 0x68)[0]
    body_start = header_start + 0x100
    body = image[body_start:body_start + signed_body_size]
    if len(body) != signed_body_size:
        raise SystemExit("signed body extends past file")

    arm = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
    thumb = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    svc_vector_va = load_address + 0x28
    svc_handler_va = struct.unpack_from("<I", body, 0x28)[0]
    if not load_address <= svc_handler_va < load_address + len(body):
        raise SystemExit("SVC vector target is outside the signed body")

    handler_offset = svc_handler_va - load_address
    handler_instructions = list(arm.disasm(body[handler_offset:handler_offset + 0x100], svc_handler_va))
    dispatcher = None
    dispatcher_loader = None
    tbb_insn = None
    candidates = []
    for insn in handler_instructions:
        if insn.mnemonic != "ldr" or not insn.op_str.startswith("ip, [pc"):
            continue
        if "#" not in insn.op_str:
            continue
        disp_text = insn.op_str.rsplit("#", 1)[1].rstrip("]")
        displacement = int(disp_text, 0)
        literal_va = insn.address + 8 + displacement
        literal_offset = literal_va - load_address
        if not 0 <= literal_offset <= len(body) - 4:
            continue
        target = struct.unpack_from("<I", body, literal_offset)[0]
        if not target & 1:
            continue
        target_va = target & ~1
        target_offset = target_va - load_address
        if not 0 <= target_offset < len(body):
            continue
        stream = list(thumb.disasm(body[target_offset:target_offset + 0x200], target_va))
        tbb = next((x for x in stream if x.mnemonic == "tbb"), None)
        candidates.append({"ldr_va": insn.address, "literal_va": literal_va,
                           "target": target, "tbb_va": None if tbb is None else tbb.address})
        if tbb is not None:
            dispatcher, dispatcher_loader, tbb_insn = target_va, insn, tbb
            break
    if dispatcher is None or tbb_insn is None:
        raise SystemExit("could not resolve a Thumb TBB dispatcher through the SVC handler")

    dispatch_code = list(thumb.disasm(
        body[tbb_insn.address - load_address - 0x20:tbb_insn.address - load_address + 4],
        tbb_insn.address - 0x20,
    ))
    bound = None
    default_target = None
    for insn in dispatch_code:
        if insn.mnemonic in ("cmp", "cmp.w") and "#" in insn.op_str:
            try:
                bound = int(insn.op_str.rsplit("#", 1)[1], 0)
            except ValueError:
                pass
        if insn.mnemonic in ("bhs", "bcs"):
            try:
                default_target = int(insn.op_str.lstrip("#"), 0)
            except ValueError:
                pass
    if bound is None or default_target is None:
        raise SystemExit("could not resolve TBB's preceding range check/default branch")
    if args.svc_id >= bound:
        route = {"supported_by_table_range": False, "reason": "service id is outside TBB range"}
    else:
        tbb_va = tbb_insn.address
        tbb_offset = tbb_va - load_address
        table_va = tbb_va + 4
        table_offset = table_va - load_address
        entry_offset = table_offset + args.svc_id
        if not 0 <= entry_offset < len(body):
            raise SystemExit("TBB entry lies outside signed body")
        table_byte = body[entry_offset]
        target_va = table_va + 2 * table_byte
        target_offset = target_va - load_address
        route_insns = list(thumb.disasm(body[target_offset:target_offset + 0x20], target_va))
        route = {
            "supported_by_table_range": True,
            "table_va": table_va,
            "table_file_offset": body_start + table_offset,
            "table_byte_file_offset": body_start + entry_offset,
            "table_byte": table_byte,
            "first_target_va": target_va,
            "first_target_instructions": [
                {"va": i.address, "bytes": i.bytes.hex(), "mnemonic": i.mnemonic, "op_str": i.op_str}
                for i in route_insns[:6]
            ],
        }

    result = {
        "input": str(args.input),
        "sha256": hashlib.sha256(image).hexdigest(),
        "header": {"entry_header_file_offset": header_start, "version_bytes": list(header[0x63:0x5f:-1]),
                   "load_address": load_address, "signed_body_size": signed_body_size},
        "svc_vector_va": svc_vector_va,
        "svc_handler_va": svc_handler_va,
        "dispatcher_va": dispatcher,
        "dispatcher_pointer_load_va": dispatcher_loader.address,
        "tbb_va": tbb_insn.address,
        "tbb_range_exclusive": bound,
        "out_of_range_target_va": default_target,
        "svc_id": args.svc_id,
        "svc_route": route,
        "handler_pointer_candidates": candidates,
        "limits": [
            "Static disassembly only; this does not prove which PSP execution context an external ABL caller uses.",
            "The TBB route can enter shared or conditional code; the route alone does not establish runtime success.",
            "This does not identify the separately documented Cezanne iGPU-disabled service.",
        ],
    }
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
