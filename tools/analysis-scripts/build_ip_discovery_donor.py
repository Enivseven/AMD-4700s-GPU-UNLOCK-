#!/usr/bin/env python3
"""Build an offline AMDGPU IP-discovery file from the archived BC-250 P5 table.

This creates a driver-firmware candidate only. It does not patch BIOS/PSP
firmware, access hardware, install the result, or make the 4700S GPU usable.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "extracted/psp/hwcfg-body/HARDWARE_IP_CONFIG~0x20_0.0.0.1.body.bin"
BC_LIVE = ROOT / "logs/physical-comparison-dec08/amdgpu_discovery-live-2026-12-06.bin"
DEFAULT_OUT = ROOT / "extracted/patch-candidates/driver-ipd-bc250-donor"
PARSER = ROOT / "scripts/parse-amd-ip-discovery.py"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    source = SOURCE.read_bytes()
    live = BC_LIVE.read_bytes()
    if len(source) < 12 or struct.unpack_from("<I", source)[0] != 0x28211407:
        raise SystemExit("source lacks the AMD discovery binary signature")
    major, minor, checksum, binary_size = struct.unpack_from("<HHHH", source, 4)
    if major != 0 or minor != 0:
        raise SystemExit(f"unexpected binary version {major}.{minor}")
    if not 12 <= binary_size <= len(source):
        raise SystemExit("declared binary size is outside source bounds")
    if (sum(source[10:binary_size]) & 0xFFFF) != checksum:
        raise SystemExit("outer AMD discovery checksum mismatch")
    if len(live) < binary_size or live[:binary_size] != source[:binary_size]:
        raise SystemExit("firmware body does not match the retained live BC-250 prefix")

    spec = importlib.util.spec_from_file_location("ipd_parser", PARSER)
    if spec is None or spec.loader is None:
        raise SystemExit("cannot load existing AMD IP-discovery parser")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    decoded = module.parse(SOURCE)
    if not decoded["binary"]["checksum_ok"] or any(
        t["offset"] and not t["checksum_ok"] for t in decoded["binary"]["tables"]
    ):
        raise SystemExit("one or more internal table checksums failed")

    args.out.mkdir(parents=True, exist_ok=True)
    candidate = source[:binary_size]
    target = args.out / "ip_discovery.bin"
    target.write_bytes(candidate)
    metadata = {
        "artifact_type": "offline AMDGPU discovery firmware candidate",
        "source": str(SOURCE.relative_to(ROOT)),
        "source_sha256": sha256(source),
        "live_bc250_prefix_reference": str(BC_LIVE.relative_to(ROOT)),
        "live_bc250_sha256": sha256(live),
        "trim_rule": "truncate the PSP type-0x20 body to binary_header.binary_size",
        "binary_version": f"{major}.{minor}",
        "binary_size": binary_size,
        "candidate": str(target.relative_to(ROOT)),
        "candidate_sha256": sha256(candidate),
        "ip_record_count": len(decoded["ips"]),
        "gc_topology_capacity_cus": decoded.get("gc_info", {}).get("derived_topology_capacity_cus"),
        "warning": "BC-250 table data; not a 4700S hardware measurement or a GPU wake patch",
    }
    (args.out / "manifest.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
