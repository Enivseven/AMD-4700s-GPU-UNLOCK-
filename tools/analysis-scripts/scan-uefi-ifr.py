#!/usr/bin/env python3
"""Find parsed UEFI body.bin files containing IFR/HII packages via IFRExtractor-RS."""
import argparse
import concurrent.futures
import hashlib
import pathlib
import re
import subprocess
import sys


def inspect(args):
    tool, root, path = args
    try:
        result = subprocess.run([tool, str(path), "list"], capture_output=True, text=True, timeout=90)
        listing = (result.stdout + result.stderr).strip().replace("\t", " ").replace("\n", " | ")
        if result.returncode not in (0, 2):
            return (str(root), path, "ERROR", listing, "")
        if result.returncode == 2 or "no ifr data found" in listing.lower():
            return None
        data = path.read_bytes()
        forms = re.findall(r"Index: (\d+), Offset: (0x[0-9A-Fa-f]+), Length: (0x[0-9A-Fa-f]+)", listing)
        return (str(root), path, "HII", listing, hashlib.sha256(data).hexdigest())
    except Exception as exc:
        return (str(root), path, "ERROR", repr(exc), "")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tool", required=True, help="Path to IFRExtractor-RS executable")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--output", required=True, type=pathlib.Path)
    ap.add_argument("roots", nargs="+", type=pathlib.Path)
    ns = ap.parse_args()
    paths = [(ns.tool, root, p) for root in ns.roots for p in root.rglob("body.bin")]
    hits = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=ns.jobs) as pool:
        for item in pool.map(inspect, paths):
            if item:
                hits.append(item)
    with ns.output.open("w", encoding="utf-8") as out:
        out.write("root\tbody\tstatus\tsha256\tpackage_listing\n")
        for root, path, status, listing, digest in sorted(hits, key=lambda x: str(x[1])):
            out.write(f"{root}\t{path}\t{status}\t{digest}\t{listing}\n")
    print(f"Scanned {len(paths)} body.bin files; {sum(x[2] == 'HII' for x in hits)} contain IFR/HII packages; {sum(x[2] == 'ERROR' for x in hits)} errors; output: {ns.output}")
    return 1 if any(x[2] == "ERROR" for x in hits) else 0


if __name__ == "__main__":
    sys.exit(main())
