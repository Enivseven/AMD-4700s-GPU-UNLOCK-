#!/usr/bin/env python3
"""Extract zlib payloads and census Thumb SVCs in AMD's public CZN ABL blob.

This is an offline parser for the module-index format observed in the public
TypeId0x30_AgesaBootloaderU_CZN.csbin. It does not execute or modify firmware.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path


def module_index(data: bytes) -> list[tuple[int, int]]:
    entries = []
    for pos in range(0x100, min(0x200, len(data)), 8):
        module_id, offset = struct.unpack_from("<II", data, pos)
        if module_id < 0x100 and 0x200 <= offset < len(data):
            entries.append((module_id, offset))
    entries.sort(key=lambda entry: entry[1])
    if not entries or entries[0][1] != 0x290:
        raise ValueError("unexpected CZN ABL module index; refusing extraction")
    return entries


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("input", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--json", type=Path, required=True)
    args = ap.parse_args()
    data = args.input.read_bytes()
    modules = module_index(data)
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []

    for idx, (module_id, start) in enumerate(modules):
        end = modules[idx + 1][1] if idx + 1 < len(modules) else len(data)
        marker = data.find(b"\x78\xda", start, end)
        if marker < 0:
            rows.append({"module_id": module_id, "container_start": start,
                         "container_end": end, "error": "zlib stream not found"})
            continue
        stream = zlib.decompressobj()
        body = stream.decompress(data[marker:end])
        compressed_len = end - marker - len(stream.unused_data)
        out_path = args.output / f"czn_type30_module_{module_id:02x}.bin"
        out_path.write_bytes(body)

        rows.append({
            "module_id": module_id,
            "container_start": start,
            "container_end": end,
            "compressed_start": marker,
            "compressed_size": compressed_len,
            "expanded_size": len(body),
            "expanded_sha256": hashlib.sha256(body).hexdigest(),
            "output": str(out_path),
        })

    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps({
        "input": str(args.input),
        "input_sha256": hashlib.sha256(data).hexdigest(),
        "module_count": len(modules),
        "modules": rows,
        "limits": [
            "Module IDs are copied from the observed index; semantic module names are not inferred.",
            "Only zlib payload extraction and module boundaries are established by this script.",
            "No instruction reachability, SVC identity, or service behavior is inferred.",
        ],
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
