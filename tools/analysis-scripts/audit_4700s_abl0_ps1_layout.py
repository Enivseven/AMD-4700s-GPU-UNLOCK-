#!/usr/bin/env python3
"""Inventory stored $PS1 ABL0 compression fields across archived 4700S BIOSes."""
from __future__ import annotations

import hashlib
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "extracted/psp"
HEADER = 0x100


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    files = sorted(BASE.glob("4700s-c??--C??/ABL0~*"))
    if not files:
        raise SystemExit("no archived 4700S ABL0 entries found")
    print("entry\tversion\tentry_bytes\tcompressed_flag\tzlib_bytes\tuncompressed_bytes\tstream_offset\tbody_sha256")
    for path in files:
        raw = path.read_bytes()
        if raw[0x10:0x14] != b"$PS1":
            raise ValueError(f"{path}: missing $PS1 signature")
        compressed = struct.unpack_from("<I", raw, 0x48)[0]
        uncompressed_size = struct.unpack_from("<I", raw, 0x50)[0]
        zlib_size = struct.unpack_from("<I", raw, 0x54)[0]
        if compressed != 1 or HEADER + zlib_size > len(raw):
            raise ValueError(f"{path}: invalid compressed entry fields")
        body = zlib.decompress(raw[HEADER : HEADER + zlib_size])
        if len(body) != uncompressed_size:
            raise ValueError(f"{path}: decoded size differs from PS1 header")
        print("\t".join((str(path.relative_to(ROOT)), path.name.rsplit("_", 1)[-1],
                         f"{len(raw):#x}", str(compressed), f"{zlib_size:#x}",
                         f"{uncompressed_size:#x}", f"{HEADER:#x}", sha256(body))))


if __name__ == "__main__":
    main()
