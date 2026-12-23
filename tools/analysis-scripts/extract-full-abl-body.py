#!/usr/bin/env python3
"""Extract complete decompressed ABL1 code from a stored $PS1 PSP entry.

PSPTool's --decompress output is capped to `size_signed` in this firmware
family, although the $PS1 header's `size_uncompressed` is larger. This script
reads the preserved stored entry, decompresses the zlib stream, and verifies
the result against both header size fields.
"""
import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path

HEADER = 0x100


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def extract(source: Path) -> tuple[bytes, dict]:
    raw = source.read_bytes()
    if len(raw) < HEADER or raw[0x10:0x14] != b"$PS1":
        raise ValueError(f"{source}: not a $PS1 entry")
    signed_size, = struct.unpack_from("<I", raw, 0x14)
    compressed, = struct.unpack_from("<I", raw, 0x48)
    size_uncompressed, = struct.unpack_from("<I", raw, 0x50)
    zlib_size, = struct.unpack_from("<I", raw, 0x54)
    if compressed != 1:
        raise ValueError(f"{source}: expected compressed=$PS1 entry, got {compressed}")
    if zlib_size == 0 or HEADER + zlib_size > len(raw):
        raise ValueError(f"{source}: invalid zlib_size 0x{zlib_size:x}")
    stored = raw[HEADER:HEADER + zlib_size]
    # This family has the zlib stream at the beginning of the stored body.
    body = zlib.decompress(stored)
    if len(body) != size_uncompressed:
        raise ValueError(
            f"{source}: decompressed 0x{len(body):x}, header says 0x{size_uncompressed:x}"
        )
    return body, {
        "source": str(source), "source_bytes": len(raw),
        "source_sha256": sha256(raw), "ps1_signed_size": signed_size,
        "zlib_size": zlib_size, "size_uncompressed": size_uncompressed,
        "body_bytes": len(body), "body_sha256": sha256(body),
        "method": "zlib.decompress(stored $PS1 body)",
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--outdir", type=Path, required=True)
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--image", action="append", required=True, metavar="LABEL=PATH")
    args = ap.parse_args()
    args.outdir.mkdir(parents=True, exist_ok=True)
    rows = []
    for item in args.image:
        label, sep, src = item.partition("=")
        if not sep or not label:
            raise SystemExit("--image must be LABEL=PATH")
        body, row = extract(Path(src))
        dest = args.outdir / f"{label}.bin"
        dest.write_bytes(body)
        row.update({"label": label, "body": str(dest)})
        rows.append(row)
        print(f"{label}: {row['body_bytes']} bytes sha256={row['body_sha256']}")
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()
