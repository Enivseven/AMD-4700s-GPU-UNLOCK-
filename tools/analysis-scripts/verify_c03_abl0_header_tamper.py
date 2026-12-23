#!/usr/bin/env python3
"""Verify C03 ABL0 signature sensitivity to one byte at the pAMDora +0xfc offset.

Offline only. Needs the research venv's PSPTool install. Creates temporary ROM
copies, runs PSPTool's public-key verification on each, and deletes the copies.
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "originals/4700s-c03.zip"
SPI_ROM = "C03/C03"
ABL0_BASE = 0x962D00
INJECT_OFFSET = 0xFC
ABL0_ROW = re.compile(r"\|\s*\d+\s*\|\s*0x962d00\s*\|.*?ABL0~0x30.*?\|")


def inspect(image: Path) -> str:
    result = subprocess.run(
        [sys.executable, "-m", "psptool", "-E", str(image)],
        check=True, capture_output=True, text=True,
    )
    rows = [line for line in result.stdout.splitlines() if ABL0_ROW.search(line)]
    if len(rows) != 1:
        raise RuntimeError(f"expected exactly one C03 ABL0 row, got {len(rows)}")
    return rows[0]


def main() -> None:
    with zipfile.ZipFile(ARCHIVE) as archive:
        original = archive.read(SPI_ROM)
    if len(original) != 0x1000000:
        raise ValueError(f"unexpected C03 ROM length: {len(original):#x}")
    if original[ABL0_BASE + 0x10:ABL0_BASE + 0x14] != b"$PS1":
        raise ValueError("C03 ABL0 header not found at expected SPI base")

    changed = bytearray(original)
    absolute_offset = ABL0_BASE + INJECT_OFFSET
    old = changed[absolute_offset]
    changed[absolute_offset] ^= 1

    with tempfile.TemporaryDirectory(prefix="c03-abl0-signature-audit-") as temp:
        temp = Path(temp)
        clean_path, changed_path = temp / "clean.rom", temp / "one-byte-header-change.rom"
        clean_path.write_bytes(original)
        changed_path.write_bytes(changed)
        clean_row = inspect(clean_path)
        changed_row = inspect(changed_path)

    print(f"C03 ROM SHA-256: {__import__('hashlib').sha256(original).hexdigest()}")
    print(f"Changed one byte only: SPI {absolute_offset:#x}, ABL0-relative +{INJECT_OFFSET:#x}, {old:02x}->{changed[absolute_offset]:02x}")
    print(f"PSPTool original: {clean_row.strip()}")
    print(f"PSPTool modified: {changed_row.strip()}")
    if "verified(C551)" not in clean_row or "veri-failed(C551)" not in changed_row:
        raise SystemExit("signature sensitivity did not match expected verification statuses")
    if "sha256_ok" not in changed_row:
        raise SystemExit("unexpected: body checksum did not remain valid")
    print("Result: the original signature verifies; changing this header byte causes signature failure while the body SHA-256 remains valid.")
    print("Scope: PSPTool's offline signature model and archived official C03 image; no claim about live SPI-injection behavior.")


if __name__ == "__main__":
    main()
