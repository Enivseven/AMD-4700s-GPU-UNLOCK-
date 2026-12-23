#!/usr/bin/env python3
"""Offline scan of Wake and Break's four Navi31 profiles against 4700S C0A/BC P5 PSP artifacts.

This script does not import the downloaded exploit, issue PSP/PCI requests, or
modify firmware. It checks the source-defined exact preimage/site/cave anchors
against the archived images and extracted TOS bodies.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from struct import unpack_from

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT / "sources/community/wake-and-break"
PROFILES = {
    "a": dict(stock="source_stock.bin", site=0x9B28, cave=0x12CB8, helper=0x5600),
    "b": dict(stock="source_stock.bin", site=0x9B48, cave=0x12CD8, helper=0x5600),
    "c": dict(stock="source_stock_sosc.bin", site=0x99AC, cave=0x12AB8, helper=0x54F4),
    "d": dict(stock="source_stock_sosd.bin", site=0x9C80, cave=0x132A4, helper=0x5688),
}
CACHE_PROLOGUE = bytes.fromhex("70b522f01f04")
SITE_WORD = 0xF0074620
SPAN = 184

INPUTS = {
    "4700S C0A full SPI/update image": "extracted/images/4700s-c0a--C0A.fd",
    "4700S C0A raw TOS entry": "extracted/psp/4700s-c0a--C0A/PSP_FW_TRUSTED_OS~0x2_0.20.0.B",
    "4700S C0A extracted TOS body": "disassembly/psp-trusted-os-4700s/PSP_FW_TRUSTED_OS~0x2_0.20.0.B.body.bin",
    "BC-250 P5 extracted TOS body": "disassembly/psp-trusted-os-bc250/PSP_FW_TRUSTED_OS~0x2_0.1C.0.3.body.bin",
}


def occurrences(data: bytes, needle: bytes):
    start = 0
    while True:
        at = data.find(needle, start)
        if at < 0:
            return
        yield at
        start = at + 1


def profile_matches(data: bytes, profile: dict):
    # Wake and Break's identify.py uses a signed-image header offset of 0x100.
    # Check that convention and the extracted-body convention as a cross-check.
    candidates = []
    for at in occurrences(data, CACHE_PROLOGUE):
        for header in (0x100, 0):
            base = at - (profile["helper"] - header)
            site = base + profile["site"] - header
            cave = base + profile["cave"] - header
            if (base >= 0 and site >= 0 and cave >= 0 and site + 4 <= len(data)
                    and cave + SPAN <= len(data)
                    and unpack_from("<I", data, site)[0] == SITE_WORD
                    and data[cave:cave + SPAN] == bytes(SPAN)):
                candidates.append((header, base, site, cave))
    return list(occurrences(data, CACHE_PROLOGUE)), candidates


def main():
    print("Wake and Break offline profile-anchor audit")
    print("No downloaded code imported; no hardware/PSP/PCI access performed.\n")
    blobs = {}
    for label, rel in INPUTS.items():
        path = ROOT / rel
        data = path.read_bytes()
        blobs[label] = data
        print(f"INPUT {label}: {rel}; bytes={len(data)}; sha256={hashlib.sha256(data).hexdigest()}")
    print()
    for label, data in blobs.items():
        print(f"[{label}]")
        for name, profile in PROFILES.items():
            stock = (REPO / "hook" / profile["stock"]).read_bytes()
            hits, matches = profile_matches(data, profile)
            print(f"  profile={name} bootloader_preimage_hits={sum(1 for _ in occurrences(data, stock))} "
                  f"cache_prologue_hits={len(hits)} complete_site_cave_matches={matches}")
    print("\nInterpretation: exact bundled Navi31 profiles must not be used on these artifacts; "
          "this bounded anchor scan does not rule out a separately developed target-specific exploit.")


if __name__ == "__main__":
    main()
