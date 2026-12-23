#!/usr/bin/env python3
"""Verify whether archived type-0x12 SMU_FW_2 signed bodies contain code/data.

For each extracted $PS1 wrapper, checks the body SHA-256 against the digest in
its header, counts nonzero body bytes, and reports their offsets. This is an
offline file audit; it does not execute or contact any SMU/PSP hardware.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADER = 0x100
BODY_SIZE = 0x40000
DIGEST_OFFSET = 0xD0


def main() -> None:
    files = sorted((ROOT / "extracted/psp").glob("*/SMU_OFF_CHIP_FW_2*"))
    seen: set[tuple[str, str]] = set()
    print("relative_path\tbytes\tversion_word\tsha256_body\theader_hash_ok\tnonzero_offsets")
    for path in files:
        blob = path.read_bytes()
        if len(blob) != HEADER + BODY_SIZE + 0x100 or blob[0x10:0x14] != b"$PS1":
            raise SystemExit(f"unexpected $PS1 wrapper geometry: {path} size={len(blob):#x}")
        body = blob[HEADER:HEADER + BODY_SIZE]
        digest = hashlib.sha256(body).digest()
        stored = blob[DIGEST_OFFSET:DIGEST_OFFSET + 32]
        if digest != stored:
            raise SystemExit(f"body hash mismatch: {path}")
        hits = [i for i, value in enumerate(body) if value]
        version = int.from_bytes(body[:4], "little")
        body_hash = digest.hex()
        seen.add((body_hash, path.parent.name))
        print(f"{path.relative_to(ROOT)}\t{len(body)}\t0x{version:08x}\t{body_hash}\tYES\t" +
              ",".join(f"0x{i:x}" for i in hits))
    print(f"wrappers={len(files)} distinct_bodies={len({hashlib.sha256(p.read_bytes()[HEADER:HEADER+BODY_SIZE]).digest() for p in files})}")


if __name__ == "__main__":
    main()
