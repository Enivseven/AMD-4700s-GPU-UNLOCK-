#!/usr/bin/env python3
"""Trace global DXE PCD token numbers into extracted version-6 PCD databases.

This is a static database audit. It applies the EDK II PCD rule that a global
token after the PEI local-token range indexes the DXE database after subtracting
the PEI local-token count. It reports the encoded datum width and bytes at the
default-value offset; it does not model runtime PCD writes or SKU/HOB changes.
"""
import argparse
import hashlib
import struct
from pathlib import Path
from uuid import UUID

SIGNATURE = UUID("3c7d193c-682c-4c14-a68f-552dea4f437e").bytes_le
WIDTH = {1: 1, 2: 2, 4: 4, 8: 8}


def read_db(path):
    raw = path.read_bytes()
    if raw[:16] != SIGNATURE:
        raise ValueError(f"{path}: not a version-6 PCD database")
    version, length = struct.unpack_from("<II", raw, 16)
    uninit, table = struct.unpack_from("<II", raw, 32)
    local, ex = struct.unpack_from("<HH", raw, 64)
    if version != 6 or length > len(raw) or table + 4 * local > length:
        raise ValueError(f"{path}: unsupported or truncated PCD database")
    return raw, length, uninit, table, local, ex


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pei_db", type=Path)
    ap.add_argument("dxe_db", type=Path)
    ap.add_argument("tokens", nargs="+", type=lambda s: int(s, 0))
    args = ap.parse_args()
    pei, _, _, _, pei_count, pei_ex = read_db(args.pei_db)
    dxe, dxe_len, dxe_uninit, dxe_table, dxe_count, dxe_ex = read_db(args.dxe_db)
    print(f"PEI local={pei_count} ex={pei_ex} sha256={hashlib.sha256(pei).hexdigest()}")
    print(f"DXE local={dxe_count} ex={dxe_ex} len={dxe_len:#x} uninit={dxe_uninit:#x} sha256={hashlib.sha256(dxe).hexdigest()}")
    for token in args.tokens:
        if token <= pei_count:
            raise SystemExit(f"token {token:#x} routes to PEI, not DXE")
        local = token - pei_count
        if not 1 <= local <= dxe_count:
            raise SystemExit(f"token {token:#x} maps outside DXE local table")
        entry = struct.unpack_from("<I", dxe, dxe_table + 4 * (local - 1))[0]
        kind, datum = entry >> 28, (entry >> 24) & 0xf
        offset = entry & 0xfffff
        width = WIDTH.get(datum)
        if kind != 0 or width is None:
            print(f"global={token:#x} local={local:#x} unsupported entry={entry:#010x}")
            continue
        available = max(0, min(4, dxe_len + dxe_uninit - offset))
        initial = dxe[offset:min(offset + width, dxe_len)]
        if offset + width > dxe_len:
            initial += bytes(offset + width - max(offset, dxe_len))
        read4 = dxe[offset:min(offset + 4, dxe_len)]
        if offset + 4 > dxe_len:
            read4 += bytes(offset + 4 - max(offset, dxe_len))
        print(f"global={token:#x} local={local:#x} entry={entry:#010x} width={width} offset={offset:#x} default={initial.hex()} get32_bytes={read4.hex()} available_get32={available}")


if __name__ == "__main__":
    main()
