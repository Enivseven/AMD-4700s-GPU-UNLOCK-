#!/usr/bin/env python3
"""Trace public Cezanne PSP Stage-2 SVC 0x28 request shape, offline."""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN
from trace_czn_svc61_state import parse_stage2

ROOT = Path(__file__).resolve().parents[1]
IMAGES = [
    ROOT / "originals/public-cezanne-psp/history/3e4a2e53-TypeId0x01_PspBootLoader_CZN.sbin",
    ROOT / "originals/public-cezanne-psp/history/163812cb-TypeId0x01_PspBootLoader_CZN.sbin",
    ROOT / "originals/public-cezanne-psp/TypeId0x73_PspBootLoader_AB_CZN.sbin",
]
OUT = ROOT / "logs/abl/czn-svc28-abi-crosscheck.json"
MD = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)


def disasm(body: bytes, load: int, va: int, size: int = 0x50) -> list[dict]:
    off = va - load
    return [{"va": i.address, "bytes": i.bytes.hex(), "mnemonic": i.mnemonic,
             "op_str": i.op_str} for i in MD.disasm(body[off:off + size], va)]


def main() -> None:
    results = []
    for path in IMAGES:
        img = path.read_bytes()
        parsed = parse_stage2(path, 0x28)
        marker = img.find(b"$PS1")
        hs = marker - 0x10
        load = struct.unpack_from("<I", img, hs + 0x68)[0]
        body_size = struct.unpack_from("<I", img, hs + 0x14)[0]
        body = img[hs + 0x100:hs + 0x100 + body_size]
        insns = parsed["handler_instructions"]
        ix = next(i for i, x in enumerate(insns)
                  if x["mnemonic"] == "ldm.w" and x["op_str"] == "r4, {r0, r1, r2}")
        bl = next(x for x in insns[ix + 1:ix + 3] if x["mnemonic"] == "bl")
        target = int(bl["op_str"].lstrip("#"), 0)
        results.append({
            "image": str(path.relative_to(ROOT)),
            "image_sha256": hashlib.sha256(img).hexdigest(),
            "load_address": load,
            "svc28_handler_va": parsed["handler_va"],
            "request_tuple_load": insns[ix],
            "generic_smu_request_call": bl,
            "generic_helper_va": target,
            "handler_context": insns[max(0, ix - 3):ix + 3],
            "helper_instructions": disasm(body, load, target, 0x50),
        })
    OUT.write_text(json.dumps({
        "scope": "Three public Cezanne PSP Stage-2 binaries, offline static disassembly",
        "results": results,
        "limits": [
            "Cezanne Stage 2 is a cross-generation reference, not the 4700S PSP receiver.",
            "The trace establishes the call tuple and a mediated request path in these binaries; it does not prove message 0x0b is accepted or causes GPU power-up.",
            "No 4700S or BC-250 hardware, firmware, or register was accessed or changed.",
        ],
    }, indent=2) + "\n")
    print(OUT.relative_to(ROOT))
    for x in results:
        print(x["image"], hex(x["svc28_handler_va"]), hex(x["generic_helper_va"]),
              x["generic_smu_request_call"]["op_str"])


if __name__ == "__main__":
    main()
