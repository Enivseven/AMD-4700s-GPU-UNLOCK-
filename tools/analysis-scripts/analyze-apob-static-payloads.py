#!/usr/bin/env python3
"""Inventory extracted PSP APOB and APOB_NV_COPY files without modifying them."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def classify(path: Path) -> dict[str, object]:
    data = path.read_bytes()
    counts = {"00": data.count(0), "ff": data.count(0xFF)}
    if not data:
        fill = "empty-file"
    elif counts["ff"] == len(data):
        fill = "all-ff-erased"
    elif counts["00"] == len(data):
        fill = "all-00"
    else:
        fill = "contains-nonfill-data"
    return {
        "path": path.as_posix(),
        "size": len(data),
        "sha256": sha256(path),
        "fill_class": fill,
        "ff_bytes": counts["ff"],
        "zero_bytes": counts["00"],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", nargs="?", type=Path, default=Path("extracted/psp"))
    ap.add_argument("--output", type=Path, help="Write JSON report here (default: stdout)")
    args = ap.parse_args()
    root = args.root
    paths = sorted(p for p in root.rglob("*") if p.is_file() and
                   (p.name == "APOB" or p.name.startswith("APOB_NV_COPY")))
    result = {"root": root.as_posix(), "files": [classify(p) for p in paths]}
    out = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(out)
    else:
        print(out, end="")


if __name__ == "__main__":
    main()
