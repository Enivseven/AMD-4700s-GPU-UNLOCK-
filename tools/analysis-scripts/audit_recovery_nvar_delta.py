#!/usr/bin/env python3
"""Compare UEFIExtract's parsed valid NVAR entries from two ROM dumps.

This is a read-only offline parser. Run UEFIExtract on both ROMs first; it
creates <ROM>.dump directories. We compare entries reported as Subtype: Full
with the Valid attribute, keyed by their parsed variable name and GUID.
It does not infer that a variable is the active boot selection unless the
firmware's variable-store semantics independently confirm that.
"""

from __future__ import annotations

import argparse
import hashlib
import re
from collections import defaultdict
from pathlib import Path


def collect(root: Path) -> dict[tuple[str, str], list[bytes]]:
    entries: dict[tuple[str, str], list[bytes]] = defaultdict(list)
    for info in root.rglob("info.txt"):
        if not any("NVAR store" in part for part in info.parts):
            continue
        text = info.read_text(errors="replace")
        if "Type: NVAR entry" not in text or "Subtype: Full" not in text:
            continue
        attrs = re.search(r"^Attributes: (.*)$", text, re.MULTILINE)
        if not attrs or "Valid" not in attrs.group(1):
            continue
        name = re.search(r"^Text: (.*)$", text, re.MULTILINE)
        guid = re.search(r"^Variable GUID: (.*)$", text, re.MULTILINE)
        body = info.with_name("body.bin")
        if not name or not guid or not body.is_file():
            continue
        entries[(guid.group(1), name.group(1))].append(body.read_bytes())
    return entries


def summarize(values: list[bytes]) -> str:
    return ",".join(
        f"{len(value)}B:{hashlib.sha256(value).hexdigest()[:16]}"
        for value in sorted(values, key=lambda x: (len(x), x))
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("left", type=Path, help="first UEFIExtract .dump directory")
    parser.add_argument("right", type=Path, help="second UEFIExtract .dump directory")
    args = parser.parse_args()
    left, right = collect(args.left), collect(args.right)
    print(f"left_valid_full_entries={sum(map(len, left.values()))}")
    print(f"right_valid_full_entries={sum(map(len, right.values()))}")
    print("name\tGUID\tleft(size:sha256-prefix)\tright(size:sha256-prefix)")
    for key in sorted(set(left) | set(right), key=lambda k: (k[1], k[0])):
        lv, rv = left.get(key, []), right.get(key, [])
        if sorted(lv) != sorted(rv):
            print(f"{key[1]}\t{key[0]}\t{summarize(lv) or '-'}\t{summarize(rv) or '-'}")


if __name__ == "__main__":
    main()
