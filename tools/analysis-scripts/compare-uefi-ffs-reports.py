#!/usr/bin/env python3
"""Compare UEFIExtract text reports by FFS file GUID and metadata.

Usage: compare-uefi-ffs-reports.py STOCK.report.txt COMMUNITY.report.txt
The reports must come from the same UEFIExtract version. This compares the
parsed file inventory only; it does not imply changed payloads are executable.
"""
import argparse
import re
from pathlib import Path

FILE_RE = re.compile(
    r"^ File\s+\|\s*(.*?)\s+\|\s*(.*?)\s+\|\s*(.*?)\s+\|\s*(.*?)\s+\|"
    r"\s*(?:[- ]+)?([0-9A-Fa-f]{8}-[0-9A-Fa-f-]{27})(?:\s+\|\s*(.*))?$"
)


def files(path):
    result = {}
    for line in Path(path).read_text(errors="replace").splitlines():
        m = FILE_RE.match(line)
        if m:
            result[m.group(5).upper()] = {
                "type": m.group(1).strip(),
                "offset": m.group(2).strip(),
                "size": m.group(3).strip(),
                "crc32": m.group(4).strip(),
                "name": (m.group(6) or "").strip(),
                "line": line.strip(),
            }
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stock")
    ap.add_argument("comparison")
    ns = ap.parse_args()
    a, b = files(ns.stock), files(ns.comparison)
    print(f"stock_files={len(a)} comparison_files={len(b)}")
    # A nested FV is represented by UEFIExtract both as a file and again as
    # its recursively parsed contents. Its size/CRC changes when a child grows
    # even though that is not an additional changed FFS module.
    a_ffs = {g: x for g, x in a.items() if x["type"] != "Volume image"}
    b_ffs = {g: x for g, x in b.items() if x["type"] != "Volume image"}
    changed = [g for g in sorted(a_ffs.keys() | b_ffs.keys()) if a_ffs.get(g) != b_ffs.get(g)]
    print(f"parsed_ffs_files={len(a_ffs)} comparison_ffs_files={len(b_ffs)}")
    print(f"changed_or_missing={len(changed)}")
    for guid in changed:
        print(f"GUID {guid}")
        print(f"  stock:      {a.get(guid, {}).get('line', '<missing>')}")
        print(f"  comparison: {b.get(guid, {}).get('line', '<missing>')}")


if __name__ == "__main__":
    main()
