#!/usr/bin/env python3
"""Scan raw SPI images for AMD IP-discovery binary signatures and IPDS headers."""
import argparse
import json
import struct
from pathlib import Path

BIN_SIG = b"\x07\x14\x21\x28"
IPDS_SIG = b"IPDS"

def scan(path: Path):
    raw = path.read_bytes()
    out = []
    start = 0
    while True:
        off = raw.find(BIN_SIG, start)
        if off < 0: break
        start = off + 1
        ipds_off = off + 0x3c
        sig = raw[ipds_off:ipds_off + 4] if ipds_off + 4 <= len(raw) else b""
        size = struct.unpack_from("<H", raw, off + 10)[0] if off + 12 <= len(raw) else None
        out.append({"image": str(path), "file_bytes": len(raw), "binary_signature_offset": off,
                    "declared_binary_size": size, "ipds_offset": ipds_off,
                    "ipds_signature": sig.decode("ascii", "replace"),
                    "ipds_signature_matches": sig == IPDS_SIG,
                    "declared_binary_in_bounds": size is not None and off + size <= len(raw)})
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("images", nargs="+", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    hits = []
    for p in a.images:
        rows = scan(p)
        hits.extend(rows)
        valid = [r for r in rows if r["ipds_signature_matches"] and r["declared_binary_in_bounds"]]
        print(f"{p}: signatures={len(rows)} valid_ipds_candidates={len(valid)}")
        for r in valid:
            print(f"  file+0x{r['binary_signature_offset']:x} size=0x{r['declared_binary_size']:x} IPDS+0x3c")
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(hits, indent=2) + "\n")

if __name__ == "__main__": main()
