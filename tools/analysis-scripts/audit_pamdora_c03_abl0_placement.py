#!/usr/bin/env python3
"""Compare pinned pAMDora ABL0 replacement offsets with the C03 $PS1 body.

Static byte-layout audit only. No injector firmware is built or run.
"""
from __future__ import annotations

import re
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "extracted/psp/4700s-c03--C03/ABL0~0x30_21.4.7.0"
MAIN_C = ROOT / "sources/psp-pamdora/SomnacinDumper/PicoModchip/src/main.c"
COMPRESSOR = ROOT / "sources/psp-pamdora/SomnacinDumper/Payloads/ABL0_C02/makecomp.py"
HEADER = 0x100


def define(text: str, name: str) -> int:
    match = re.search(rf"^#define\s+{name}\s+(0x[0-9a-fA-F]+)", text, re.M)
    if not match:
        raise ValueError(f"missing {name} definition")
    return int(match.group(1), 16)


def assignment(text: str, name: str) -> int:
    match = re.search(rf"^{name}\s*=\s*(0x[0-9a-fA-F]+)", text, re.M)
    if not match:
        raise ValueError(f"missing {name} assignment")
    return int(match.group(1), 16)


def main() -> None:
    main_text = MAIN_C.read_text()
    compressor_text = COMPRESSOR.read_text()
    start = define(main_text, "ABL0_START")
    extent = define(main_text, "ABL0_SIZE")
    if "ABL0_START+0xFC" not in main_text:
        raise ValueError("expected pAMDora ABL0 replacement start not found")
    injection_offset = 0xFC
    target_compressed = assignment(compressor_text, "tgt_comp")
    entry = ENTRY.read_bytes()
    if len(entry) != extent or entry[0x10:0x14] != b"$PS1":
        raise ValueError("C03 ABL0 entry size or $PS1 signature mismatch")

    compressed_flag = struct.unpack_from("<I", entry, 0x48)[0]
    uncompressed_size = struct.unpack_from("<I", entry, 0x50)[0]
    zlib_size = struct.unpack_from("<I", entry, 0x54)[0]
    signed_flag = struct.unpack_from("<I", entry, 0x30)[0]
    signature_type = struct.unpack_from("<I", entry, 0x34)[0]
    if compressed_flag != 1:
        raise ValueError("C03 ABL0 is not marked compressed")
    decoded = zlib.decompress(entry[HEADER : HEADER + zlib_size])
    if len(decoded) != uncompressed_size:
        raise ValueError("C03 ABL0 uncompressed size disagrees with header")

    print(f"C03 ABL0 SPI base: {start:#x}; entry extent: {extent:#x}")
    print(f"pAMDora replacement start: {start + injection_offset:#x} (+{injection_offset:#x})")
    print(f"C03 $PS1 zlib stream starts: {start + HEADER:#x} (+{HEADER:#x})")
    print(f"C03 zlib length: {zlib_size:#x}; output size: {uncompressed_size:#x}")
    print(f"C03 signed flag/type: {signed_flag:#x}/{signature_type:#x}")
    print(f"replacement bytes at +0xfc..+0xff are in the 0x100-byte PSP header: {injection_offset < HEADER}")
    print(f"pAMDora compressor target ceiling: {target_compressed:#x}")
    padded = (target_compressed + 3) & ~3
    print(f"pAMDora compressor output alignment target: {padded:#x}")
    print(f"C03 original stream decodes at +{HEADER:#x}: {len(decoded)} bytes")

    simulated = bytearray(entry)
    original_stream = entry[HEADER : HEADER + zlib_size]
    simulated[injection_offset : injection_offset + len(original_stream)] = original_stream
    try:
        zlib.decompress(simulated[HEADER : HEADER + zlib_size])
    except zlib.error as exc:
        print(f"after placing a zlib stream at +{injection_offset:#x}, decode at +{HEADER:#x} fails: {exc}")
    else:
        raise AssertionError("expected four-byte-shifted stream to fail")

    print("Interpretation: pAMDora's stream begins at the replacement start; C03 expects it four bytes later.")
    print("The replacement also changes four bytes in the PSP header (C03 has zeros there; their exact hardware meaning is unknown).")
    print("PSPTool's HeaderFile.get_signed_bytes() includes the complete 0x100-byte header. With C03 signed_flag=1, changing these bytes changes the bytes covered by its modeled signature input.")
    print("This does not prove the target PSP accepts/rejects that modified response, nor behavior of an unavailable C02 target or any live execution.")


if __name__ == "__main__":
    main()
