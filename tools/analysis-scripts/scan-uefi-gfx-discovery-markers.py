#!/usr/bin/env python3
"""Scan inventoried PE32/TE UEFI payloads for literal GPU discovery markers."""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


ASCII_MARKERS = (b"ipds", b"tmr", b"discovery", b"hardware_ip_config", b"driver_scratch")
BINARY_MARKERS = (bytes.fromhex("07 14 21 28"),)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--inventory", type=Path, default=Path("logs/uefi-inventory.tsv"))
    ap.add_argument("--output", type=Path, default=Path("logs/uefi-gfx-discovery-marker-scan.json"))
    args = ap.parse_args()

    scanned = 0
    missing = []
    matches = []
    images = Counter()
    with args.inventory.open(newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if "TE image" not in row["section"] and "PE32 image" not in row["section"]:
                continue
            scanned += 1
            images[row["image"]] += 1
            path = Path(row["path"])
            if not path.is_file():
                missing.append(str(path))
                continue
            data = path.read_bytes()
            found = [m.decode("ascii") for m in ASCII_MARKERS if m in data.lower()]
            found += [m.hex() for m in BINARY_MARKERS if m in data]
            if found:
                matches.append({
                    "image": row["image"], "guid": row["guid"], "name": row["name"],
                    "section": row["section"], "path": str(path), "markers": found,
                })

    result = {
        "inventory": str(args.inventory),
        "scope": "inventory rows whose section label contains TE image or PE32 image",
        "markers_ascii_case_insensitive": [m.decode("ascii") for m in ASCII_MARKERS],
        "markers_binary": [m.hex() for m in BINARY_MARKERS],
        "scanned_entries": scanned,
        "images": dict(sorted(images.items())),
        "missing_paths": missing,
        "matches": matches,
        "limitations": [
            "Literal-byte scan only; misses numeric selectors, generated data, compressed or encrypted payloads, and alternate encodings.",
            "A marker hit would identify a candidate only, not prove runtime use or GPU activation behavior.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(f"scanned_entries={scanned} missing_paths={len(missing)} marker_matches={len(matches)} output={args.output}")


if __name__ == "__main__":
    main()
