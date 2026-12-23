#!/usr/bin/env python3
"""Verify the public bullo95 4700S APCB image-E patch against its base."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "originals/community-bullo95-4700s/4700S_dump_igpu_D_cbsuma512.bin"
PATCHED = ROOT / "originals/community-bullo95-4700s/4700s_imgE_apcb_gnb.bin"
LOCAL = ROOT / "recovery-dec06/read1.bin"
OUT = ROOT / "logs/bullo95-apcb-image-diff-2026-12-14.json"
EXPECTED = {
    0xAB1010: (0xBF, 0x5F),
    0xAB1221: (0x00, 0x01),
    0xAB1223: (0x00, 0x20),
    0xAB12CD: (0x00, 0x01),
    0xAB12CF: (0x00, 0x20),
    0xAB1462: (0x02, 0x20),
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    base, patched, local = BASE.read_bytes(), PATCHED.read_bytes(), LOCAL.read_bytes()
    if not (len(base) == len(patched) == len(local) == 0x1000000):
        raise SystemExit("expected three 16 MiB SPI images")
    diffs = [{"offset": off, "base": base[off], "patched": patched[off]}
             for off in range(len(base)) if base[off] != patched[off]]
    actual = {x["offset"]: (x["base"], x["patched"]) for x in diffs}
    if actual != EXPECTED:
        raise SystemExit(f"unexpected D-to-E diff: {actual!r}")
    report = {
        "scope": "offline byte comparison only; no image executed or flashed",
        "base": {"file": str(BASE.relative_to(ROOT)), "size": len(base), "sha256": sha(BASE)},
        "image_e": {"file": str(PATCHED.relative_to(ROOT)), "size": len(patched), "sha256": sha(PATCHED)},
        "local_last_booting_read1": {"file": str(LOCAL.relative_to(ROOT)), "size": len(local), "sha256": sha(LOCAL)},
        "d_to_e_diff_count": len(diffs),
        "d_to_e_differences": diffs,
        "local_read1_functional_token_bytes": {
            f"0x{off:x}": local[off] for off in (0xAB1221, 0xAB1223, 0xAB12CD, 0xAB12CF)
        },
        "limits": [
            "The base and patched community images are not the user's saved read1 image.",
            "This verifies patch bytes, not the author's reported runtime measurements or causal interpretation.",
            "The external author's identification of SMN 0x012101c0 bit 19 as a permanent eFuse is not established by this byte comparison.",
        ],
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(OUT.relative_to(ROOT), f"{len(diffs)} byte differences")
    for row in diffs:
        print(f"0x{row['offset']:06x}: {row['base']:02x} -> {row['patched']:02x}")


if __name__ == "__main__":
    main()
