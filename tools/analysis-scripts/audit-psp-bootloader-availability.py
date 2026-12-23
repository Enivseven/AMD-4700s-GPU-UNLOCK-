#!/usr/bin/env python3
"""Report type-0x1 PSP_FW_BOOT_LOADER entries in the retained PSP inventory."""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    source = root / "logs/psp-inventory.tsv"
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    with source.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            groups[row["image"]].append(row)

    writer = csv.writer(sys.stdout if out is None else out.open("w", newline="", encoding="utf-8"), delimiter="\t")
    writer.writerow(("image", "inventory_entries", "type1_present", "type1_entry", "bytes", "sha256"))
    for image, rows in sorted(groups.items()):
        matches = [r for r in rows if r["entry"].startswith("PSP_FW_BOOT_LOADER~0x1")]
        entry = ";".join(r["entry"] for r in matches) if matches else ""
        size = ";".join(r["bytes"] for r in matches) if matches else ""
        digest = ";".join(r["sha256"] for r in matches) if matches else ""
        writer.writerow((image, len(rows), "yes" if matches else "no", entry, size, digest))
    if out is not None:
        print(f"wrote {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
