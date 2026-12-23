#!/usr/bin/env python3
"""Search UEFIExtract TE image bodies for a GUID's little-endian byte form."""
import argparse
import hashlib
from pathlib import Path
import uuid


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("roots", nargs="+", type=Path, help="UEFIExtract image .dump directories")
    ap.add_argument("--guid", required=True, help="GUID in canonical UUID form")
    args = ap.parse_args()
    needle = uuid.UUID(args.guid).bytes_le
    print(f"guid={args.guid.lower()} bytes_le={needle.hex()}")
    for root in args.roots:
        for body in sorted(root.rglob("body.bin")):
            # UEFIExtract numbers section directories by position. TE sections
            # are not always section index 1 (for example, PEI Core may use 0).
            if "TE image section" not in body.parent.name:
                continue
            blob = body.read_bytes()
            offsets, at = [], 0
            while True:
                at = blob.find(needle, at)
                if at < 0:
                    break
                offsets.append(at)
                at += 1
            if offsets:
                print(f"{body}\tbytes={len(blob)}\tsha256={hashlib.sha256(blob).hexdigest()}\toffsets="
                      + ",".join(hex(x) for x in offsets))


if __name__ == "__main__":
    main()
