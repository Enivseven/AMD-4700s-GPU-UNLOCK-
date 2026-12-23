#!/usr/bin/env python3
"""Narrow C03 feature-callback cross-check for GC/RSMU literal references.

This is a static l32r-literal scan through direct call8 reachability (maximum
depth four). It is not a complete semantic MMIO audit: indirect calls,
computed addresses and non-literal address construction are not resolved.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import re
import struct
from collections import defaultdict, deque
from pathlib import Path

TARGET_RANGES = ((0x0100AE00, 0x0100BFFF), (0x01130000, 0x0114FFFF))


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def inside_target(v: int) -> bool:
    return any(lo <= v <= hi for lo, hi in TARGET_RANGES)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", type=Path, default=Path("."))
    ap.add_argument("--output", type=Path, default=Path("logs/xtensa/c03-feature-callback-gc-ref-crosscheck.tsv"))
    args = ap.parse_args()
    root = args.project

    body = (root / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin").read_bytes()
    funcs = sorted(int(r["entry"], 16) for r in read_tsv(root / "logs/xtensa/c03-smu046d-body.functions.tsv"))

    def owner(addr: int) -> int | None:
        i = bisect.bisect_right(funcs, addr) - 1
        return funcs[i] if i >= 0 else None

    callers: dict[int, set[int]] = defaultdict(set)
    literals: dict[int, set[int]] = defaultdict(set)
    for row in read_tsv(root / "logs/xtensa/c03-smu046d-body.instructions.tsv"):
        addr = int(row["address"], 16)
        fn = owner(addr)
        if fn is None:
            continue
        ins = row["mnemonic_and_operands"].strip()
        if ins.startswith("call8 "):
            m = re.search(r"0x([0-9a-fA-F]+)", ins)
            if m:
                target_fn = owner(int(m.group(1), 16))
                if target_fn is not None:
                    callers[fn].add(target_fn)
        elif ins.startswith("l32r "):
            m = re.search(r",\s*0x([0-9a-fA-F]+)", ins)
            if m:
                literal_addr = int(m.group(1), 16)
                if literal_addr + 4 <= len(body):
                    value = struct.unpack_from("<I", body, literal_addr)[0]
                    if inside_target(value):
                        literals[fn].add(value)

    def direct_closure(start: int, max_depth: int = 4) -> set[int]:
        first = owner(start)
        if first is None:
            return set()
        seen = {first}
        q = deque([(first, 0)])
        while q:
            fn, depth = q.popleft()
            if depth >= max_depth:
                continue
            for callee in callers.get(fn, ()):
                if callee not in seen:
                    seen.add(callee)
                    q.append((callee, depth + 1))
        return seen

    callback_rows = read_tsv(root / "logs/xtensa/c03-smu046d-feature-callback-pointer-pair.tsv")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    hits = 0
    with args.output.open("w", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(("index", "direction", "callback_target", "direct_call8_closure_functions", "matching_functions", "matching_literals"))
        for row in callback_rows:
            index = int(row["index"])
            for direction, key in (("disable", "c03-smu046d-disable"), ("enable", "c03-smu046d-enable")):
                target = int(row[key], 16)
                closure = direct_closure(target) if target else set()
                found = sorted((fn, value) for fn in closure for value in literals.get(fn, ()))
                if found:
                    hits += 1
                functions = ",".join(f"{fn:#x}" for fn, _ in found)
                values = ",".join(f"{value:#010x}" for _, value in found)
                writer.writerow((index, direction, f"{target:#x}", len(closure), functions, values))

    print(f"C03 callbacks: {len(callback_rows)} indices / {2 * len(callback_rows)} direction entries")
    print(f"Callbacks with direct call8 closure l32r literals in target ranges: {hits}")
    print("Target ranges: 0x0100ae00-0x0100bfff and 0x01130000-0x0114ffff")
    print("Scope excludes callx8, computed addresses, and semantic accesses lacking matching l32r literals.")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
