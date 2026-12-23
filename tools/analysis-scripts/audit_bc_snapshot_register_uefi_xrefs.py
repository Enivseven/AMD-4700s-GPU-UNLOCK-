#!/usr/bin/env python3
"""Find exact little-endian dword literals for BC snapshot registers in extracted UEFI modules.

This is a bounded static cross-reference check. A miss does not rule out
computed addresses, aliases, indirect service calls, or non-UEFI firmware.
"""
from __future__ import annotations

import argparse
import struct
from pathlib import Path


def load_targets(path: Path) -> set[int]:
    targets: set[int] = set()
    lines = path.read_text().splitlines()
    for line in lines[1:]:
        fields = line.split()
        if len(fields) >= 5:
            targets.add(int(fields[4], 16))  # restored_hw
    # Registers in the 16-iteration restore loop, three values per record.
    targets.update((0x01109DCC, 0x01109DD4, 0x01109DD8))
    return targets


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--snapshot", type=Path)
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    snapshot = args.snapshot or args.root / "logs/xtensa/p5-snapshot.txt"
    output = args.output or args.root / "logs/xtensa/bc-snapshot-uefi-binary-xref.tsv"
    targets = load_targets(snapshot)
    patterns = [(address, struct.pack("<I", address)) for address in sorted(targets)]
    files = sorted(path for path in (args.root / "disassembly").rglob("*.bin") if path.is_file())
    rows: list[tuple[str, int, str]] = []
    for path in files:
        data = path.read_bytes()
        hits: list[str] = []
        for address, pattern in patterns:
            start = 0
            while True:
                offset = data.find(pattern, start)
                if offset < 0:
                    break
                hits.append(f"0x{address:08x}@0x{offset:x}")
                start = offset + 1
        if hits:
            rows.append((str(path.relative_to(args.root)), len({h.split("@")[0] for h in hits}), ",".join(hits)))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        "module_path\tmatched_unique_registers\taddress_and_file_offsets\n"
        + "".join(f"{path}\t{count}\t{hits}\n" for path, count, hits in rows)
    )
    matched_addresses = {
        int(hit.split("@")[0], 16)
        for _, _, hits in rows
        for hit in hits.split(",")
    }
    print(f"module_binaries={len(files)} target_registers={len(targets)}")
    print(f"modules_with_exact_dword_literals={len(rows)} unique_registers_matched={len(matched_addresses)}")
    for row in rows:
        print("\t".join(map(str, row)))
    print(f"output={output}")


if __name__ == "__main__":
    main()
