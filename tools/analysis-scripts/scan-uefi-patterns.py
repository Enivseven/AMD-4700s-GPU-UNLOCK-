#!/usr/bin/env python3
"""Search parsed UEFI body.bin payloads for exact text and EFI GUID byte patterns.

This searches extracted files named body.bin, including parsed NVRAM-store bodies. It does
not scan unparsed gaps, PSP blobs or decoded/compressed content UEFIExtract omitted.
"""
import argparse
import csv
import hashlib
import uuid
from pathlib import Path


def make_patterns(texts, guids):
    patterns = []
    for value in texts:
        patterns.append((f"text-ascii:{value}", value.encode("ascii")))
        patterns.append((f"text-utf16le:{value}", value.encode("utf-16le")))
    for value in guids:
        patterns.append((f"efi-guid:{value.lower()}", uuid.UUID(value).bytes_le))
    return patterns


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", action="append", default=[], help="search ASCII and UTF-16LE forms")
    parser.add_argument("--efi-guid", action="append", default=[], help="search EFI byte-order GUID")
    parser.add_argument("--output", type=Path, help="write per-hit TSV here (default stdout)")
    parser.add_argument("--summary", type=Path, help="also write per-root/per-pattern counts")
    parser.add_argument("roots", nargs="+", type=Path, help="extracted image directories or body.bin files")
    args = parser.parse_args()
    patterns = make_patterns(args.text, args.efi_guid)
    if not patterns:
        parser.error("provide at least one --text or --efi-guid pattern")

    rows = []
    summaries = []
    for root in args.roots:
        bodies = [root] if root.is_file() else sorted(root.rglob("body.bin"))
        bodies = [path for path in bodies if path.is_file()]
        for name, needle in patterns:
            hits = 0
            matched_bodies = set()
            for path in bodies:
                data = path.read_bytes()
                digest = hashlib.sha256(data).hexdigest()
                offset = 0
                while True:
                    offset = data.find(needle, offset)
                    if offset < 0:
                        break
                    rows.append((str(root), len(bodies), name, str(path), f"0x{offset:x}", digest))
                    hits += 1
                    matched_bodies.add(str(path))
                    offset += 1
            summaries.append((str(root), len(bodies), name, hits, len(matched_bodies)))
            if hits == 0:
                rows.append((str(root), len(bodies), name, "", "", ""))

    output = args.output.open("w", newline="") if args.output else __import__("sys").stdout
    try:
        writer = csv.writer(output, delimiter="\t", lineterminator="\n")
        writer.writerow(("root", "body_count", "pattern", "body_path", "offset", "body_sha256"))
        writer.writerows(rows)
    finally:
        if args.output:
            output.close()
    if args.summary:
        with args.summary.open("w", newline="") as summary_file:
            writer = csv.writer(summary_file, delimiter="\t", lineterminator="\n")
            writer.writerow(("root", "body_count", "pattern", "occurrences", "bodies_with_match"))
            writer.writerows(summaries)


if __name__ == "__main__":
    main()
