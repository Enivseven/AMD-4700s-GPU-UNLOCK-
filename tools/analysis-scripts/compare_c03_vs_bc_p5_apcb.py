#!/usr/bin/env python3
"""Compare the declared primary APCB record in 4700S C03 and standard BC P5.

This deliberately excludes subsequent data in the 8 KiB PSP APCB entry. The
record's declared length comes from its own APCB header; we do not treat the
whole extracted PSP entry as one APCB structure.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C03 = ROOT / "extracted/psp/4700s-c03--C03/APCB~0x60"
P5 = ROOT / "extracted/psp/bc250-5-00-bin-67dafef3d4bc6622705322--BC250_5.00.bin/APCB~0x60"
P5_CLV = ROOT / "extracted/psp/BC250_P5clv_8core_v2.ROM/APCB~0x60"
OUT = ROOT / "logs/c03-vs-standard-bc-p5-apcb-2026-12-14.json"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse(path: Path) -> tuple[bytes, int]:
    blob = path.read_bytes()
    if len(blob) < 12 or blob[:4] != b"APCB":
        raise ValueError(f"not an APCB entry: {path}")
    declared = int.from_bytes(blob[8:12], "little")
    if not 12 <= declared <= len(blob):
        raise ValueError(f"invalid APCB length 0x{declared:x}: {path}")
    return blob, declared


def main() -> None:
    c03, c03_len = parse(C03)
    p5, p5_len = parse(P5)
    p5_clv, p5_clv_len = parse(P5_CLV)
    if c03_len != p5_len:
        raise SystemExit(f"declared APCB record lengths differ: {c03_len} vs {p5_len}")
    diffs = [
        {"offset": off, "c03": c03[off], "bc_p5": p5[off]}
        for off in range(c03_len) if c03[off] != p5[off]
    ]
    after_diffs = sum(a != b for a, b in zip(c03[c03_len:], p5[p5_len:]))
    clv_common = min(c03_len, p5_clv_len)
    clv_diffs = [off for off in range(clv_common) if c03[off] != p5_clv[off]]
    report = {
        "scope": "offline byte comparison; no firmware or hardware changed",
        "c03": {"file": str(C03.relative_to(ROOT)), "entry_size": len(c03),
                "sha256": sha256(c03)},
        "bc_p5": {"file": str(P5.relative_to(ROOT)), "entry_size": len(p5),
                  "sha256": sha256(p5)},
        "bc_p5_clv_8core_variant": {
            "file": str(P5_CLV.relative_to(ROOT)), "entry_size": len(p5_clv),
            "sha256": sha256(p5_clv),
        },
        "record_signature": "APCB",
        "declared_record_length": c03_len,
        "primary_record_diff_count": len(diffs),
        "primary_record_differences": diffs,
        "bytes_after_declared_record": len(c03) - c03_len,
        "after_record_difference_count": after_diffs,
        "c03_vs_p5_clv_common_prefix_length": clv_common,
        "p5_clv_declared_record_length": p5_clv_len,
        "c03_vs_p5_clv_common_prefix_diff_count": len(clv_diffs),
        "c03_vs_p5_clv_common_prefix_diff_offsets": clv_diffs,
        "c03_vs_p5_clv_lengths_equal": c03_len == p5_clv_len,
        "interpretation": [
            "The comparison is against the standard archived BC250_5.00.bin, not the separate P5 CLV 8-core image.",
            "Differences after the APCB record's declared length are not included in the 12-byte APCB-record result.",
            "The byte comparison alone does not establish runtime GPU initialization or make platform firmware interchangeable.",
        ],
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(f"record length=0x{c03_len:x}; record diffs={len(diffs)}; trailing entry bytes differ={after_diffs}")
    print(f"P5 CLV declared record length=0x{p5_clv_len:x}; common-prefix diffs={len(clv_diffs)}")
    for row in diffs:
        print(f"0x{row['offset']:04x}: C03 {row['c03']:02x} -> BC P5 {row['bc_p5']:02x}")
    print(OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
