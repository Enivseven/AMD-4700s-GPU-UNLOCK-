#!/usr/bin/env python3
"""Compare extracted AmdPspPeiV2 TE payload bodies without assuming alignment."""
from __future__ import annotations

import argparse
import difflib
import hashlib
from pathlib import Path


def read_body(root: Path, pattern: str) -> tuple[Path, bytes]:
    hits = sorted((root / pattern).glob("AmdPspPeiV2*.bin"))
    if len(hits) != 1:
        raise SystemExit(f"expected one AmdPspPeiV2 body under {root / pattern}, got {len(hits)}")
    return hits[0], hits[0].read_bytes()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path("disassembly"))
    ap.add_argument("--left", default="BC250_P5clv_8core_v2.ROM")
    ap.add_argument("--right", default="4700s-c0a--C0A")
    ap.add_argument("--min-block", type=int, default=16)
    args = ap.parse_args()

    lp, left = read_body(args.root, args.left)
    rp, right = read_body(args.root, args.right)
    matcher = difflib.SequenceMatcher(None, left, right, autojunk=False)
    blocks = [b for b in matcher.get_matching_blocks() if b.size >= args.min_block]
    matched = sum(b.size for b in blocks)
    print(f"left:  {lp} size={len(left)} sha256={hashlib.sha256(left).hexdigest()}")
    print(f"right: {rp} size={len(right)} sha256={hashlib.sha256(right).hexdigest()}")
    print(f"matching blocks >= {args.min_block} bytes: {len(blocks)}")
    print(f"sum of those blocks: {matched}/{max(len(left), len(right))} bytes ({matched/max(len(left), len(right)):.2%})")
    for b in blocks:
        print(f"left+0x{b.a:x} == right+0x{b.b:x} length=0x{b.size:x}")


if __name__ == "__main__":
    main()
