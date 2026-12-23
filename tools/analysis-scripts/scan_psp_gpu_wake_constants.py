#!/usr/bin/env python3
"""Literal-only scan of extracted PSP payloads for documented GPU wake constants.

This is a triage aid, not proof that a firmware image lacks equivalent code:
addresses may be computed, split into immediates, compressed, or encoded differently.
Original extracted firmware files are read only.
"""
from pathlib import Path
import hashlib

ROOT = Path(__file__).resolve().parents[1]
PSP = ROOT / "extracted" / "psp"
NEEDLES = {
    0x0100B00C: "SMN handshake address",
    0x0100B034: "SMN handshake address",
    0x0900B00C: "global-alias handshake address",
    0x0900B034: "global-alias handshake address",
    0x0002A344: "BC SMU credit routine offset",
    0x0002A9D4: "BC SMU GTS/TSC routine offset",
    0x75767570: "handshake data constant",
}

for path in sorted(p for p in PSP.rglob("*") if p.is_file()):
    try:
        data = path.read_bytes()
    except OSError as exc:
        print(f"READ-ERROR\t{path.relative_to(ROOT)}\t{exc}")
        continue
    found = []
    for value, label in NEEDLES.items():
        needle = value.to_bytes(4, "little")
        offsets = []
        start = 0
        while (at := data.find(needle, start)) >= 0:
            offsets.append(at)
            start = at + 1
        if offsets:
            found.append((value, label, offsets))
    if found:
        digest = hashlib.sha256(data).hexdigest()
        print(f"FILE\t{path.relative_to(ROOT)}\tbytes={len(data)}\tsha256={digest}")
        for value, label, offsets in found:
            print(f"HIT\t0x{value:08x}\t{label}\toffsets=" + ",".join(f"0x{x:x}" for x in offsets))
    else:
        print(f"NO-LITERAL-HIT\t{path.relative_to(ROOT)}\tbytes={len(data)}")
