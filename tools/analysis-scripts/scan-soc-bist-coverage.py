#!/usr/bin/env python3
"""Report BIST-message presence in known inventoried AMD SoC PEI module bodies."""
import argparse
import csv
from pathlib import Path

NEEDLES = (b"Non-CCX BIST ERR", b"CCX BIST ERR")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path, help="logs/uefi-inventory.tsv")
    parser.add_argument("--output", type=Path, help="write TSV here (default stdout)")
    args = parser.parse_args()

    rows = []
    with args.inventory.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row.get("name") not in {"AmdSocBl5AriPei", "AmdSocBl6ProxPei"} or row.get("section") != "1 TE image section":
                continue
            path = Path(row["path"])
            data = path.read_bytes()
            rows.append((row["image"], row["name"], row["guid"], row["bytes"], row["sha256"],
                         "yes" if NEEDLES[0] in data else "no",
                         "yes" if NEEDLES[1] in data else "no", str(path)))

    lines = ["image\tmodule\tguid\tbytes\tsha256\tnon_ccx_bist_string\tccx_bist_string\tbody_path"]
    lines.extend("\t".join(row) for row in rows)
    output = "\n".join(lines) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
