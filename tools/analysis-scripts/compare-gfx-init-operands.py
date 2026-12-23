#!/usr/bin/env python3
"""Compare selected literal key/register operands in extracted GFX PEI listings.

This is a static literal scan, not a semantic-equivalence test. Zero hits do not
exclude dynamic keys, indirect tables, a different code path, or code outside
the selected GFX PEI module.
"""
import argparse
import hashlib
import re
from pathlib import Path

KEYS = (0x113C, 0x115C, 0x115D, 0x13E2, 0x142E)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", nargs="+", type=Path,
                        help="directories containing AmdNbioGfxARIPei-*.asm")
    args = parser.parse_args()
    print("root\tlisting\tlisting_bytes\tlisting_sha256\t" +
          "\t".join(f"mov_edx_{key:04x}" for key in KEYS))
    for root in args.roots:
        files = sorted(root.glob("AmdNbioGfxARIPei-*.asm"))
        for path in files:
            raw = path.read_bytes()
            listing = raw.decode("utf-8", errors="replace")
            counts = [len(re.findall(
                rf"\bmov\s+edx,0x{key:04x}\b", listing, re.I))
                for key in KEYS]
            print("\t".join([root.name, path.name, str(len(raw)),
                hashlib.sha256(raw).hexdigest(), *map(str, counts)]))
        if not files:
            print(f"{root.name}\tNO_MATCHING_LISTING\t0\t-\t" +
                  "\t".join("-" for _ in KEYS))


if __name__ == "__main__":
    main()
