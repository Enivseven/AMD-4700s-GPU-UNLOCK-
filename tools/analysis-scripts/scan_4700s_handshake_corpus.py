#!/usr/bin/env python3
"""Scan locally extracted 4700S firmware corpus for exact BC handshake literals.

Read-only triage. Exact-byte hits may be data, padding, or unrelated immediates;
no hit cannot rule out computed/encoded addresses or behavior.
"""
from __future__ import annotations
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROOTS = [
    ROOT / "extracted/uefi",
    ROOT / "extracted/packages",
    ROOT / "extracted/psp",
    ROOT / "extracted/psp-uncompressed/4700s-c0a",
    ROOT / "extracted/modules/stock-abl",
    ROOT / "extracted/modules/stock-gfx-pei-te",
    ROOT / "extracted/modules/stock-smu-dxe",
    ROOT / "extracted/modules/board-gfx-te",
    ROOT / "recovery-dec06/board-stock.bin",
    ROOT / "recovery-dec06/board-stock.bin.dump",
    ROOT / "disassembly/4700s-c03--C03",
    ROOT / "disassembly/4700s-c0a--C0A",
]
NEEDLES = {
    "local_0100b00c_LE": bytes.fromhex("0c b0 00 01"),
    "local_0100b034_LE": bytes.fromhex("34 b0 00 01"),
    "global_0900b00c_LE": bytes.fromhex("0c b0 00 09"),
    "global_0900b034_LE": bytes.fromhex("34 b0 00 09"),
    "timing_75767570_LE": bytes.fromhex("70 75 76 75"),
    "local_0100b00c_BE": bytes.fromhex("01 00 b0 0c"),
    "local_0100b034_BE": bytes.fromhex("01 00 b0 34"),
    "global_0900b00c_BE": bytes.fromhex("09 00 b0 0c"),
    "global_0900b034_BE": bytes.fromhex("09 00 b0 34"),
    "timing_75767570_BE": bytes.fromhex("75 76 75 70"),
}


def selected(path: Path) -> bool:
    rel = path.relative_to(ROOT).as_posix().lower()
    if rel.startswith("extracted/uefi/"):
        return "4700s" in path.name.lower() and path.is_file() and path.suffix.lower() in {".fd", ".rom"}
    if rel.startswith("extracted/packages/"):
        return "4700s-" in rel
    if rel.startswith("extracted/psp/"):
        return "4700s" in rel
    return True


def main() -> None:
    files: list[Path] = []
    for root in ROOTS:
        if root.is_file():
            files.append(root)
        elif root.exists():
            files.extend(p for p in root.rglob("*") if p.is_file() and selected(p))
    unique: dict[str, Path] = {}
    for p in sorted(set(files)):
        try:
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
        except OSError:
            continue
        unique.setdefault(digest, p)
    print(f"unique exact-byte corpus files: {len(unique)}")
    for label, needle in NEEDLES.items():
        hits = []
        for digest, p in unique.items():
            data = p.read_bytes()
            start = 0
            while (offset := data.find(needle, start)) >= 0:
                hits.append((p.relative_to(ROOT).as_posix(), offset, digest))
                start = offset + 1
        print(f"{label}: {len(hits)} hit(s)")
        for name, offset, digest in hits:
            print(f"  {name}\t0x{offset:x}\tsha256={digest}")

if __name__ == "__main__":
    main()
